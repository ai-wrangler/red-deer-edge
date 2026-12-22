"""Lapas: vai tās atveras, vai filtri sašaurina sarakstu un vai forma saglabā tikai pareizus datus."""
import re

import pytest

from app import vaicajumi
from app.db import pool

from .paligi import ZIME, forma

BULLIS = {"suga": "staltbriedis", "klase": "pieaudzis bullis", "bullis": "12"}


def sarakstam(klients, **filtri):
    """Apmeklējumu id, uz kuriem saraksta lapā ir saites."""
    lapa = klients.get("/", params=filtri)
    assert lapa.status_code == 200
    return set(map(int, re.findall(r'href="/apmeklejums/(\d+)"', lapa.text)))


def ierakstu_skaits():
    return len(vaicajumi.apmeklejumu_saraksts(limits=None))


def pievieno(klients, **izmainas):
    """Nosūta formu un atgriež jaunā apmeklējuma id."""
    atbilde = klients.post("/apmeklejums/jauns", data=forma(**izmainas), follow_redirects=False)
    assert atbilde.status_code == 303, atbilde.text
    adrese = re.fullmatch(r"/apmeklejums/(\d+)\?saglabats=1", atbilde.headers["location"])
    return int(adrese[1])


@pytest.mark.parametrize("adrese", [
    "/", "/apmeklejums/1", "/apmeklejums/jauns", "/apmeklejums/1/labot", "/briezi", "/briedis/12", "/kameras",
    "/jautat-claude", "/api/apmeklejumi", "/api/briezi/12", "/api/kameras", "/veseliba", "/static/stils.css",
])
def test_lapa_atveras(klients, adrese):
    assert klients.get(adrese).status_code == 200


@pytest.mark.parametrize("adrese", ["/apmeklejums/999999", "/apmeklejums/999999/labot", "/briedis/99", "/nav-tadas-lapas"])
def test_nezinama_adrese_ir_404(klients, adrese):
    assert klients.get(adrese).status_code == 404


@pytest.mark.parametrize("filtri", [
    {"kamera": "RDE-01"}, {"suga": "mežacūka"}, {"statuss": "jāpārbauda"}, {"dienas": "1"}, {"teksts": "cūkas"},
    {"kamera": "RDE-01", "suga": "mežacūka"},
])
def test_filtrs_sasaurina_sarakstu(klients, filtri):
    jaunais = pievieno(klients, kamera="RDE-01", suga="mežacūka")      # lai arī „24 stundas” kaut ko atrastu
    visi, atrastie = sarakstam(klients), sarakstam(klients, **filtri)
    assert atrastie < visi                                              # mazāk nekā viss saraksts
    gaidamie = vaicajumi.apmeklejumu_saraksts(**{**filtri, "dienas": int(filtri.get("dienas", 0))})
    assert atrastie == {a["id"] for a in gaidamie}
    assert (jaunais in atrastie) == ("statuss" not in filtri)           # cilvēka ieraksts pārbaudi negaida


def test_teksta_meklesana_pec_kameras_koda(klients):
    atrastie = sarakstam(klients, teksts="RDE-01")
    assert {vaicajumi.apmeklejums(i)["kamera"] for i in atrastie} == {"RDE-01"}


def test_teksta_meklesana_tikai_vardu_sakumos(klients):
    assert sarakstam(klients, teksts="āpsis") == set()                  # „āps” ir vārda „lapsa” vidū, nevis sākumā
    assert sarakstam(klients, teksts="lapsu")


def test_teksta_meklesana_ar_ipasam_zimem(klients):
    assert sarakstam(klients, teksts="%") == sarakstam(klients, teksts="_") == set()
    assert sarakstam(klients, teksts="Nr.12") == sarakstam(klients, teksts="Nr. 12") != set()
    assert sarakstam(klients, teksts="stirna") == sarakstam(klients, suga="stirna")   # piezīmes neskata


def test_pievienots_apmeklejums_ir_redzams(klients):
    jaunais = pievieno(klients, **BULLIS)
    a = vaicajumi.apmeklejums(jaunais)
    assert (a["vieta"], a["bullis"], a["statuss"], a["drosiba"]) == ("Purva stiga", 12, "apstiprināts", None)
    assert jaunais in sarakstam(klients)
    assert "Bullis Nr. 12" in klients.get(f"/apmeklejums/{jaunais}").text


@pytest.mark.parametrize("izmainas, zinojums", [
    ({"kamera": "RDE-99"}, "Izvēlies kameru no saraksta."),
    ({"skaits": "0"}, "Skaitam jābūt veselam skaitlim no 1 līdz 50."),
    ({"datums": "2099-01-01"}, "Laiks nevar būt nākotnē."),
    ({"klase": "govs"}, "Klasi var norādīt tikai staltbriedim."),
])
def test_nepareiza_forma_neko_nesaglaba(klients, izmainas, zinojums):
    pirms = ierakstu_skaits()
    atbilde = klients.post("/apmeklejums/jauns", data=forma(piezime=f"{ZIME} paliek formā", **izmainas))
    assert atbilde.status_code == 422
    assert zinojums in atbilde.text
    assert f"{ZIME} paliek formā" in atbilde.text                       # ievadītais nepazūd
    assert ierakstu_skaits() == pirms


def test_divus_vienadus_apmeklejumus_nesaglaba(klients):
    dati = forma()
    assert klients.post("/apmeklejums/jauns", data=dati, follow_redirects=False).status_code == 303
    pirms = ierakstu_skaits()
    otrais = klients.post("/apmeklejums/jauns", data=dati)
    assert otrais.status_code == 422
    assert "Šāds apmeklējums jau ir reģistrēts." in otrais.text
    assert ierakstu_skaits() == pirms


def test_labota_suga_maina_statusu(klients):
    jaunais = pievieno(klients)
    atbilde = klients.post(f"/apmeklejums/{jaunais}/labot", data=forma(suga="alnis"), follow_redirects=False)
    assert atbilde.status_code == 303
    a = vaicajumi.apmeklejums(jaunais)
    assert (a["suga"], a["statuss"]) == ("alnis", "labots")


def test_poga_apstiprinat(klients):
    jaunais = pievieno(klients)
    with pool.connection() as c:                                         # it kā to būtu atsūtījis nedrošs MI
        c.execute("UPDATE apmeklejumi SET statuss = 'jāpārbauda' WHERE id = %s", (jaunais,))
    assert "Apstiprināt" in klients.get(f"/apmeklejums/{jaunais}").text
    assert klients.post(f"/apmeklejums/{jaunais}/apstiprinat", follow_redirects=False).status_code == 303
    assert vaicajumi.apmeklejums(jaunais)["statuss"] == "apstiprināts"


def test_piezime_nevar_ielikt_kodu_lapa(klients):
    jaunais = pievieno(klients, piezime=f"{ZIME} <script>alert(1)</script>")
    for adrese in ("/", f"/apmeklejums/{jaunais}", f"/apmeklejums/{jaunais}/labot"):
        assert "<script>alert(1)" not in klients.get(adrese).text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in klients.get(f"/apmeklejums/{jaunais}").text


def test_lapam_ir_drosibas_galvene(klients):
    galvenes = klients.get("/").headers
    assert "default-src 'self'" in galvenes["content-security-policy"]
    assert galvenes["x-content-type-options"] == "nosniff"
