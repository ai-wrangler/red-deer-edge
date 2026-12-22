# Tehniskais apraksts

Red Deer Edge ir meža kameru novērojumu žurnāls. Cilvēks to lieto tīmekļa lapā, bet Claude tos pašus datus lasa caur MCP serveri. Lapai un Claude ir viena datubāze un vieni un tie paši vaicājumi, tāpēc atbildes sakrīt ar to, ko redzi lapā.

- Lapa: <https://red-deer-edge.onrender.com>
- MCP serveris: `https://red-deer-edge.onrender.com/mcp`

Visi dati ir izdomāti. Īstu kameru, vietu un cilvēku šeit nav.

## Uzbūve

![Red Deer Edge uzbūve: pārlūks un Claude pa HTTPS lieto vienu Python servisu, kas lasa Postgres datubāzi](arhitektura.svg)

| Daļa | Kur tā ir | Ko dara |
|---|---|---|
| Lapas, forma un JSON | `app/main.py` | Saņem pieprasījumu, paņem datus un aizpilda lapas veidni |
| Datu pārbaude | `app/noteikumi.py` | Pārbauda formas laukus un pasaka, kas jāizlabo |
| MCP serveris | `app/mcp_serveris.py` | Dod Claude četrus rīkus, kas datus tikai lasa |
| Kopīgie vaicājumi | `app/vaicajumi.py` | Visi SQL vaicājumi vienuviet; tos lieto gan lapas, gan rīki |
| Savienojums ar datubāzi | `app/db.py` | Savienojumu krājums, migrācijas un sākumdatu ielikšana |
| Sākumdati | `app/sakumdati.py` | 3 izdomātas kameras, 6 brieži un 18 apmeklējumi |
| Teksta formāts | `app/formati.py` | Laiks, nosaukumi latviski, MI drošības vārds, attēla izvēle |
| Datubāzes shēma | `migracijas/001_sakums.sql` | Izveido trīs tabulas |
| Izskats | `templates/`, `static/` | Lapu veidnes, stili, fonti un ilustrācijas |
| Neliels JavaScript | `static/lietotne.js` | Filtrē uzreiz pēc izvēles, paslēpj nevajadzīgos formas laukus, kopē adresi. Lapas strādā arī bez tā |
| Testi | `tests/`, `.github/workflows/testi.yml` | Pārbauda lapas, noteikumus un MCP rīkus |
| Datubāze | Render Postgres | Glabā datus arī tad, kad serveri pārstartē |

**Kāpēc viss ir vienā servisā.** Lapas un MCP serveris ir viena Python programma. Jāizvieto un jāuzrauga tikai viena lieta, un SQL nav jāraksta divreiz.

## Datubāze

Trīs tabulas: `kameras`, `briezi` un `apmeklejumi`. Viens apmeklējums ir viena reize, kad kamera pamanīja dzīvnieku vai grupu.

```
kameras 1 ───── daudzi apmeklejumi daudzi ───── 0 vai 1 briezi
```

**kameras**: viena rinda katrai kamerai.

| Lauks | Tips | Nozīme |
|---|---|---|
| `id` | skaitlis | Primārā atslēga; datubāze to piešķir pati |
| `kods` | teksts | Unikāls kods, piemēram, `RDE-01` |
| `nosaukums` | teksts | Vietas nosaukums, piemēram, „Ozolu barotava” |
| `baterija` | skaitlis | Baterijas līmenis procentos, 0–100 |
| `signals` | teksts | `labs`, `vājš` vai `nav` |
| `pedeja_saite` | datums un laiks | Kad kamera pēdējo reizi sazinājās |

**briezi**: viena rinda katram bullim ar numuru.

| Lauks | Tips | Nozīme |
|---|---|---|
| `id` | skaitlis | Primārā atslēga |
| `numurs` | skaitlis | Unikāls buļļa numurs, lielāks par 0 |
| `klase` | teksts | `jauns bullis` vai `pieaudzis bullis` |
| `cic_no`, `cic_lidz` | skaitļi | Orientējoša trofejas diapazona sākums un beigas CIC punktos |
| `pirmoreiz` | datums | Kad bullis redzēts pirmoreiz |
| `seko` | jā/nē | Vai šim bullim seko |

**apmeklejumi**: viena rinda katram apmeklējumam.

