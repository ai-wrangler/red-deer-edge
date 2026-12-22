# Shared contract: Red Deer Edge build (read all of it first)

- Repository: `/home/claude/red-deer-edge`. Full specification: `/home/claude/proto/Red_Deer_Edge_build_prompt.md` (its rules apply; where it and this file differ, this file wins).
- Drawn screens to follow: `/home/claude/work/Red_Deer_Edge_screens_phone.jpg`, `/home/claude/work/Red_Deer_Edge_screen_computer.jpg`; their HTML source with exact sizes and colours: `/home/claude/design/project/*.dc.html`.
- Python: `/home/claude/proto/.venv/bin/python` (3.13, every package already installed, pytest and httpx too). Do not install anything.
- Postgres is running: `postgresql://rde@127.0.0.1:5433/<database>`. Use only the database named in your task. First-run data appears by itself at start-up.
- Run the app: `cd /home/claude/red-deer-edge && DATABASE_URL=postgresql://rde@127.0.0.1:5433/<database> /home/claude/proto/.venv/bin/python -m uvicorn app.main:app --port <your port>`. Stop only the processes that you started, by their process id.

## Working together
- Several agents work in the same folder at the same time. Write ONLY the files that your task lists. If you need a change in someone else's file, say so in your report.
- Never run a git command that changes anything (no add, commit, push, checkout, stash, reset). The lead commits.
- Do not start other agents. Do not use the web.
- All interface text, comments, documents: Latvian with correct diacritics. Simple, readable code: a student must explain every line aloud.
- Speed matters. Have a complete working version within 5 minutes, then test and polish until your time limit. Do not write long explanations.
- Report at the end, at most 12 lines: files, what you tested and the result, what is not done, and every real mistake that you made or found and how it was noticed (these go into the student's prompt log, so only real ones).

## Finished shared code (read it, do not change it)
- `app/db.py`: `pool`, `migret()`, `sakumdati()`.
- `app/vaicajumi.py`: every SQL query. Reads: `apmeklejumu_saraksts(teksts, kamera, suga, statuss, dienas, limits)`, `apmeklejums(id)`, `skaitli()`, `kameras()`, `briezi()`, `briedis(numurs, limits)`, `kopsavilkums(dienas)`; they run in a read-only transaction. Writes, for the pages only: `pievienot(dati)`, `labot(id, dati)`, `apstiprinat(id)`; `dati` has kamera (code), bullis (number or None), laiks (datetime with time zone), suga, klase (or None), skaits (int), temperatura (int or None), piezime (str).
- A visit row (dict): `id, laiks, suga, klase, skaits, drosiba, statuss, temperatura, piezime, kamera (code), vieta (camera name), bullis (number or None)`.
- `app/formati.py`: `laiks, laiks_iss, datums, drosibas_vards, lielais, nosaukums(a), jautajums(a), attels(a)`, lists `SUGAS, KLASES, STATUSI`, dict `STATUSU_NOSAUKUMI`, `RIGA`.
- `static/ilustracijas/*.jpg` (800×600), `static/fonti/*.woff2` (Barlow Semi Condensed 600, IBM Plex Sans 400/500/600, IBM Plex Mono 400/500; each as `-latin-` and `-latin-ext-`; Latvian letters need latin-ext).

## Who owns what
| Agent | Files |
| --- | --- |
| Skats | `templates/*.html`, `static/stils.css`, `static/lietotne.js` |
| Serveris | `app/main.py`, `app/noteikumi.py` |
| MCP | `app/mcp_serveris.py`, `tests/*`, `.github/workflows/testi.yml` |
| Dokumenti | `README.md`, `docs/TEHNISKAIS_APRAKSTS.md`, `docs/LIETOTAJA_PAMACIBA.md`, `docs/arhitektura.svg` |
| Prezentacija | `docs/prezentacija.html`, `docs/AIZSTAVESANA.md` |
| Lead | everything else |

## Interface between the server and the templates
Every template extends `pamats.html` and receives `lapa`, one of `apmeklejumi`, `briezi`, `kameras`, `claude` (the active tab). Jinja filters: `laiks, laiks_iss, datums, drosibas_vards, lielais, nosaukums, jautajums, attels`. Global: `STATUSU_NOSAUKUMI`.

| Address | Template | Context |
| --- | --- | --- |
| GET `/` | `saraksts.html` | `apmeklejumi` (rows), `skaitli` {diena, japarbauda, kameras}, `filtri` {teksts, kamera, suga, statuss, dienas} (strings, "" when empty), `filtrets` (bool), `izveles` {kameras (rows), sugas, statusi, periodi [(“1”, “24 stundas”), (“7”, “7 dienas”), (“30”, “30 dienas”)]}. The query parameters have the same names as the keys of `filtri`; `kamera` holds the code |
| GET `/apmeklejums/{id}` | `apmeklejums.html` | `a` (row), `zinojums` (text or None, shown after `?saglabats=1` or `?apstiprinats=1`) |
| POST `/apmeklejums/{id}/apstiprinat` | none | 303 to `/apmeklejums/{id}?apstiprinats=1` |
| GET, POST `/apmeklejums/jauns` and `/apmeklejums/{id}/labot` | `forma.html` | `virsraksts`, `darbiba` (POST address), `atcelt` (address), `vertibas` (strings: kamera, datums `YYYY-MM-DD`, laiks `HH:MM`, suga, klase, skaits, bullis, temperatura, piezime), `kludas` (dict: field name → message; the key `laiks` covers date and time; `visparigi` for the duplicate message), `izveles` {kameras (rows), sugas, klases, bulli (numbers)}. Form field names = the keys of `vertibas`. Success: 303 to `/apmeklejums/{id}?saglabats=1`. Errors: status 422 |
| GET `/briezi` | `briezi.html` | `briezi` (rows: numurs, klase, cic_no, cic_lidz, pirmoreiz, seko, skaits, pedejais) |
| GET `/briedis/{numurs}` | `briedis.html` | `b` (as above, plus `apmeklejumi` rows) |
| GET `/kameras` | `kameras.html` | `kameras` (rows: kods, nosaukums, baterija, signals, pedeja_saite, maina_bateriju, skaits, pedejais) |
| GET `/jautat-claude` | `jautat.html` | `mcp_adrese`, `riki` [{nosaukums, apraksts}], `jautajumi` [text] |
| errors | `kluda.html` | `kods`, `virsraksts`, `teksts` |

Security header sent with every page: `Content-Security-Policy: default-src 'self'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'; base-uri 'none'`. So templates must not contain inline scripts, `style=` attributes, `<style>` blocks or addresses of other sites (links to other sites are fine). For positions that depend on data (the CIC scale, battery bars) use inline SVG with computed `x` and `width` attributes, or `<meter>`.
`app/mcp_serveris.py` exports `mcp`, `mcp_lietotne` and `RIKI` ([{nosaukums, apraksts}]). A first version is already there, so `main.py` can import it now.
Public address for documents until the real one is known: `https://red-deer-edge.onrender.com`. The lead replaces it later, so always write it exactly like this.
