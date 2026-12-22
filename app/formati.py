"""Kā dati izskatās tekstā: laiks, nosaukumi, MI drošība un attēli. Lieto gan lapas, gan MCP rīki."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

RIGA = ZoneInfo("Europe/Riga")

SUGAS = ["staltbriedis", "stirna", "alnis", "mežacūka", "lapsa", "jenotsuns", "cits"]
KLASES = ["pieaudzis bullis", "jauns bullis", "govs", "teļš"]
STATUSI = ["jāpārbauda", "automātiski", "apstiprināts", "labots"]
STATUSU_NOSAUKUMI = {"jāpārbauda": "Jāpārbauda", "automātiski": "Noteica MI",
                     "apstiprināts": "Apstiprināts", "labots": "Labots"}

# (vienskaitlis, daudzskaitlis)
SUGU_VARDI = {"staltbriedis": ("staltbriedis", "staltbrieži"), "stirna": ("stirna", "stirnas"),
              "alnis": ("alnis", "aļņi"), "mežacūka": ("mežacūka", "mežacūkas"), "lapsa": ("lapsa", "lapsas"),
              "jenotsuns": ("jenotsuns", "jenotsuņi"), "cits": ("cits dzīvnieks", "citi dzīvnieki")}
KLASU_VARDI = {"pieaudzis bullis": ("pieaudzis bullis", "pieauguši buļļi"), "jauns bullis": ("jauns bullis", "jauni buļļi"),
               "govs": ("staltbriežu govs", "staltbriežu govis"), "teļš": ("staltbriežu teļš", "staltbriežu teļi")}


def laiks(kad):
    """22.12.2026. 05:42"""
    return kad.astimezone(RIGA).strftime("%d.%m.%Y. %H:%M")


def laiks_iss(kad, tagad=None):
    """šodien 05:42, vakar 23:55 vai 20.12.2026. 06:10"""
    kad, tagad = kad.astimezone(RIGA), (tagad or datetime.now(RIGA)).astimezone(RIGA)
    if kad.date() == tagad.date():
        return kad.strftime("šodien %H:%M")
    if kad.date() == tagad.date() - timedelta(days=1):
        return kad.strftime("vakar %H:%M")
    return laiks(kad)


def datums(diena):
    """14.09.2023."""
    return diena.strftime("%d.%m.%Y.")


def drosibas_vards(procenti):
    """90 un vairāk ir augsta, 80–89 vidēja, zem 80 zema drošība."""
    if procenti is None:
        return ""
    return "augsta" if procenti >= 90 else "vidēja" if procenti >= 80 else "zema"


def lielais(teksts):
    return teksts[:1].upper() + teksts[1:]


def nosaukums(a):
    """Virsraksts apmeklējumam: „Bullis Nr. 12”, „4 mežacūkas”, „Staltbriežu govs”."""
    if a["bullis"] and a["statuss"] != "jāpārbauda":
        return f"Bullis Nr. {a['bullis']}"
    vardi = KLASU_VARDI.get(a["klase"]) if a["suga"] == "staltbriedis" else None
    viens, daudzi = vardi or SUGU_VARDI[a["suga"]]
    if a["skaits"] == 1:
        return lielais(viens)
    # Latviešu valodā arī 21, 31 un 41 ir vienskaitlī, bet 11 ir daudzskaitlī.
    vienskaitlis = a["skaits"] % 10 == 1 and a["skaits"] % 100 != 11
    return f"{a['skaits']} {viens if vienskaitlis else daudzi}"


def jautajums(a):
    """Jautājums cilvēkam, ja MI nav drošs. Citādi tukšs teksts."""
    if a["statuss"] != "jāpārbauda":
        return ""
    if a["bullis"]:
        return f"Vai tas ir bullis Nr. {a['bullis']}?"
    vardi = KLASU_VARDI.get(a["klase"]) if a["suga"] == "staltbriedis" else None
    viens, daudzi = vardi or SUGU_VARDI[a["suga"]]
    return f"Vai tas ir {viens}?" if a["skaits"] == 1 else f"Vai tie ir {a['skaits']} {daudzi}?"


def attels(a):
    """Ilustrācijas adrese. Tās ir zīmētas, nevis īstas fotogrāfijas."""
    if a["suga"] == "staltbriedis":
        if a["bullis"] in (7, 12):
            fails = f"bullis_{a['bullis']}"
        else:
            fails = {"pieaudzis bullis": "bullis", "jauns bullis": "jauns_bullis", "teļš": "tels",
                     "govs": "govis" if a["skaits"] > 1 else "govs"}.get(a["klase"], "govs")
    else:
        fails = {"stirna": "stirna", "alnis": "alnis", "mežacūka": "mezacuka", "lapsa": "lapsa",
                 "jenotsuns": "jenotsuns"}.get(a["suga"], "cits")
    return f"/static/ilustracijas/{fails}.jpg"
