"""MCP rīki: pareizas atbildes, saprotams teksts, ja nekā nav, un tikai lasīšana."""
import logging
import os
import re

import pytest
from psycopg.errors import ReadOnlySqlTransaction

from app import vaicajumi
from app.formati import laiks

from .paligi import forma, mcp_sauc, riks


def test_serveris_piedava_cetrus_lasisanas_rikus(klients):
    riki = mcp_sauc(klients, "tools/list", {})["tools"]
    assert {r["name"] for r in riki} == {"atrast_apmeklejumus", "brieza_kartite", "kameru_stavoklis", "noverojumu_kopsavilkums"}
    for r in riki:
        assert r["annotations"]["readOnlyHint"] is True
        assert r["annotations"]["destructiveHint"] is False
        assert r["description"].startswith("Lieto, ja jautā")


# ---------- katrs rīks ar rezultātu ----------

def test_mezacukas_pie_ozolu_barotavas(klients):
    atbilde = riks(klients, "atrast_apmeklejumus", kamera="pie Ozolu barotavas", suga="mežacūkas")
    assert (atbilde["apmeklejumu_skaits"], atbilde["dzivnieku_skaits"]) == (2, 9)
    assert {a["kamera"] for a in atbilde["apmeklejumi"]} == {"RDE-01"}
    lapa = klients.get(atbilde["lapa"]).text                            # saite atver tieši tos pašus apmeklējumus
    assert {a["lapa"] for a in atbilde["apmeklejumi"]} == set(re.findall(r'href="(/apmeklejums/\d+)"', lapa))


def test_brieza_kartite(klients):
    atbilde = riks(klients, "brieza_kartite", numurs=12)
    pedejais = vaicajumi.briedis(12)["apmeklejumi"][0]
    assert atbilde["pedejoreiz"] == {"laiks": laiks(pedejais["laiks"]), "vieta": "Ozolu barotava", "kamera": "RDE-01"}
    assert (atbilde["klase"], atbilde["cic_diapazons"], atbilde["apmeklejumu_skaits"]) == ("pieaudzis bullis", "185–201", 2)
    assert atbilde["lapa"] == "/briedis/12"


def test_kameru_stavoklis(klients):
    atbilde = riks(klients, "kameru_stavoklis")
    assert atbilde["zinojums"] == "Jāmaina baterija: RDE-03 Meža pļava (12 %)."
    assert [k["kamera"] for k in atbilde["kameras"] if k["ieteikums"] == "jāmaina baterija"] == ["RDE-03"]


def test_kopsavilkums(klients):
    klients.post("/apmeklejums/jauns", data=forma(suga="alnis", skaits="2"), follow_redirects=False)
    atbilde = riks(klients, "noverojumu_kopsavilkums", dienas=365)
    assert atbilde["apmeklejumu_skaits"] == sum(s["apmeklejumu_skaits"] for s in atbilde["pa_sugam"]) == 19
    assert {"suga": "alnis", "apmeklejumu_skaits": 2, "dzivnieku_skaits": 3} in atbilde["pa_sugam"]
    stundas = [s["apmeklejumu_skaits"] for s in atbilde["aktivakas_stundas"]]
    assert len(stundas) >= 3 and stundas == sorted(stundas, reverse=True)   # vienāds skaits: rāda visas stundas
    assert atbilde["gaida_parbaudi"] == 3


# ---------- katrs rīks bez rezultāta ----------

@pytest.mark.parametrize("suga", ["lācis", "lāči", "vilks", "āpsis", "meža pļava"])
def test_nezinama_suga(klients, suga):
    atbilde = riks(klients, "atrast_apmeklejumus", suga=suga)
    assert atbilde["atrasts"] is False
    assert "nav atrasts" in atbilde["zinojums"] and "mežacūka" in atbilde["zinojums"]


@pytest.mark.parametrize("kamera", ["Upes krasts", "RDE-99", "mežacūka"])
def test_nezinama_kamera(klients, kamera):
    atbilde = riks(klients, "atrast_apmeklejumus", kamera=kamera)
    assert atbilde["atrasts"] is False
    assert "RDE-01 Ozolu barotava" in atbilde["zinojums"]


def test_saite_ved_uz_to_pasu_sarakstu(klients):
    assert riks(klients, "atrast_apmeklejumus", kamera="RDE-02", dienas=7)["lapa"] == "/?kamera=RDE-02&dienas=7"
    assert riks(klients, "atrast_apmeklejumus", dienas=14)["lapa"] == "/"   # 14 dienas lapā izvēlēties nevar


def test_zinama_suga_ko_kamera_nav_redzejusi(klients):
    atbilde = riks(klients, "atrast_apmeklejumus", kamera="RDE-03", suga="lapsa")
    assert (atbilde["atrasts"], atbilde["apmeklejumu_skaits"], atbilde["dzivnieku_skaits"]) == (False, 0, 0)
    assert "Šādu apmeklējumu nav." in atbilde["zinojums"]


def test_nezinams_bullis(klients):
    atbilde = riks(klients, "brieza_kartite", numurs=99)
    assert atbilde == {"atrasts": False, "zinojums": "Bullis Nr. 99 nav atrasts. Zināmie numuri: 3, 4, 7, 9, 12, 15."}


def test_bullis_bez_apmeklejumiem(klients):
    atbilde = riks(klients, "brieza_kartite", numurs=4)
    assert (atbilde["atrasts"], atbilde["apmeklejumu_skaits"], atbilde["pedejoreiz"]) == (True, 0, None)


