# Build prompt: Red Deer Edge web app with an MCP server

Open Claude Code on an empty GitHub repository and paste everything below this line.

---

## 1. Role

You are a senior Python web developer working in my GitHub repository. I am a student and must explain every part at an oral defence, so choose simple, readable code over clever code. Write all interface text, documents, code comments and commit messages in Latvian, with correct diacritics.

## 2. Goal

Build **Red Deer Edge**, a log of the animals that wildlife cameras record for Latvian hunters. People read and change the data on web pages. Claude reads the same data through an MCP server that lives in the same app.

This is my course final project, "Noslēguma darbs: tīmekļa lietotne ar MCP serveri". It is graded pass or fail and is due on 22 December 2026. Finish Stage 1 (section 6) completely before you start Stage 2.

Every one of these must be true:

| No. | Requirement | How the lecturer checks it |
| --- | --- | --- |
| O1 | At least 3 views: a list with search or filter, one record, a form to add or change data | Opens the page on a computer and a phone |
| O2 | At least 2 related tables and 15 records; data survives a server restart | Adds a record, restarts the server, looks for the record |
| O3 | The server rejects at least 2 kinds of invalid input and shows a clear message | Enters invalid data |
| O4 | At least 3 read-only MCP tools; each description says when to use it; a tool says so when nothing is found | Asks Claude questions and compares the answers with the page |
| O5 | Page and MCP server stay online until I am graded | Opens both addresses |
| O6 | At least 8 commits with clear names that show how the work grew | Reads the commit history |
| O7 | No passwords or keys in the code or Git history; data is invented or public | Searches the repository and its history |

## 3. Technologies

- Python 3.13, FastAPI, Jinja2 templates, plain CSS and a little plain JavaScript. No build step and no frontend framework.
- PostgreSQL through psycopg 3 with SQL written by hand. No ORM, so that I can explain every query. My course used MySQL and SQLite, so explain in a comment anything that only Postgres does.
- MCP Python SDK 2.x, streamable HTTP, in the same process as the pages.
- Render Blueprint: one free web service and one free Postgres database, both in Frankfurt.
- pytest and GitHub Actions.

These versions were tested together on 22 December 2026. Pin them in `requirements.txt`:

```
fastapi==0.168.4
uvicorn[standard]==0.58.0
jinja2==3.1.6
python-multipart==0.0.37
psycopg[binary,pool]==3.3.10
mcp==2.4.0
tzdata
```

Files:

```
app/main.py            pages, forms, REST API, start-up
app/mcp_serveris.py    the four MCP tools
app/vaicajumi.py       every SQL query, shared by the pages and the MCP tools
app/noteikumi.py       validation rules and their messages
app/db.py              connection pool, migrations, first-run data
app/sakumdati.py       invented cameras, stags and visits
migracijas/001_sakums.sql
templates/  static/    pages, styles, illustrations
tests/
docs/                  TEHNISKAIS_APRAKSTS.md, LIETOTAJA_PAMACIBA.md, AIZSTAVESANA.md,
                       arhitektura.svg, prezentacija.html, ekranuznemumi/
render.yaml  requirements.txt  requirements-dev.txt  .env.example  .gitignore
README.md  CLAUDE.md  uzvednes.md  .github/workflows/testi.yml
```

## 4. Functions

### 4.1 Database

Use this schema as `migracijas/001_sakums.sql`. It has been run on PostgreSQL 16.