| Lauks | Tips | Nozīme |
|---|---|---|
| `id` | skaitlis | Primārā atslēga |
| `kamera_id` | skaitlis | Kura kamera; norāda uz `kameras.id`, obligāts |
| `briedis_id` | skaitlis | Kurš bullis; norāda uz `briezi.id`, drīkst būt tukšs |
| `laiks` | datums un laiks | Kad dzīvnieks redzēts |
| `suga` | teksts | `staltbriedis`, `stirna`, `alnis`, `mežacūka`, `lapsa`, `jenotsuns` vai `cits` |
| `klase` | teksts | Tikai staltbriedim: `pieaudzis bullis`, `jauns bullis`, `govs` vai `teļš` |
| `skaits` | skaitlis | Cik dzīvnieku, 1–50 |
| `drosiba` | skaitlis | Cik procentu droša ir kameras MI, 0–100; cilvēka ierakstam tukšs |
| `statuss` | teksts | Vai rezultāts ir pārbaudīts; skati nākamo nodaļu |
| `temperatura` | skaitlis | Gaisa temperatūra °C, no −45 līdz 45, drīkst būt tukša |
| `piezime` | teksts | Brīvs teksts līdz 300 rakstzīmēm |
| `izveidots` | datums un laiks | Kad rinda ierakstīta datubāzē |

Vienai kamerai vienā laikā nevar būt divi ieraksti par vienu sugu: to aizliedz `UNIQUE (kamera_id, laiks, suga)`. Laika lauki ir `timestamptz`: datubāze glabā precīzu brīdi UTC laikā, bet lapa to rāda pēc Rīgas laika.

### Kas notiek, ja kaut ko izdzēš

- **Kameru** ar apmeklējumiem datubāze izdzēst neļauj (`ON DELETE RESTRICT`), jo apmeklējums bez vietas neko nenozīmē.
- **Briedi** izdzēst var, un tā apmeklējumi paliek. Tikai lauks `briedis_id` kļūst tukšs (`ON DELETE SET NULL`).
- **Lapā dzēšanas nav**, jo pagaidām nav arī pieteikšanās.

### Migrācijas un restarts

Katru reizi, kad serveris startē, `app/db.py` izdara divas lietas:

1. `migret()` izpilda SQL failus no mapes `migracijas/`, katru tikai vienu reizi. Izpildīto failu nosaukumi glabājas tabulā `migracijas`.
2. `sakumdati()` ieliek izdomātos datus, bet tikai tad, ja tabula `kameras` ir tukša.

Tāpēc restarts datus nepievieno, nemaina un nedzēš. Ja startē divi serveri reizē, otrs pagaida pirmo (`pg_advisory_xact_lock`). Lai mainītu tabulas, pievieno jaunu failu, piemēram, `002_jauns_lauks.sql`; veco failu vairs nelabo, jo tas jau ir izpildīts.

### Kas Postgres ir citādi nekā MySQL

| Postgres | Ko tas dara | MySQL līdzīgais |
|---|---|---|
| `GENERATED ALWAYS AS IDENTITY` | Pati piešķir nākamo `id` | `AUTO_INCREMENT` |
| `timestamptz` | Precīzs brīdis; datubāze to glabā UTC laikā | `TIMESTAMP` |
| `ILIKE` | Meklē, neskatoties uz lielajiem un mazajiem burtiem | `LIKE` |
| `count(*) FILTER (WHERE …)` | Saskaita tikai rindas, kas atbilst nosacījumam | `SUM(nosacījums)` |
| `RETURNING id` | `INSERT` uzreiz atgriež jaunās rindas `id` | `LAST_INSERT_ID()` |

## MI drošība un statuss

Kameras mākslīgais intelekts (MI) katram rezultātam dod drošību procentos: no 90 tā ir augsta, 80–89 vidēja, zem 80 zema.

| Statuss | Lapā | Kad tas ir |
|---|---|---|
| `automātiski` | Noteica MI | Drošība ir 80 % vai vairāk |
| `jāpārbauda` | Jāpārbauda | Drošība ir zem 80 %. Lapa to rāda kā jautājumu, nevis kā faktu |
| `apstiprināts` | Apstiprināts | Cilvēks nospieda „Apstiprināt” vai pats pievienoja ierakstu |
| `labots` | Labots | Cilvēks mainīja sugu, klasi vai bulli. Ja maina tikai citus laukus, statuss paliek |

