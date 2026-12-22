"""Red Deer Edge: tīmekļa lapas un MCP serveris vienā lietotnē."""
import os
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated

import psycopg
from fastapi import Depends, FastAPI, Form, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from psycopg.errors import UniqueViolation
from starlette.datastructures import MutableHeaders
from starlette.exceptions import HTTPException

from . import db, formati, vaicajumi
from .mcp_serveris import RIKI, mcp, mcp_lietotne
from .noteikumi import JAU_REGISTRETS, parbaudi

PERIODI = [("1", "24 stundas"), ("7", "7 dienas"), ("30", "30 dienas")]
JAUTAJUMI = ["Kad un kur pēdējoreiz redzēts bullis Nr. 12?",
             "Kurai kamerai jāmaina baterija?",
             "Cik reizes pie Ozolu barotavas bijušas mežacūkas?",
             "Kādi dzīvnieki šonedēļ redzēti visbiežāk un kurās stundās?"]


@asynccontextmanager
async def dzive(app):
    """Kas notiek, lietotnei sākot darbu (pirms yield) un beidzot to (pēc yield)."""
    db.pool.open(wait=True, timeout=30)
    db.migret()
    db.sakumdati()
    async with mcp.session_manager.run():
        yield
    db.pool.close()


app = FastAPI(title="Red Deer Edge", lifespan=dzive, docs_url=None, redoc_url=None, openapi_url=None)
app.router.routes.extend(mcp_lietotne.routes)  # adrese /mcp
app.mount("/static", StaticFiles(directory=db.SAKNE / "static"))

# Jinja2 pati pārveido < un > par drošu tekstu, tāpēc <script> piezīmē paliek tikai teksts.
veidnes = Jinja2Templates(directory=db.SAKNE / "templates")
veidnes.env.globals["STATUSU_NOSAUKUMI"] = formati.STATUSU_NOSAUKUMI
for filtrs in (formati.laiks, formati.laiks_iss, formati.datums, formati.drosibas_vards, formati.lielais,
               formati.nosaukums, formati.jautajums, formati.attels):
    veidnes.env.filters[filtrs.__name__] = filtrs


# ---------- drošības galvenes ----------

GALVENES = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; form-action 'self'; "
                               "frame-ancestors 'none'; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
}