```sql
CREATE TABLE kameras (
  id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  kods          text NOT NULL UNIQUE,
  nosaukums     text NOT NULL,
  baterija      smallint NOT NULL CHECK (baterija BETWEEN 0 AND 100),
  signals       text NOT NULL CHECK (signals IN ('labs', 'vājš', 'nav')),
  pedeja_saite  timestamptz NOT NULL
);

CREATE TABLE briezi (
  id         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  numurs     integer NOT NULL UNIQUE CHECK (numurs > 0),
  klase      text NOT NULL CHECK (klase IN ('jauns bullis', 'pieaudzis bullis')),
  cic_no     smallint NOT NULL,
  cic_lidz   smallint NOT NULL,
  pirmoreiz  date NOT NULL,
  seko       boolean NOT NULL DEFAULT false,
  CHECK (cic_no <= cic_lidz)
);

CREATE TABLE apmeklejumi (
  id           integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  kamera_id    integer NOT NULL REFERENCES kameras (id) ON DELETE RESTRICT,
  briedis_id   integer REFERENCES briezi (id) ON DELETE SET NULL,
  laiks        timestamptz NOT NULL,
  suga         text NOT NULL,
  klase        text,
  skaits       smallint NOT NULL DEFAULT 1 CHECK (skaits BETWEEN 1 AND 50),
  drosiba      smallint CHECK (drosiba BETWEEN 0 AND 100),
  statuss      text NOT NULL CHECK (statuss IN ('automātiski', 'jāpārbauda', 'apstiprināts', 'labots')),
  temperatura  smallint CHECK (temperatura BETWEEN -45 AND 45),
  piezime      text NOT NULL DEFAULT '' CHECK (char_length(piezime) <= 300),
  izveidots    timestamptz NOT NULL DEFAULT now(),
  UNIQUE (kamera_id, laiks, suga)
);
CREATE INDEX apmeklejumi_laiks_idx ON apmeklejumi (laiks DESC);
```

Relations: one camera has many visits; one stag has many visits; a visit may have no stag. A camera with visits cannot be deleted. Deleting a stag keeps its visits and only clears the link.

Meaning of the fields:

- `drosiba` is the camera AI's certainty in percent. A record typed in by a person has no certainty.
- `statuss`: certainty of 80 or more gives `automātiski`; below 80 gives `jāpārbauda`, which the page shows as a question, not a fact. The confirm button sets `apstiprināts`. Changing the species, class or stag sets `labots`. A record typed in by a person starts as `apstiprināts`.
- `cic_no` and `cic_lidz` are the ends of an indicative trophy range in CIC points. Never show it as a medal verdict.

At start-up, run each migration file once (keep a `migracijas` table with the file names), then add the first-run data only if `kameras` is empty. Take a Postgres advisory lock around both. A restart must never add, change or remove records.

### 4.2 Invented first-run data

Times are minutes before the first start, rounded to a full minute.

Cameras (code, name, battery %, signal, last contact in minutes): RDE-01 Ozolu barotava 80 labs 12 · RDE-02 Purva stiga 34 vājš 60 · RDE-03 Meža pļava 12 nav 540.

Stags (number, class, CIC range, first seen, followed): 12 pieaudzis bullis 185–201, 2023-09-14, yes · 7 pieaudzis bullis 198–224, 2024-09-02, yes · 3 pieaudzis bullis 171–189, 2025-09-21, no · 9 pieaudzis bullis 158–178, 2026-10-03, no · 15 jauns bullis 136–160, 2026-09-18, no · 4 pieaudzis bullis 191–207, 2023-08-30, no.

| Min. ago | Camera | suga | klase | skaits | drosiba | Stag | °C | piezime |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 70 | RDE-02 | stirna | | 1 | 93 | | 2 | |
| 145 | RDE-02 | staltbriedis | pieaudzis bullis | 1 | 74 | 7 | 1 | Vai tas ir bullis Nr. 7? |
| 168 | RDE-01 | staltbriedis | pieaudzis bullis | 1 | 97 | 12 | 1 | |
| 255 | RDE-02 | alnis | | 1 | 76 | | 0 | |
| 380 | RDE-01 | mežacūka | | 4 | 95 | | 0 | Cūka ar sivēniem |
| 515 | RDE-01 | staltbriedis | govs | 1 | 71 | | -1 | Var būt arī stirna |
| 660 | RDE-02 | lapsa | | 1 | 91 | | -1 | |
| 925 | RDE-03 | staltbriedis | govs | 3 | 96 | | 2 | Govis ar teļu |
| 1570 | RDE-01 | staltbriedis | pieaudzis bullis | 1 | 96 | 3 | 0 | |
| 1655 | RDE-02 | stirna | | 2 | 94 | | -2 | |
| 1740 | RDE-01 | jenotsuns | | 1 | 92 | | -2 | |
| 1895 | RDE-01 | staltbriedis | jauns bullis | 1 | 94 | 15 | -1 | |
| 1985 | RDE-02 | staltbriedis | pieaudzis bullis | 1 | 95 | | -1 | Bullis bez numura |
| 2655 | RDE-01 | staltbriedis | govs | 2 | 95 | | 3 | |
| 3020 | RDE-01 | staltbriedis | pieaudzis bullis | 1 | 98 | 12 | 0 | |
| 3135 | RDE-03 | staltbriedis | pieaudzis bullis | 1 | 93 | 9 | -3 | |
| 3300 | RDE-01 | mežacūka | | 5 | 97 | | -2 | |
| 3725 | RDE-02 | staltbriedis | pieaudzis bullis | 1 | 96 | 7 | 1 | |