Kamera nav īsta, tāpēc sākumdatos statuss jau ir ierakstīts pēc šī noteikuma. Ja lietotnei pieslēgtu īstu kameru, statusu noteiktu, saņemot rezultātu.

## Datu pārbaude

Visus laukus pārbauda serveris (`app/noteikumi.py`), nevis pārlūks. Ja kaut kas nav pareizi, serveris atbild ar kodu 422, neko nesaglabā un parāda formu vēlreiz: ievadītās vērtības paliek, augšā ir kopsavilkums, bet zem lauka ir ziņojums.

| Noteikums | Ziņojums |
|---|---|
| Kamerai jābūt sarakstā | Izvēlies kameru no saraksta. |
| Sugai jābūt sarakstā | Izvēlies sugu no saraksta. |
| Datums un laiks ir obligāti | Ievadi datumu un laiku. |
| Laiks nav nākotnē (pēc Rīgas laika) | Laiks nevar būt nākotnē. |
| Skaits ir vesels skaitlis no 1 līdz 50 | Skaitam jābūt veselam skaitlim no 1 līdz 50. |
| Temperatūra ir tukša vai no −45 līdz 45 | Temperatūrai jābūt no −45 līdz 45 °C. |
| Klasei jābūt sarakstā | Izvēlies klasi no saraksta. |
| Klase ir tikai staltbriedim | Klasi var norādīt tikai staltbriedim. |
| Numurs ir tikai bullim | Bulli ar numuru var norādīt tikai tad, ja klase ir „jauns bullis” vai „pieaudzis bullis”. |
| Bulli jāizvēlas no zināmajiem numuriem | Izvēlies bulli no saraksta. |
| Piezīmē ir līdz 300 rakstzīmēm | Piezīme ir par garu: atļautas 300 rakstzīmes. |
| Tāda ieraksta vēl nav (kamera, laiks, suga) | Šāds apmeklējums jau ir reģistrēts. |

Datubāzei ir arī savi ierobežojumi (`CHECK` un `UNIQUE`), piemēram, skaitam, temperatūrai un piezīmes garumam. Tie ir otrais slānis, ja kodā būtu kļūda. Dublikātu pamana tieši datubāze: tā atsaka ierakstu, un serveris parāda ziņojumu.

## Lapas un adreses

| Adrese | Kas tur ir |
|---|---|
| `/` | Apmeklējumu saraksts, 100 jaunākie; meklēšana un filtri |
| `/apmeklejums/{id}` | Viens apmeklējums, pogas „Apstiprināt” un „Labot” |
| `/apmeklejums/jauns` | Forma jaunam apmeklējumam |
| `/apmeklejums/{id}/labot` | Tā pati forma ar esošajām vērtībām |
| `/apmeklejums/{id}/apstiprinat` | Adrese, uz kuru sūta poga „Apstiprināt” (tikai POST) |
| `/briezi` | Buļļi ar numuriem |
| `/briedis/{numurs}` | Viena buļļa kartīte: CIC diapazons un 50 jaunākie apmeklējumi |
| `/kameras` | Kameru baterija, signāls un pēdējā saite |
| `/jautat-claude` | MCP adrese, rīku saraksts un pievienošanas soļi |
| `/api/apmeklejumi` | Apmeklējumi JSON formātā; filtri `teksts`, `kamera`, `suga`, `statuss`, `dienas` |
| `/api/briezi/{numurs}` | Viens bullis un tā apmeklējumi JSON formātā |
| `/api/kameras` | Kameras JSON formātā |
| `/veseliba` | Render ar šo adresi pārbauda, vai lietotne strādā |
| `/mcp` | MCP serveris; to lieto Claude, nevis pārlūks |

Filtri ir adreses daļa, un tiem ir vienādi nosaukumi lapā un JSON. Piemēram, `/?kamera=RDE-02&suga=stirna&dienas=7` rāda stirnas, ko kamera RDE-02 redzējusi pēdējās 7 dienās, bet `/api/apmeklejumi?kamera=RDE-02&suga=stirna&dienas=7` atgriež to pašu kā JSON. Filtram `dienas` der vērtības 1, 7 un 30. Nezināmu filtra vērtību serveris neņem vērā. JSON adreses datus tikai lasa.