def test_tuksa_datubaze(klients, monkeypatch):
    """Ja kameru vai apmeklējumu nav, rīki to pasaka, nevis beidzas ar kļūdu."""
    monkeypatch.setattr(vaicajumi, "kameras", lambda: [])
    monkeypatch.setattr(vaicajumi, "apmeklejumu_saraksts", lambda **filtri: [])
    monkeypatch.setattr(vaicajumi, "kopsavilkums", lambda dienas: {
        "apmeklejumi": 0, "dzivnieki": 0, "japarbauda": 0, "sugas": [], "stundas": []})
    for nosaukums in ("kameru_stavoklis", "noverojumu_kopsavilkums", "atrast_apmeklejumus"):
        atbilde = riks(klients, nosaukums)
        assert atbilde["atrasts"] is False and atbilde["zinojums"]


# ---------- vārdu atpazīšana un robežas ----------

@pytest.mark.parametrize("vards, suga", [
    ("briedis", "staltbriedis"), ("brieži", "staltbriedis"), ("BULLIS", "staltbriedis"), ("govis", "staltbriedis"),
    ("cūka", "mežacūka"), ("mezacukas", "mežacūka"), ("aļņi", "alnis"), ("stirnas", "stirna"), ("jenotsuņi", "jenotsuns"),
])
def test_sugu_atpazist_jebkura_locijuma(klients, vards, suga):
    atbilde = riks(klients, "atrast_apmeklejumus", suga=vards)
    assert atbilde["atrasts"] and {a["suga"] for a in atbilde["apmeklejumi"]} == {suga}


@pytest.mark.parametrize("vards, kods", [
    ("rde-01", "RDE-01"), ("Ozolu barotavas", "RDE-01"), ("purva stigas", "RDE-02"), ("Meža pļavā", "RDE-03"),
])
def test_kameru_atpazist_jebkura_locijuma(klients, vards, kods):
    atbilde = riks(klients, "atrast_apmeklejumus", kamera=vards)
    assert atbilde["atrasts"] and {a["kamera"] for a in atbilde["apmeklejumi"]} == {kods}


@pytest.mark.parametrize("dienas", [0, 366, -1])
def test_dienas_arpus_robezam_ir_kluda(klients, dienas):
    for nosaukums in ("atrast_apmeklejumus", "noverojumu_kopsavilkums"):
        rezultats = mcp_sauc(klients, "tools/call", {"name": nosaukums, "arguments": {"dienas": dienas}})
        assert rezultats["isError"] is True


def test_neparbauditu_rezultatu_nesauc_par_faktu(klients):
    atbilde = riks(klients, "brieza_kartite", numurs=7)
    assert atbilde["pedejoreiz"]["parbaude"] == "vēl nav pārbaudīts"
    assert "nevis fakts" in atbilde["pedejoreiz"]["piezime"]
    assert (atbilde["apmeklejumu_skaits"], atbilde["neparbauditu_skaits"]) == (2, 1)


def test_saskaita_visus_bet_uzskaita_piecdesmit(klients, monkeypatch):
    viens = vaicajumi.apmeklejumu_saraksts(limits=1)[0]
    monkeypatch.setattr(vaicajumi, "apmeklejumu_saraksts", lambda **filtri: [{**viens, "skaits": 2}] * 60)
    atbilde = riks(klients, "atrast_apmeklejumus")
    assert (atbilde["apmeklejumu_skaits"], atbilde["dzivnieku_skaits"], len(atbilde["apmeklejumi"])) == (60, 120, 50)


# ---------- lapa un Claude redz vienu un to pašu, bet Claude neraksta ----------

def test_jauns_apmeklejums_lapa_maina_mcp_atbildi(klients):
    assert riks(klients, "brieza_kartite", numurs=12)["apmeklejumu_skaits"] == 2
    klients.post("/apmeklejums/jauns", follow_redirects=False,
                 data=forma(suga="staltbriedis", klase="pieaudzis bullis", bullis="12"))
    atbilde = riks(klients, "brieza_kartite", numurs=12)
    assert (atbilde["apmeklejumu_skaits"], atbilde["pedejoreiz"]["vieta"]) == (3, "Purva stiga")


def test_lasisanas_savienojums_neatlauj_rakstit(klients):
    with pytest.raises(ReadOnlySqlTransaction), vaicajumi.lasit() as c:
        c.execute("""INSERT INTO kameras (kods, nosaukums, baterija, signals, pedeja_saite)
                     VALUES ('TESTS', 'TESTS', 50, 'labs', now())""")


def test_riki_neizsauc_rakstisanas_funkcijas(klients, monkeypatch):
    izsaukts = []
    for funkcija in ("pievienot", "labot", "apstiprinat"):
        monkeypatch.setattr(vaicajumi, funkcija, lambda *a, **k: izsaukts.append(a))
    riks(klients, "atrast_apmeklejumus")
    riks(klients, "brieza_kartite", numurs=7)
    riks(klients, "kameru_stavoklis")
    riks(klients, "noverojumu_kopsavilkums")
    assert izsaukts == []


def test_zurnala_ir_viena_rinda_bez_datubazes_adreses(klients, caplog):
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        riks(klients, "brieza_kartite", numurs=12)
    rindas = [r.getMessage() for r in caplog.records if r.name == "uvicorn.error"]
    assert rindas == ["MCP rīks brieza_kartite, argumenti {'numurs': 12}, atrasti ieraksti: 2"]
    assert os.environ["DATABASE_URL"] not in caplog.text