### 4.3 Pages

| Address | View |
| --- | --- |
| `/` | Visit list, newest first. Search text plus filters for camera, species, status and period. Three tiles above it: visits in the last 24 hours, results waiting for a check, cameras that need attention |
| `/apmeklejums/{id}` | One visit, with buttons "Apstiprināt" (only for `jāpārbauda`) and "Labot" |
| `/apmeklejums/jauns` and `/apmeklejums/{id}/labot` | The form to add or change a visit |
| `/briezi` and `/briedis/{numurs}` | Stag list; stag card with the CIC range and all its visits |
| `/kameras` | Cameras with battery, signal and last contact |
| `/jautat-claude` | MCP address with a copy button, the tool list, four sample questions, and the steps to connect Claude |
| `/api/apmeklejumi`, `/api/briezi/{numurs}`, `/api/kameras` | The same data as read-only JSON |
| `/veseliba` | Health check for Render |

There is no delete function on the pages, because there is no login in Stage 1.

### 4.4 Validation

Check everything on the server, in `app/noteikumi.py`. On an error, answer with status 422 and show the form again with the values kept, a summary at the top and the message under its field. Put `novalidate` on the form, so that the lecturer sees the server's message and not the browser's.

| Rule | Message |
| --- | --- |
| Camera must exist | Izvēlies kameru no saraksta. |
| Species: staltbriedis, stirna, alnis, mežacūka, lapsa, jenotsuns or cits | Izvēlies sugu no saraksta. |
| Date and time required | Ievadi datumu un laiku. |
| Time not in the future (Europe/Riga) | Laiks nevar būt nākotnē. |
| Count is a whole number from 1 to 50 | Skaitam jābūt veselam skaitlim no 1 līdz 50. |
| Temperature empty or from −45 to 45 | Temperatūrai jābūt no −45 līdz 45 °C. |
| Class (teļš, govs, jauns bullis, pieaudzis bullis) only for staltbriedis | Klasi var norādīt tikai staltbriedim. |
| A numbered stag only with class jauns bullis or pieaudzis bullis | Bulli ar numuru var norādīt tikai tad, ja klase ir „jauns bullis” vai „pieaudzis bullis”. |
| Note up to 300 characters | Piezīme ir par garu: atļautas 300 rakstzīmes. |
| Same camera, time and species already exists | Šāds apmeklējums jau ir reģistrēts. |

### 4.5 MCP server at `/mcp`

Four tools. Use these descriptions, because Claude picks a tool by its description.

| Tool | Input | Description | Returns |
| --- | --- | --- | --- |
| `atrast_apmeklejumus` | `kamera`, `suga`, `dienas`, all optional | Lieto, ja jautā, kādi dzīvnieki, kad, cik reizes vai pie kuras kameras ir bijuši. Par konkrētu bulli ar numuru lieto brieza_kartite. | Number of visits, number of animals, the newest 50 visits |
| `brieza_kartite` | `numurs` | Lieto, ja jautā par konkrētu bulli pēc numura: kad un kur redzēts, cik reizes, kāds ir trofejas diapazons. | Class, CIC range, number of visits, last visit, the newest 10 visits |
| `kameru_stavoklis` | none | Lieto, ja jautā par pašām kamerām: baterija, signāls, pēdējā saite, kurai kamerai jāmaina baterija. | All cameras; "jāmaina baterija" when battery is below 20 % |
| `noverojumu_kopsavilkums` | `dienas`, default 30 | Lieto, ja jautā kopumā par periodu: apmeklējumi pa sugām, aktīvākās stundas, cik rezultātu gaida pārbaudi. | Counts by species, the three busiest hours, results waiting for a check |