Meklēšana skatās sugu, klasi, kameras nosaukumu un kodu, buļļa numuru un piezīmi. No katra vārda tā ņem sākumu, 3 līdz 5 burtus bez garumzīmēm, jo latviešu vārdiem mainās galotnes. Kodus un numurus, piemēram, RDE-02, tā meklē pilnus. Tāpēc „mezacuka” atrod mežacūkas, un „barotavas” atrod „Ozolu barotava”.

Ja kaut kas neizdodas, lapa parāda saprotamu tekstu, bet JSON adreses atbild ar laukiem `kods` un `kluda`:

| Kods | Kad | Teksts |
|---|---|---|
| 404 | Tādas adreses vai ieraksta nav | Šādas lapas vai ieraksta nav. Pārbaudi adresi. |
| 405 | Adresei nosūtīta nepareiza darbība | Šajā adresē tādu darbību veikt nevar. |
| 422 | Formā ir nederīgi dati | Forma ar ziņojumiem no iepriekšējās nodaļas |
| 500 | Negaidīta kļūda; sīkāk tā ir tikai servera žurnālā | Kļūda ir serverī, nevis pie tevis. Pamēģini vēlreiz. |
| 503 | Datubāze neatbild | Datubāze šobrīd neatbild. Pamēģini pēc minūtes. |

## MCP serveris

MCP ir protokols, pa kuru Claude izsauc ārējus rīkus. Serveris ir uzrakstīts ar oficiālo MCP Python bibliotēku un strādā tajā pašā programmā, kur lapas.

| Rīks | Kad Claude to lieto | Ievade | Ko atgriež |
|---|---|---|---|
| `atrast_apmeklejumus` | Jautā, kādi dzīvnieki, kad, cik reizes vai pie kuras kameras ir bijuši | `kamera`, `suga`, `dienas` (1–365); visi neobligāti | Apmeklējumu skaitu, dzīvnieku skaitu un 50 jaunākos apmeklējumus |
| `brieza_kartite` | Jautā par konkrētu bulli pēc numura | `numurs` | Klasi, CIC diapazonu, apmeklējumu skaitu, pēdējo reizi un 10 jaunākos apmeklējumus |
| `kameru_stavoklis` | Jautā par pašām kamerām: baterija, signāls, pēdējā saite | nav | Visas kameras; „jāmaina baterija”, ja tajā ir mazāk par 20 % |
| `noverojumu_kopsavilkums` | Jautā kopumā par periodu | `dienas` (1–365), bez ievades 30 | Skaitu pa sugām, trīs aktīvākās stundas un cik rezultātu gaida pārbaudi |

Ja nekas nav atrasts, rīks to pasaka teikumā un piebilst, kas datos ir:

| Situācija | Rīka atbilde |
|---|---|
| Nezināms dzīvnieks | Dzīvnieks „lācis” datos nav atrasts. Datos ir šīs sugas: … Kameras: … |
| Nezināma kamera | Kamera „…” nav atrasta. Datos ir šīs sugas: … Kameras: … |
| Suga un kamera ir, bet apmeklējumu nav | Šādu apmeklējumu nav. Datos ir šīs sugas: … Kameras: … |
| Nezināms buļļa numurs | Bullis Nr. 99 nav atrasts. Zināmie numuri: 3, 4, 7, 9, 12, 15. |
| Bullis ir, bet nav redzēts | Bullis Nr. 4 ir sarakstā, bet neviena apmeklējuma datos nav. |
| Visām kamerām baterija ir laba | Nevienai kamerai baterija nav jāmaina. |
| Periodā nekā nav | Šajā periodā apmeklējumu nav. Datos ir šīs sugas: … Kameras: … |

Kā rīki strādā:

- **Tikai lasa.** Katrs rīks datus ņem caur `lasit()` failā `app/vaicajumi.py`. Tas transakciju sāk ar `SET TRANSACTION READ ONLY`, tāpēc rakstīt neļauj pati datubāze, pat ja kodā būtu kļūda.
- **Saprot sugu dažādās formās.** Rīks salīdzina tikai vārda sākumu bez garumzīmēm, jo galotnes mainās. „Briedis”, „brieži”, „bullis” un „govs” nozīmē staltbriedi, „cūkas” nozīmē mežacūku. Tāpat tas atpazīst kameru: „RDE-01” un „pie Ozolu barotavas” ir viena un tā pati.
- **Neizdod minējumu par faktu.** Rezultātam, kas gaida pārbaudi, klāt ir vārdi „vēl nav pārbaudīts”.
- **Norāda avotu.** Laiks ir tajā pašā formātā kā lapā, piemēram, `22.12.2026. 05:42`, un klāt ir lapas adrese.

### Kā jautājums nonāk līdz atbildei

Piemērs: „Kad un kur pēdējoreiz redzēts bullis Nr. 12?”

1. Kad savienotāju pievieno, Claude no servera saņem rīku sarakstu: nosaukumus, aprakstus un ievades laukus.
2. Claude salīdzina jautājumu ar aprakstiem un izvēlas `brieza_kartite`, jo tā aprakstā ir teikts „konkrētu bulli pēc numura”.
3. Claude pa HTTPS aizsūta uz `/mcp` rīka nosaukumu un ievadi `numurs = 12`.
4. Serveris pārbauda, vai pieprasījums drīkst nākt uz šo adresi un vai ievade ir skaitlis.
5. Rīks izsauc `vaicajumi.briedis(12)`. Numurs SQL vaicājumā nonāk kā parametrs, un transakcija ir tikai lasīšanai.
6. Datubāze atgriež rindas. Rīks tās pārvērš saprotamā atbildē, ieraksta vienu rindu servera žurnālā un nosūta atbildi Claude.
7. Claude no šiem datiem uzraksta teikumu latviski.

Tieši datubāzei Claude klāt netiek un redz tikai to, ko atgriež rīks.

## Palaišana savā datorā

Vajag Python 3.13 un PostgreSQL datubāzi (shēma ir pārbaudīta ar PostgreSQL 16).

1. Izveido tukšu datubāzi, piemēram, `createdb red_deer_edge`.
2. Nokopē `.env.example` ar nosaukumu `.env` un ieraksti savas datubāzes adresi. Lielo burtu vietā raksti savu lietotāju un paroli:

   ```
   DATABASE_URL=postgresql://LIETOTAJS:PAROLE@localhost:5432/red_deer_edge
   ```

3. Uzstādi bibliotēkas un palaid lietotni:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # macOS un Linux: source .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

4. Atver <http://127.0.0.1:8000>. Tabulas un sākumdati pirmajā reizē rodas paši.

MCP serveris savā datorā ir `http://127.0.0.1:8000/mcp`. Claude tīmekļa lapa to nesasniedz, jo tai vajag publisku adresi.

## Testi

Testi pārbauda datu noteikumus, lapas, filtrus un katru MCP rīku ar rezultātu un bez tā. Viens tests mēģina rakstīt caur lasīšanas savienojumu un pārliecinās, ka datubāze to neļauj.

Testiem vajag atsevišķu datubāzi ar nemainītiem sākumdatiem, tāpēc adresi norāda pašā komandrindā. Failu `.env` tie nelasa, un Render datubāzei testus palaist nevar.

```bash
pip install -r requirements-dev.txt
createdb rde_testi
# Windows PowerShell:
$env:DATABASE_URL = "postgresql://LIETOTAJS:PAROLE@localhost:5432/rde_testi"; python -m pytest
# macOS un Linux:
DATABASE_URL=postgresql://LIETOTAJS:PAROLE@localhost:5432/rde_testi python -m pytest
```

Tos pašus testus GitHub Actions palaiž pēc katra `git push`, katru reizi ar jaunu, tukšu datubāzi.

## Izvietošana Render vidē

Failā `render.yaml` ir aprakstīts viens bezmaksas serviss un viena bezmaksas Postgres datubāze, abi Frankfurtē.

1. Ievieto projektu GitHub repozitorijā.
2. Render panelī izvēlies **New → Blueprint** un norādi repozitoriju. Render nolasa failu `render.yaml`.
3. Apstiprini. Nekādas paroles nav jāievada: `DATABASE_URL` Render paņem no jaunās datubāzes.
4. Pagaidi, līdz serviss `red-deer-edge` ir **Live**. Pirmajā startā lietotne izveido tabulas un ieliek sākumdatus.
5. Pārbaudi trīs adreses: `/veseliba` atbild `{"ok":true}`, `/` rāda sarakstu, un `/mcp` var pievienot Claude.