class DrosibasGalvenes:
    """Starpslānis: pievieno drošības galvenes katrai atbildei un neko citu nemaina."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        async def sutit(zina):
            if zina["type"] == "http.response.start":
                MutableHeaders(scope=zina).update(GALVENES)
            await send(zina)

        await self.app(scope, receive, sutit)


app.add_middleware(DrosibasGalvenes)


# ---------- kļūdas ----------

KLUDAS = {
    404: ("Nav atrasts", "Šādas lapas vai ieraksta nav. Pārbaudi adresi."),
    405: ("Tā nevar", "Šajā adresē tādu darbību veikt nevar."),
    422: ("Nederīgi dati", "Serveris nesaprata atsūtītos datus. Atver formu vēlreiz."),
    500: ("Kaut kas nogāja greizi", "Kļūda ir serverī, nevis pie tevis. Pamēģini vēlreiz."),
    503: ("Datubāze neatbild", "Datubāze šobrīd neatbild. Pamēģini pēc minūtes."),
}


def kludas_atbilde(request, kods, galvenes=None):
    """Kļūda kā lapa cilvēkam vai kā JSON, ja adrese sākas ar /api/."""
    virsraksts, teksts = KLUDAS.get(kods, ("Neizdevās", "Pieprasījumu neizdevās izpildīt."))
    galvenes = {**GALVENES, **(galvenes or {})}
    if request.url.path.startswith("/api/"):
        return JSONResponse({"kods": kods, "kluda": teksts}, kods, galvenes)
    dati = {"lapa": "", "kods": kods, "virsraksts": virsraksts, "teksts": teksts}
    return veidnes.TemplateResponse(request, "kluda.html", dati, kods, galvenes)


@app.exception_handler(HTTPException)
def http_kluda(request, kluda):
    """Nezināma adrese (404), nepareiza darbība (405) un citas HTTP kļūdas."""
    return kludas_atbilde(request, kluda.status_code, kluda.headers)


@app.exception_handler(RequestValidationError)
def nederigi_dati(request, kluda):
    """Ja adresē skaitļa vietā ir „abc” vai pārāk liels skaitlis, tāda ieraksta nav."""
    adrese = any(k["loc"][0] == "path" for k in kluda.errors())
    return kludas_atbilde(request, 404 if adrese else 422)


@app.exception_handler(psycopg.OperationalError)
def datubaze_neatbild(request, kluda):
    """Arī PoolTimeout (krājumā nav brīva savienojuma) ir OperationalError paveids."""
    return kludas_atbilde(request, 503)


@app.exception_handler(Exception)
def negaidita_kluda(request, kluda):
    """Lietotājs redz īsu tekstu; sīkāka informācija paliek servera žurnālā."""
    return kludas_atbilde(request, 500)


# ---------- palīgfunkcijas ----------

# Skaitlis adresē: no 1 līdz lielākajam, kas ietilpst datubāzes tipā integer.
Numurs = Annotated[int, Path(ge=1, le=2_147_483_647)]


def vai_404(ieraksts):
    """Atgriež ierakstu vai rāda „Nav atrasts”, ja datubāze neko neatrada."""
    if ieraksts is None:
        raise HTTPException(404)
    return ieraksts


def filtri_no_adreses(teksts: str = "", kamera: str = "", suga: str = "", statuss: str = "", dienas: str = ""):
    """Filtri no adreses. Nezināmu vērtību neņem vērā, it kā tās nebūtu."""
    kodi = [k["kods"] for k in vaicajumi.kameras()]
    return {
        "teksts": teksts.replace("\x00", "").strip()[:100],
        "kamera": kamera if kamera in kodi else "",
        "suga": suga if suga in formati.SUGAS else "",
        "statuss": statuss if statuss in formati.STATUSI else "",
        "dienas": dienas if dienas in dict(PERIODI) else "",
    }


Filtri = Annotated[dict, Depends(filtri_no_adreses)]


def atrast(filtri):
    """Apmeklējumi pēc filtriem: tos pašus rāda gan sākumlapa, gan /api/apmeklejumi."""
    return vaicajumi.apmeklejumu_saraksts(**{**filtri, "dienas": int(filtri["dienas"] or 0)})


def formas_lauki(kamera: str = Form(""), datums: str = Form(""), laiks: str = Form(""), suga: str = Form(""),
                 klase: str = Form(""), skaits: str = Form(""), bullis: str = Form(""),
                 temperatura: str = Form(""), piezime: str = Form("")):
    """Formas lauki tieši tā, kā cilvēks tos ierakstīja. Tos pārbauda noteikumi.py."""
    return {"kamera": kamera, "datums": datums, "laiks": laiks, "suga": suga, "klase": klase, "skaits": skaits,
            "bullis": bullis, "temperatura": temperatura, "piezime": piezime}


Forma = Annotated[dict, Depends(formas_lauki)]


def radit_formu(request, apmeklejuma_id, vertibas, kludas):
    """Viena forma diviem darbiem: jaunam apmeklējumam (id ir None) un labošanai."""
    jauns = apmeklejuma_id is None
    adrese = "/apmeklejums/jauns" if jauns else f"/apmeklejums/{apmeklejuma_id}/labot"
    izveles = {"kameras": vaicajumi.kameras(), "sugas": formati.SUGAS, "klases": formati.KLASES,
               "bulli": sorted(b["numurs"] for b in vaicajumi.briezi())}
    return veidnes.TemplateResponse(request, "forma.html", {
        "lapa": "apmeklejumi", "virsraksts": "Pievienot apmeklējumu" if jauns else "Labot apmeklējumu",
        "darbiba": adrese, "atcelt": "/" if jauns else f"/apmeklejums/{apmeklejuma_id}",
        "vertibas": vertibas, "kludas": kludas, "izveles": izveles}, 422 if kludas else 200)


def saglabat_formu(request, apmeklejuma_id, forma):
    """Pārbauda un saglabā. Ja ir kļūdas, rāda to pašu formu ar cilvēka ierakstītajām vērtībām."""
    dati, kludas = parbaudi(forma, [k["kods"] for k in vaicajumi.kameras()], [b["numurs"] for b in vaicajumi.briezi()])
    if not kludas:
        try:
            if apmeklejuma_id is None:
                apmeklejuma_id = vaicajumi.pievienot(dati)
            else:
                vaicajumi.labot(apmeklejuma_id, dati)
            # 303: pārlūks pats atver apmeklējuma lapu, tāpēc pārlādēšana neko nesaglabā otrreiz.
            return RedirectResponse(f"/apmeklejums/{apmeklejuma_id}?saglabats=1", 303)
        except UniqueViolation:
            kludas = {"visparigi": JAU_REGISTRETS}
    return radit_formu(request, apmeklejuma_id, forma, kludas)


# ---------- lapas ----------
# Funkcijas ir parastas „def”, jo datubāzes izsaukumi gaida atbildi; FastAPI katru izpilda savā pavedienā.

@app.get("/")
def saraksts(request: Request, filtri: Filtri):
    izveles = {"kameras": vaicajumi.kameras(), "sugas": formati.SUGAS, "statusi": formati.STATUSI, "periodi": PERIODI}
    return veidnes.TemplateResponse(request, "saraksts.html", {
        "lapa": "apmeklejumi", "apmeklejumi": atrast(filtri), "skaitli": vaicajumi.skaitli(),
        "filtri": filtri, "filtrets": any(filtri.values()), "izveles": izveles})


# Adresei /apmeklejums/jauns jābūt pirms /apmeklejums/{id}, citādi „jauns” uzskatītu par numuru.
@app.get("/apmeklejums/jauns")
def jauns(request: Request):
    tagad = datetime.now(formati.RIGA)
    return radit_formu(request, None, {
        "kamera": "", "datums": tagad.strftime("%Y-%m-%d"), "laiks": tagad.strftime("%H:%M"), "suga": "staltbriedis",
        "klase": "", "skaits": "1", "bullis": "", "temperatura": "", "piezime": ""}, {})


@app.post("/apmeklejums/jauns")
def pievienot(request: Request, forma: Forma):
    return saglabat_formu(request, None, forma)


@app.get("/apmeklejums/{id}")
def apmeklejums(request: Request, id: Numurs, saglabats: str = "", apstiprinats: str = ""):
    a = vai_404(vaicajumi.apmeklejums(id))
    zinojums = None
    if saglabats:
        zinojums = "Apmeklējums ir saglabāts."
    elif apstiprinats and a["statuss"] == "apstiprināts":
        zinojums = "Paldies! Apmeklējums ir apstiprināts."
    return veidnes.TemplateResponse(request, "apmeklejums.html", {"lapa": "apmeklejumi", "a": a, "zinojums": zinojums})


@app.post("/apmeklejums/{id}/apstiprinat")
def apstiprinat(id: Numurs):
    vai_404(vaicajumi.apmeklejums(id))
    vaicajumi.apstiprinat(id)
    return RedirectResponse(f"/apmeklejums/{id}?apstiprinats=1", 303)


@app.get("/apmeklejums/{id}/labot")
def labot(request: Request, id: Numurs):
    a = vai_404(vaicajumi.apmeklejums(id))
    laiks = a["laiks"].astimezone(formati.RIGA)
    return radit_formu(request, id, {
        "kamera": a["kamera"], "datums": laiks.strftime("%Y-%m-%d"), "laiks": laiks.strftime("%H:%M"),
        "suga": a["suga"], "klase": a["klase"] or "", "skaits": str(a["skaits"]), "bullis": str(a["bullis"] or ""),
        "temperatura": "" if a["temperatura"] is None else str(a["temperatura"]), "piezime": a["piezime"]}, {})


@app.post("/apmeklejums/{id}/labot")
def saglabat_labojumu(request: Request, id: Numurs, forma: Forma):
    vai_404(vaicajumi.apmeklejums(id))
    return saglabat_formu(request, id, forma)


@app.get("/briezi")
def briezi(request: Request):
    return veidnes.TemplateResponse(request, "briezi.html", {"lapa": "briezi", "briezi": vaicajumi.briezi()})


@app.get("/briedis/{numurs}")
def briedis(request: Request, numurs: Numurs):
    b = vai_404(vaicajumi.briedis(numurs))
    return veidnes.TemplateResponse(request, "briedis.html", {"lapa": "briezi", "b": b})


@app.get("/kameras")
def kameras(request: Request):
    return veidnes.TemplateResponse(request, "kameras.html", {"lapa": "kameras", "kameras": vaicajumi.kameras()})


@app.get("/jautat-claude")
def jautat_claude(request: Request):
    publiska = os.getenv("RENDER_EXTERNAL_HOSTNAME")  # Render šo mainīgo iestata pats
    adrese = f"https://{publiska}/mcp" if publiska else f"http://127.0.0.1:{request.scope['server'][1]}/mcp"
    return veidnes.TemplateResponse(request, "jautat.html", {
        "lapa": "claude", "mcp_adrese": adrese, "riki": RIKI, "jautajumi": JAUTAJUMI})


# ---------- tie paši dati kā JSON (tikai lasīšanai) ----------

@app.get("/api/apmeklejumi")
def api_apmeklejumi(filtri: Filtri):
    return atrast(filtri)


@app.get("/api/briezi/{numurs}")
def api_briedis(numurs: Numurs):
    return vai_404(vaicajumi.briedis(numurs))


@app.get("/api/kameras")
def api_kameras():
    return vaicajumi.kameras()


@app.get("/veseliba")
def veseliba():
    """Render ar šo adresi pārbauda, vai lietotne strādā."""
    return {"ok": True}