Rules for all four:

- Read only. Start each tool's database transaction with `SET TRANSACTION READ ONLY`, so that even a mistake in the code cannot write.
- When nothing is found, say so in a sentence and say what does exist, for example "Bullis Nr. 99 nav atrasts. Zināmie numuri: 3, 4, 7, 9, 12, 15."
- Show times as Europe/Riga text in the same format as the page, `22.12.2026. 05:42`, and include the address of the matching page.
- Recognise species in any Latvian form: lower-case, strip diacritics, compare the first four letters. "briedis", "brieži" and "bullis" mean staltbriedis; "cūka" means mežacūka. If the species is unknown, answer "nav atrasts" and list the known ones.
- Mark results that wait for a check as "vēl nav pārbaudīts", so that Claude does not report a guess as a fact.
- Write one log line per call: tool name, arguments, number of records found. The course's security checklist asks for this. Never log `DATABASE_URL`.
- No sign-in, on purpose: the data is invented, the tools only read, and the lecturer's sample works the same way. The course slides say that a server without sign-in must never be public, so give this reason in the technical description, and say that real data would need OAuth 2.1, which claude.ai supports.

### 4.6 Look

Calm field-notebook style: spruce green on pale birch paper. Orange appears only where the user has to answer something. Red appears only for a camera problem or a wrong input. Design for a 390 px phone first, because hunters use it outdoors with cold hands.

```css
:root {
  --bg:#EEF0EA; --surface:#FBFCF8; --surface-2:#E3E7DE; --ink:#141C18; --ink-2:#47544D;
  --rule:#C9D0C6; --rule-strong:#6E7B73; --primary:#1E4A39; --on-primary:#FFFFFF;
  --attn:#AD3F0C; --attn-bg:#FBE6DA; --ok:#2E6B4A; --warn:#7D5800; --crit:#A3261F;
  --gold:#A87B12; --silver:#6F7A82; --bronze:#8F532C; --frame:#0B0F0D; --frame-ink:#E8EDE6;
}
@media (prefers-color-scheme: dark) { :root {
  --bg:#0D1411; --surface:#151E1A; --surface-2:#1D2823; --ink:#E6ECE6; --ink-2:#A9B6AE;
  --rule:#2B3832; --rule-strong:#74837B; --primary:#7CC4A0; --on-primary:#0D1411;
  --attn:#F08A4B; --attn-bg:#3A2114; --ok:#7CC4A0; --warn:#E0B341; --crit:#F0736B;
  --gold:#E2B94A; --silver:#B4BEC6; --bronze:#CF8A5A; --frame:#000000; --frame-ink:#E8EDE6;
} }
```

- Type: Barlow Semi Condensed 600 for headings, IBM Plex Sans for text (17 px, line height 1.35), IBM Plex Mono for times, codes and percentages. Keep the font files in `static/`, so that the Content-Security-Policy does not have to allow another site.
- Shape: cards with a 12 px radius, controls 8 px, touch targets at least 48 px high, 16 px page margin.
- Navigation: four tabs, "Apmeklējumi", "Brieži", "Kameras", "Jautā Claude". On a phone they sit at the bottom; from 900 px wide they become a rail on the left and the content is at most 1120 px wide.
- Visit in the list: illustration on the left; on the right the species as a heading, the class or stag number, camera name and time, the certainty and a status chip. A visit that waits for a check has a tinted orange strip under it with the question, for example "Vai tas ir bullis Nr. 7?", and the word "Pārbaudīt".
- Certainty: always a dot, the percentage and a word. 90 and above "augsta" (full dot), 80–89 "vidēja" (half dot), below 80 "zema" (hollow dot).
- One visit: a large illustration on a dark mat with a strip of camera data under it in mono type (time · temperature · camera code), then the facts, then the buttons. "Apstiprināt" is the main button.
- Stag card: a scale from 130 to 230 CIC points with marks at 170 (bronza), 190 (sudrabs) and 210 (zelts), and the stag's range drawn as a bar on it. Caption: "Orientējošs diapazons, nevis medaļas spriedums."
- Illustrations: if `static/ilustracijas/` already holds pictures, use them. Otherwise draw one simple SVG silhouette per species there, on a day, dusk or night background chosen from the hour.
- If I attach pictures of the screens, follow them; where they and this text differ, this text wins.
- Footer on every page: "Dati ir izdomāti. Attēli ir ilustrācijas. Kursa noslēguma darbs."
- Also design the empty result ("Nekas neatbilst filtriem." with a "Notīrīt filtrus" button), the not-found page and the database error ("Datubāze šobrīd neatbild. Pamēģini pēc minūtes.").