Ja Render kontam ir pieslēgts GitHub, pēc katra jauna commit zarā `main` Render lietotni izvieto no jauna. Datus tas nemaina.

Ja nosaukums `red-deer-edge` ir aizņemts, Render iedod mazliet citu adresi. Kods nav jāmaina: savu adresi lietotne uzzina no mainīgā `RENDER_EXTERNAL_HOSTNAME`, ko Render iestata pats.

## Drošība

- **Noslēpumi ir tikai vidē.** Datubāzes adrese ar paroli ir mainīgajā `DATABASE_URL`. Kodā un Git vēsturē tās nav, `.env` ir failā `.gitignore`, bet `.env.example` ir tikai mainīgā nosaukums.
- **Datubāze nav pieejama no interneta** (`ipAllowList: []`). Tai piekļūst tikai šis serviss.
- **SQL parametri.** Lietotāja teksts vaicājumā nonāk kā parametrs, nevis kā daļa no SQL, tāpēc ar to nevar izpildīt svešu komandu.
- **Droša attēlošana.** Jinja2 ievadīto tekstu parāda kā tekstu, nevis kā HTML.
- **Galvenes.** `Content-Security-Policy` ļauj ielādēt failus un sūtīt formas tikai šīs pašas lietotnes robežās un neļauj lapu ievietot citā lapā. `X-Content-Type-Options` neļauj pārlūkam minēt faila tipu. `Referrer-Policy` citām vietnēm nepasaka, no kuras adreses tu nāc.
- **MCP rīki neraksta.** To nodrošina transakcija tikai lasīšanai.
- **Host un Origin pārbaude.** MCP serveris pieņem pieprasījumus tikai uz savu adresi; citādi tas atbild ar kodu 421. No pārlūka tos drīkst sūtīt tikai šī lapa un `claude.ai`; citām vietnēm atbilde ir 403.
- **Žurnāls.** Par katru rīka izsaukumu servera žurnālā ir viena rinda ar rīku, ievadi un atrasto ierakstu skaitu, piemēram, `MCP rīks brieza_kartite, argumenti {'numurs': 12}, atrasti ieraksti: 2`. Datubāzes adreses tur nav.

### Kāpēc MCP serverim nav pieteikšanās

Kursa slaidos ir teikts, ka publisks serveris bez pieteikšanās nav pieļaujams. Šeit tas ir apzināts izņēmums trīs iemeslu dēļ: dati ir izdomāti, rīki tos tikai lasa, un pasniedzēja paraugprojekts strādā tāpat. Ja dati būtu īsti, vajadzētu OAuth 2.1 pieteikšanos, ko claude.ai atbalsta. Īstu dzīvnieku atrašanās vietas ir jutīga informācija, jo tās varētu izmantot malumednieki.

## Ierobežojumi

- **Lapa aizmieg.** Render bezmaksas serviss aizmieg pēc 15 minūtēm bez apmeklējumiem. Nākamā atvēršana ilgst apmēram minūti.
- **Datubāzei ir termiņš.** Render bezmaksas datubāze beidzas 30 dienas pēc izveides. Ja tā izveidota 2026. gada 22. decembrī, tā strādā līdz 2027. gada 21. janvārim.
- **Nav pieteikšanās.** Katrs, kurš zina adresi, var pievienot un labot apmeklējumus. Tāpēc piezīmēs nedrīkst rakstīt personas datus.
- **Attēli ir ilustrācijas**, nevis kameras uzņēmumi.
- **Dati ir izdomāti.** Lietotne nav savienota ar īstu kameru, un MI drošības procenti arī ir izdomāti.

## Kas varētu būt tālāk

- Pieteikšanās datu maiņai un OAuth 2.1 MCP serverim.
- Rezultāti no īstas kameras: kamera tos sūtītu lietotnei, un statusu aprēķinātu pēc drošības.
- Īsti kameras attēli ilustrāciju vietā.
- Izmaiņu vēsture: kas un kad laboja ierakstu.
- Maksas datubāze ar rezerves kopijām, lai datiem nebūtu termiņa.
