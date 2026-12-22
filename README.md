# Red Deer Edge

Meža kameru novērojumu žurnāls: tīmekļa lietotne ar datubāzi un MCP serveri, no kura Claude lasa tos pašus datus, ko redzi lapā.

- **Lapa:** <https://red-deer-edge.onrender.com> (pēc dīkstāves pirmā atvēršana ilgst apmēram minūti)
- **MCP serveris:** `https://red-deer-edge.onrender.com/mcp` (tikai lasa, bez pieteikšanās)

Kursa „Mākslīgā intelekta pamati (MI programmatūras izstrādē)” noslēguma darbs. Kameras, brieži un apmeklējumi ir izdomāti, attēli ir ilustrācijas.

## Ko var darīt

- Apskatīt, kādi dzīvnieki, kad un pie kuras kameras ir bijuši; meklēt un filtrēt.
- Pārbaudīt rezultātus, par kuriem kameras MI nav drošs: apstiprināt vai labot.
- Pievienot savu novērojumu.
- Apskatīt buļļu kartītes ar orientējošu CIC diapazonu un kameru stāvokli.
- Pajautāt Claude, piemēram: „Kad un kur pēdējoreiz redzēts bullis Nr. 12?”

## Dokumenti

- [Tehniskais apraksts](docs/TEHNISKAIS_APRAKSTS.md)
- [Lietotāja pamācība](docs/LIETOTAJA_PAMACIBA.md)
- [Prezentācija PDF formātā](docs/prezentacija.pdf); tas pats HTML formātā ir failā `docs/prezentacija.html`
- [Uzvedņu žurnāls](uzvednes.md)

## Palaišana savā datorā

Vajag Python 3.13 un tukšu PostgreSQL datubāzi.

```bash
python -m venv .venv
.venv\Scripts\activate             # macOS un Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env             # macOS un Linux: cp .env.example .env
```

Izveido tukšu datubāzi, piemēram, ar komandu `createdb red_deer_edge`, un failā `.env` ieraksti tās adresi:

```
DATABASE_URL=postgresql://LIETOTAJS:PAROLE@localhost:5432/red_deer_edge
```

Tad palaid:

```bash
uvicorn app.main:app --reload      # http://127.0.0.1:8000
```

Tabulas un sākumdatus lietotne pirmajā reizē izveido pati.

## Testi

Testiem vajag atsevišķu, tukšu datubāzi. Failu `.env` tie nelasa, tāpēc adresi norāda komandrindā:

```bash
pip install -r requirements-dev.txt
# Windows PowerShell:
$env:DATABASE_URL = "postgresql://LIETOTAJS:PAROLE@localhost:5432/rde_testi"; python -m pytest
# macOS un Linux:
DATABASE_URL=postgresql://LIETOTAJS:PAROLE@localhost:5432/rde_testi python -m pytest
```

GitHub Actions tos pašus testus palaiž pēc katra `git push`.

## Mapes

| Kur | Kas tur ir |
|---|---|
| `app/` | Lapas, datu pārbaude, MCP rīki un SQL vaicājumi |
| `migracijas/` | Datubāzes tabulas |
| `templates/`, `static/` | Lapu veidnes, stili, fonti un ilustrācijas |
| `tests/` | Automātiskie testi |
| `docs/` | Dokumenti, diagramma un prezentācija |
| `render.yaml` | Izvietošana Render vidē |

## Kā tas tapa

Kodu uzrakstīja MI aģents (Claude Code) pēc manām uzvednēm. Uzvednes un MI kļūdas ir pierakstītas failā [uzvednes.md](uzvednes.md).
