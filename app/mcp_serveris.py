"""MCP serveris: četri rīki, ar kuriem Claude lasa meža kameru datus.

Rīki izsauc tikai lasīšanas funkcijas no vaicajumi.py, tāpēc Claude redz tos pašus datus, ko rāda lapas.
Katra atbilde ir vārdnīca ar saprotamiem nosaukumiem, lai Claude nekas nav jāmin.
"""
import logging
import os
import re
import unicodedata
from typing import Annotated
from urllib.parse import urlencode

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from pydantic import Field

from . import vaicajumi
from .formati import datums, laiks

mcp = MCPServer("Red Deer Edge", instructions="Meža kameru novērojumi. Dati ir izdomāti. Rīki datus tikai lasa.")
RIKI = [
    {"nosaukums": "atrast_apmeklejumus", "apraksts": "dzīvnieki un laiks"},
    {"nosaukums": "brieza_kartite", "apraksts": "viens bullis"},
    {"nosaukums": "kameru_stavoklis", "apraksts": "baterija, signāls"},
    {"nosaukums": "noverojumu_kopsavilkums", "apraksts": "pārskats par periodu"},
]
LASA = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

# „uvicorn.error” ir uvicorn parastais žurnāls (ne tikai kļūdām), tāpēc rindas redzamas arī Render žurnālā.
zurnals = logging.getLogger("uvicorn.error")

NEPARBAUDITS = "vēl nav pārbaudīts"

# Vārda sākums bez garumzīmēm → suga datubāzē. Latviešu vārdiem mainās galotne, bet sākums paliek.
# Mežacūkai vajag piecus burtus, jo ar „meza” sākas arī kameras nosaukums „Meža pļava”.
SUGU_SAKUMI = {
    "stal": "staltbriedis", "brie": "staltbriedis", "bull": "staltbriedis", "gov": "staltbriedis",
    "tels": "staltbriedis", "teli": "staltbriedis", "tela": "staltbriedis", "telu": "staltbriedis",
    "stir": "stirna", "aln": "alnis", "mezac": "mežacūka", "cuk": "mežacūka",
    "laps": "lapsa", "jeno": "jenotsuns", "cit": "cits",
}
# „Govs” un „bullis” arī nozīmē staltbriedi, tāpēc atbildē pasaka, ka skaitā ir visas klases.
SUGAS_SKAIDROJUMS = {"staltbriedis": "staltbriedis (visas klases: buļļi, govis un teļi)"}


# ---------- palīgfunkcijas ----------

def _vardi(teksts):
    """Mazie burti bez garumzīmēm, sadalīti vārdos: „pie Meža pļavas” → ["pie", "meza", "plavas"]."""
    sadalits = unicodedata.normalize("NFD", teksts.lower())        # „ž” kļūst par „z” un atsevišķu zīmi
    return re.findall(r"[a-z0-9]+", "".join(z for z in sadalits if not unicodedata.combining(z)))


def _atpazit_sugu(teksts):
    """Suga no jebkura locījuma („brieži”, „cūkas”) vai None, ja tādas nav."""
    for vards in _vardi(teksts):
        for sakums, suga in SUGU_SAKUMI.items():
            if vards.startswith(sakums):
                return suga
    return None


def _atpazit_kameru(teksts):
    """Kamera pēc koda („RDE-01”) vai nosaukuma jebkurā locījumā („pie Ozolu barotavas”), citādi None."""
    vardi = _vardi(teksts)
    punkti = []
    for kamera in vaicajumi.kameras():
        if "".join(_vardi(kamera["kods"])) in "".join(vardi):
            return kamera
        # Vārdi sakrīt, ja pirmie četri burti ir vienādi un garums gandrīz tāds pats („meža” nav „mežacūka”).
        sakrit = sum(any(n[:4] == v[:4] and abs(len(n) - len(v)) <= 2 for v in vardi)
                     for n in _vardi(kamera["nosaukums"]))
        punkti.append((sakrit, kamera))
    labakais = max((p for p, _ in punkti), default=0)
    labakas = [k for p, k in punkti if p == labakais]
    return labakas[0] if labakais and len(labakas) == 1 else None


def _lapa(cels, **filtri):
    """Atbilstošās lapas adrese; savā datorā tikai ceļš, piemēram, /briedis/12."""
    adrese = os.getenv("RENDER_EXTERNAL_HOSTNAME")
    if filtri.get("dienas") not in (1, 7, 30):          # citu periodu saraksta lapā izvēlēties nevar
        filtri.pop("dienas", None)
    filtri = {k: v for k, v in filtri.items() if v}
    return (f"https://{adrese}" if adrese else "") + cels + (f"?{urlencode(filtri)}" if filtri else "")