## 5. Constraints

- Keep `DATABASE_URL` only in the environment. `.env` is in `.gitignore`; `.env.example` holds names without values. Before every commit, check that no secret is staged.
- Use query parameters in all SQL. Leave Jinja2 autoescaping on. Send Content-Security-Policy, `X-Content-Type-Options` and `Referrer-Policy` headers.
- Everything is public, so use no real people, coordinates or addresses, and say so next to the note field: "Piezīmes redz visi. Neraksti personas datus."
- Do not add a login, uploads, maps or a connection to the real camera in Stage 1.
- The lecturer allows ideas from his sample project "Plaukts" if the prompt log names them. If you use any, record it in `uzvednes.md`.

These traps were found by testing, so handle them from the start:

1. `FastMCP` does not exist in `mcp` 2.x. Use `from mcp.server import MCPServer`.
2. By default the MCP endpoint accepts only localhost and answers a public address with `421 Invalid Host header`. Pass `transport_security` with Render's host name.
3. The MCP session manager must run inside the app's lifespan.
4. Add the MCP routes to the app's own router. Mounting the MCP app at `/` would swallow the not-found page.
5. Use root-relative links such as `/static/stils.css`. Behind Render's proxy, `url_for()` can produce `http://` links that browsers block.

Tested wiring:

```python
# app/mcp_serveris.py
import os
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

mcp = MCPServer("Red Deer Edge", instructions="Meža kameru novērojumi. Dati ir izdomāti. Rīki datus tikai lasa.")
LASA = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

# each tool: @mcp.tool(annotations=LASA), the description as its docstring,
# and parameters as Annotated[..., Field(description="...")]

def _aizsardziba():
    adrese = os.getenv("RENDER_EXTERNAL_HOSTNAME")   # Render sets this itself
    if not adrese:
        return None                                   # the default (localhost) is right on my own computer
    return TransportSecuritySettings(
        allowed_hosts=[adrese], allowed_origins=[f"https://{adrese}", "https://claude.ai"])

mcp_lietotne = mcp.streamable_http_app(
    streamable_http_path="/mcp", stateless_http=True, json_response=True,
    transport_security=_aizsardziba())

# app/main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI
from . import db
from .mcp_serveris import mcp, mcp_lietotne

@asynccontextmanager
async def dzive(app):
    db.pool.open(wait=True, timeout=30)
    db.migret()
    db.sakumdati()
    async with mcp.session_manager.run():
        yield
    db.pool.close()

app = FastAPI(title="Red Deer Edge", lifespan=dzive)
app.router.routes.extend(mcp_lietotne.routes)
```

```yaml
# render.yaml
services:
  - type: web
    name: red-deer-edge
    runtime: python
    plan: free
    region: frankfurt
    buildCommand: pip install -r requirements.txt
    startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'
    healthCheckPath: /veseliba
    envVars:
      - key: PYTHON_VERSION
        value: 3.13.5
      - key: DATABASE_URL
        fromDatabase:
          name: red-deer-edge-db
          property: connectionString
databases:
  - name: red-deer-edge-db
    plan: free
    region: frankfurt
    ipAllowList: []
```

## 6. Order of work and output

Make one commit when each step works, never one large commit at the end, and push after each. Do not rewrite or backdate history.

**Stage 1, the pass route**

