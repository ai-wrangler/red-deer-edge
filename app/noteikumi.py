"""Formas pārbaudes noteikumi. Šeit nav ne datubāzes, ne lapu koda, tāpēc tos var pārbaudīt atsevišķi."""
import re
from datetime import datetime

from .formati import KLASES, RIGA, SUGAS

BULLU_KLASES = ["jauns bullis", "pieaudzis bullis"]
JAU_REGISTRETS = "Šāds apmeklējums jau ir reģistrēts."  # to pamana datubāze (UNIQUE), nevis šis fails


def vesels(teksts):
    """Vesels skaitlis vai None. „2.5”, „abc”, „” un „1e3” nav veseli skaitļi."""
    teksts = teksts.strip().replace("−", "-").replace("–", "-")  # telefonā mīnusu mēdz ierakstīt kā „−”
    return int(teksts) if re.fullmatch(r"[+-]?[0-9]{1,9}", teksts) else None


def rigas_laiks(datums, laiks):
    """Datums un laiks no formas kā Rīgas laiks vai None, ja tie nav derīgi."""
    try:
        kad = datetime.strptime(f"{datums.strip()} {laiks.strip()}", "%Y-%m-%d %H:%M")
    except ValueError:
        return None
    # Ja gadu ieraksta ar diviem cipariem, pārlūks atsūta 0026. gadu. Tas nav derīgs datums.
    return kad.replace(tzinfo=RIGA) if kad.year >= 2000 else None


def parbaudi(forma, kameru_kodi, bullu_numuri):
    """Saņem formas laukus kā tekstu. Atgriež (dati, kludas); ja kļūdu nav, datus drīkst saglabāt."""
    lauki = ["kamera", "datums", "laiks", "suga", "klase", "skaits", "bullis", "temperatura", "piezime"]
    # Datubāze nepieņem nulles baitu, un pārlūks jaunu rindu sūta kā divas zīmes.
    f = {v: forma.get(v, "").replace("\x00", "").replace("\r\n", "\n").strip() for v in lauki}
    kludas = {}

    if f["kamera"] not in kameru_kodi:
        kludas["kamera"] = "Izvēlies kameru no saraksta."

    if f["suga"] not in SUGAS:
        kludas["suga"] = "Izvēlies sugu no saraksta."

    laiks = rigas_laiks(f["datums"], f["laiks"])
    if laiks is None:
        kludas["laiks"] = "Ievadi datumu un laiku."
    elif laiks > datetime.now(RIGA):
        kludas["laiks"] = "Laiks nevar būt nākotnē."

    skaits = vesels(f["skaits"])
    if skaits is None or not 1 <= skaits <= 50:
        kludas["skaits"] = "Skaitam jābūt veselam skaitlim no 1 līdz 50."

    temperatura = vesels(f["temperatura"])
    if f["temperatura"] and (temperatura is None or not -45 <= temperatura <= 45):
        kludas["temperatura"] = "Temperatūrai jābūt no −45 līdz 45 °C."

    if f["klase"] and f["klase"] not in KLASES:
        kludas["klase"] = "Izvēlies klasi no saraksta."
    elif f["klase"] and f["suga"] in SUGAS and f["suga"] != "staltbriedis":
        kludas["klase"] = "Klasi var norādīt tikai staltbriedim."

    bullis = vesels(f["bullis"])
    if f["bullis"] and f["klase"] not in BULLU_KLASES:
        kludas["bullis"] = "Bulli ar numuru var norādīt tikai tad, ja klase ir „jauns bullis” vai „pieaudzis bullis”."
    elif f["bullis"] and bullis not in bullu_numuri:
        kludas["bullis"] = "Izvēlies bulli no saraksta."

    if len(f["piezime"]) > 300:
        kludas["piezime"] = "Piezīme ir par garu: atļautas 300 rakstzīmes."

    dati = {"kamera": f["kamera"], "bullis": bullis, "laiks": laiks, "suga": f["suga"], "klase": f["klase"] or None,
            "skaits": skaits, "temperatura": temperatura, "piezime": f["piezime"]}
    return dati, kludas