def _apmeklejums(a):
    """Viens apmeklējums Claude atbildei. Tukšos laukus izlaiž."""
    ieraksts = {
        "laiks": laiks(a["laiks"]), "vieta": a["vieta"], "kamera": a["kamera"],
        "suga": a["suga"], "klase": a["klase"], "dzivnieku_skaits": a["skaits"], "bullis_nr": a["bullis"],
        "temperatura_c": a["temperatura"], "piezime": a["piezime"] or None,
        "parbaude": NEPARBAUDITS if a["statuss"] == "jāpārbauda" else None,
        "mi_drosiba_procentos": a["drosiba"], "lapa": _lapa(f"/apmeklejums/{a['id']}"),
    }
    return {k: v for k, v in ieraksts.items() if v is not None}


def _neparbauditi(apmeklejumi):
    return sum(a["statuss"] == "jāpārbauda" for a in apmeklejumi)


def _kas_ir():
    """Teikums, ko pievieno, ja nekas nav atrasts: kas datos vispār ir."""
    sugas = sorted({a["suga"] for a in vaicajumi.apmeklejumu_saraksts(limits=None)})
    kameras = [f"{k['kods']} {k['nosaukums']}" for k in vaicajumi.kameras()]
    return f"Datos ir šīs sugas: {', '.join(sugas) or 'nevienas'}. Kameras: {', '.join(kameras)}."


def _atbilde(riks, argumenti, ierakstu_skaits, atbilde):
    """Ieraksta žurnālā vienu rindu par izsaukumu un atgriež atbildi."""
    zurnals.info("MCP rīks %s, argumenti %s, atrasti ieraksti: %s", riks, argumenti, ierakstu_skaits)
    return atbilde


# ---------- rīki ----------

@mcp.tool(annotations=LASA)
def atrast_apmeklejumus(
    kamera: Annotated[str | None, Field(max_length=100, description="Kameras kods vai nosaukums, piemēram, RDE-01 vai Ozolu barotava")] = None,
    suga: Annotated[str | None, Field(max_length=100, description="Viena dzīvnieku suga, piemēram, mežacūka; katrai sugai izsauc atsevišķi")] = None,
    dienas: Annotated[int | None, Field(ge=1, le=365, description="Tikai pēdējās tik dienas, no 1 līdz 365")] = None,
) -> dict:
    """Lieto, ja jautā, kādi dzīvnieki, kad, cik reizes vai pie kuras kameras ir bijuši. Par konkrētu bulli ar numuru lieto brieza_kartite."""
    argumenti = {"kamera": kamera, "suga": suga, "dienas": dienas}
    atrasta_kamera = _atpazit_kameru(kamera) if kamera else None
    atrasta_suga = _atpazit_sugu(suga) if suga else None
    if suga and not atrasta_suga:
        return _atbilde("atrast_apmeklejumus", argumenti, 0, {
            "atrasts": False, "zinojums": f"Dzīvnieks „{suga}” datos nav atrasts. {_kas_ir()}"})
    if kamera and not atrasta_kamera:
        return _atbilde("atrast_apmeklejumus", argumenti, 0, {
            "atrasts": False, "zinojums": f"Kamera „{kamera}” nav atrasta. {_kas_ir()}"})

    kods = atrasta_kamera["kods"] if atrasta_kamera else None
    # limits=None nozīmē bez ierobežojuma: saskaita visus, bet uzskaita tikai jaunākos 50.
    visi = vaicajumi.apmeklejumu_saraksts(kamera=kods, suga=atrasta_suga, dienas=dienas, limits=None)
    atbilde = {
        "atrasts": bool(visi),
        "meklets": {"kamera": f"{kods} {atrasta_kamera['nosaukums']}" if kods else "visas kameras",
                    "suga": SUGAS_SKAIDROJUMS.get(atrasta_suga, atrasta_suga) or "visas sugas",
                    "periods": f"pēdējās dienas: {dienas}" if dienas else "viss laiks"},
        "apmeklejumu_skaits": len(visi),
        "dzivnieku_skaits": sum(a["skaits"] for a in visi),
        "neparbauditu_skaits": _neparbauditi(visi),
        "lapa": _lapa("/", kamera=kods, suga=atrasta_suga, dienas=dienas),
    }
    if visi:
        atbilde["apmeklejumi"] = [_apmeklejums(a) for a in visi[:50]]
        if len(visi) > 50:
            atbilde["piezime"] = f"Uzskaitīti jaunākie 50 no {len(visi)} apmeklējumiem."
    else:
        atbilde["zinojums"] = f"Šādu apmeklējumu nav. {_kas_ir()}"
    return _atbilde("atrast_apmeklejumus", argumenti, len(visi), atbilde)