1. `Projekta sākums: struktūra, README un .gitignore`
2. `Datubāzes shēma, migrācijas un savienojums`
3. `Izdomāti sākumdati: kameras, brieži un apmeklējumi`
4. `Apmeklējumu saraksts ar meklēšanu un filtriem`
5. `Apmeklējuma skats, brieža kartīte un kameru lapa`
6. `Forma apmeklējuma pievienošanai un labošanai ar datu pārbaudi`
7. `MCP serveris ar četriem lasīšanas rīkiem`
8. `Izvietošana Render vidē`
9. `Tehniskais apraksts, lietotāja pamācība un uzvedņu žurnāls`
10. `Prezentācija un aizstāvēšanas piezīmes`

After step 8, stop and tell me exactly what to press in Render. Carry on when I send you the address. Then check the live page and the live MCP server yourself with the questions below before you write the documents.

**Stage 2, only after Stage 1 is live and checked**

11. `Testi un GitHub Actions pārbaude`: validation, filters, each MCP tool with and without a result, and a test that an MCP tool cannot write
12. `Pieteikšanās datu maiņai`: one account from environment variables. I send its password to the lecturer personally; it never goes into the repository, the documents or the ZIP

**MCP check (table T2).** The expected answers follow from the first-run data:

| No. | Question to Claude | Expected answer | Tool |
| --- | --- | --- | --- |
| 1 | Kad un kur pēdējoreiz redzēts bullis Nr. 12? | Ozolu barotava, at the time shown on the page; 2 visits in total | `brieza_kartite` |
| 2 | Kurai kamerai jāmaina baterija? | RDE-03 Meža pļava, 12 % | `kameru_stavoklis` |
| 3 | Cik reizes pie Ozolu barotavas bijušas mežacūkas, un cik dzīvnieku kopā? | 2 visits, 9 animals | `atrast_apmeklejumus` |
| 4 | Question 1 again, after I add a visit of stag 12 at Purva stiga on the page | Purva stiga, the new time; 3 visits in total | `brieza_kartite` |
| 5 | Vai kāda kamera ir redzējusi lāci? | Claude says that no such visit is in the data | `atrast_apmeklejumus` |

**Documents** (all in Latvian, short, for a reader who has not seen the code)

- `README.md`: what it is, page and MCP addresses, how to run it on my own computer, links to the documents.
- `docs/TEHNISKAIS_APRAKSTS.md`: architecture diagram (`arhitektura.svg`), tables, MCP tools, running, deployment, security, limits. State that Render's free page sleeps after 15 minutes and that the free database expires 30 days after it is created.
- `docs/LIETOTAJA_PAMACIBA.md`: every action step by step, adding the MCP server to Claude, what to do when something fails.
- `uzvednes.md`: the real prompts by stage, this one included, and at least 3 real AI mistakes with what was wrong, how it was noticed and how it was fixed. Log them as they happen. Never invent one. Where only I can say how I noticed something, leave `[JURIS: …]`.
- `docs/prezentacija.html`: 8 slides in one self-contained file: problem, solution, architecture, data, MCP tools, security, what AI got wrong, conclusions.
- `docs/AIZSTAVESANA.md`: for me to learn from. Answer these for this app, pointing to files and lines: what happens from Claude receiving a question to its answer; how Claude picks a tool; why the tools only read and what would change if they could write; why the MCP server is public without sign-in, although the course slides advise against it; how the tables are related and what happens when a referenced record is deleted; where secrets live and why not in the code; where AI went wrong. Then give a short recipe, with files to touch, for each change the lecturer may draw: a new field in a table and on the page, a different sort order, a new validation rule, an extra field in an MCP tool's answer.

Keep those four changes easy: each should touch at most three files.

**Finish** with a short report: the addresses, what you tested and the results, what is not done, and the steps only I can do (Render, adding the connector at claude.ai/customize/connectors, the five screenshots `docs/ekranuznemumi/1.png` to `5.png`, tables T1–T3 with my signature, and the ZIP made with `git archive --format=zip -o Vitols_Juris_noslegums.zip HEAD` after the last commit).

## 7. Before you start

Read this prompt to the end and give me your plan in at most ten lines. Ask me at most three questions, and only if an answer would change the database or the address. Otherwise start with step 1.