@mcp.tool(annotations=LASA)
def brieza_kartite(numurs: Annotated[int, Field(description="Buļļa numurs, piemēram, 12")]) -> dict:
    """Lieto, ja jautā par konkrētu bulli pēc numura: kad un kur redzēts, cik reizes, kāds ir trofejas diapazons."""
    argumenti = {"numurs": numurs}
    b = vaicajumi.briedis(numurs, limits=None)
    if b is None:
        zinamie = ", ".join(str(n) for n in sorted(z["numurs"] for z in vaicajumi.briezi()))
        return _atbilde("brieza_kartite", argumenti, 0, {
            "atrasts": False, "zinojums": f"Bullis Nr. {numurs} nav atrasts. Zināmie numuri: {zinamie}."})

    visi = b["apmeklejumi"]
    pedejoreiz = None
    if visi:
        pedejoreiz = {"laiks": laiks(visi[0]["laiks"]), "vieta": visi[0]["vieta"], "kamera": visi[0]["kamera"]}
        if visi[0]["statuss"] == "jāpārbauda":
            pedejoreiz["parbaude"] = NEPARBAUDITS
            pedejoreiz["piezime"] = "Tas ir MI minējums, nevis fakts."
    atbilde = {
        "atrasts": True,
        "numurs": b["numurs"],
        "klase": b["klase"],
        "cic_diapazons": f"{b['cic_no']}–{b['cic_lidz']}",
        "cic_piezime": "CIC punktu diapazons ir orientējošs, tas nav medaļas vērtējums.",
        "pirmoreiz": datums(b["pirmoreiz"]),
        "apmeklejumu_skaits": b["skaits"],
        "neparbauditu_skaits": _neparbauditi(visi),
        "pedejoreiz": pedejoreiz,
        "lapa": _lapa(f"/briedis/{numurs}"),
        "apmeklejumi": [_apmeklejums(a) for a in visi[:10]],
    }
    if not visi:
        atbilde["zinojums"] = f"Bullis Nr. {numurs} ir sarakstā, bet neviena apmeklējuma datos nav."
    return _atbilde("brieza_kartite", argumenti, len(visi), atbilde)


@mcp.tool(annotations=LASA)
def kameru_stavoklis() -> dict:
    """Lieto, ja jautā par pašām kamerām: baterija, signāls, pēdējā saite, kurai kamerai jāmaina baterija."""
    kameras = vaicajumi.kameras()
    jamaina = [f"{k['kods']} {k['nosaukums']} ({k['baterija']} %)" for k in kameras if k["maina_bateriju"]]
    return _atbilde("kameru_stavoklis", {}, len(kameras), {
        "atrasts": bool(kameras),
        "zinojums": f"Jāmaina baterija: {', '.join(jamaina)}." if jamaina else "Nevienai kamerai baterija nav jāmaina.",
        "kameru_skaits": len(kameras),
        "kameras": [{
            "kamera": k["kods"], "vieta": k["nosaukums"],
            "baterija_procentos": k["baterija"],
            "ieteikums": "jāmaina baterija" if k["maina_bateriju"] else "baterija nav jāmaina",
            "signals": k["signals"], "pedeja_saite": laiks(k["pedeja_saite"]),
            "apmeklejumu_skaits": k["skaits"],
        } for k in kameras],
        "lapa": _lapa("/kameras"),
    })


@mcp.tool(annotations=LASA)
def noverojumu_kopsavilkums(
    dienas: Annotated[int, Field(ge=1, le=365, description="Pēdējās tik dienas, no 1 līdz 365")] = 30,
) -> dict:
    """Lieto, ja jautā kopumā par periodu: apmeklējumi pa sugām, aktīvākās stundas, cik rezultātu gaida pārbaudi."""
    k = vaicajumi.kopsavilkums(dienas)
    atbilde = {
        "atrasts": k["apmeklejumi"] > 0,
        "periods": f"pēdējās dienas: {dienas}",
        "apmeklejumu_skaits": k["apmeklejumi"],
        "dzivnieku_skaits": k["dzivnieki"],
        "gaida_parbaudi": k["japarbauda"],
        "pa_sugam": [{"suga": s["suga"], "apmeklejumu_skaits": s["apmeklejumi"], "dzivnieku_skaits": s["dzivnieki"]}
                     for s in k["sugas"]],
        "aktivakas_stundas": [{"stunda": f"{s['stunda']:02}:00–{s['stunda']:02}:59", "apmeklejumu_skaits": s["apmeklejumi"]}
                              for s in k["stundas"]],
        "lapa": _lapa("/", dienas=dienas),
    }
    if k["japarbauda"]:
        atbilde["piezime"] = f"Pārbaudi gaida: {k['japarbauda']}. Tie ir MI minējumi, nevis fakti."
    if not k["apmeklejumi"]:
        atbilde["zinojums"] = f"Šajā periodā apmeklējumu nav. {_kas_ir()}"
    return _atbilde("noverojumu_kopsavilkums", {"dienas": dienas}, k["apmeklejumi"], atbilde)


# ---------- savienojums ar lietotni ----------

def _aizsardziba():
    adrese = os.getenv("RENDER_EXTERNAL_HOSTNAME")      # Render šo mainīgo iestata pats
    if not adrese:
        return None                                      # savā datorā der noklusējums (localhost)
    return TransportSecuritySettings(allowed_hosts=[adrese], allowed_origins=[f"https://{adrese}", "https://claude.ai"])


mcp_lietotne = mcp.streamable_http_app(
    streamable_http_path="/mcp", stateless_http=True, json_response=True, transport_security=_aizsardziba())
