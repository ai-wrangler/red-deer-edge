# Aizstāvēšanas piezīmes

Šīs piezīmes ir man pašam. Pie katra jautājuma ir īsa atbilde, ko pateikt skaļi, un vieta kodā, ko parādīt.

## Jautājumi un atbildes

### 1. Kas notiek no brīža, kad Claude saņem jautājumu, līdz atbildei?

Es uzrakstu jautājumu, un Claude izvēlas vienu no maniem četriem rīkiem, piemēram, `brieza_kartite` ar numuru 12. Claude nosūta pieprasījumu uz manas lietotnes adresi `/mcp`. Serveris izpilda SQL vaicājumu un atdod datus JSON formātā. No šiem datiem Claude uzraksta atbildi saviem vārdiem.

**Kur kodā:** `app/main.py`: `app.router.routes.extend(mcp_lietotne.routes)` pievieno adresi `/mcp`. `app/mcp_serveris.py`: `brieza_kartite` sagatavo atbildi, `_atbilde` ieraksta izsaukumu žurnālā. `app/vaicajumi.py`: `briedis` izpilda SQL.

### 2. Kā Claude izvēlas rīku?

Claude manu kodu neredz. Tas redz tikai rīka nosaukumu, aprakstu un parametrus. Tāpēc katrs apraksts sākas ar „Lieto, ja jautā…”. Rīks `atrast_apmeklejumus` pat pasaka, ka par bulli ar numuru jālieto `brieza_kartite`.

**Kur kodā:** `app/mcp_serveris.py`: apraksts ir teksts trīskāršajās pēdiņās katras `@mcp.tool` funkcijas sākumā. Parametru skaidrojumi ir `Field(description=…)`.

### 3. Kāpēc rīki tikai lasa, un kas mainītos, ja tie varētu rakstīt?

Claude var jautājumu pārprast, un piezīmē kāds var ierakstīt tekstu, kas izskatās pēc komandas. Ja rīks tikai lasa, sliktākais ir nepareiza atbilde, bet dati paliek veseli. Ja rīki varētu rakstīt, vajadzētu pieteikšanos, tādu pašu datu pārbaudi kā formai, cilvēka apstiprinājumu pirms katras izmaiņas un izmaiņu žurnālu.

**Kur kodā:** `app/vaicajumi.py`: `lasit` katru lasīšanu sāk ar `SET TRANSACTION READ ONLY`, tāpēc rakstīt neļauj pati datubāze. `app/mcp_serveris.py`: `LASA` pasaka Claude, ka rīks neko nemaina.

### 4. Kāpēc MCP serveris ir publisks bez pieteikšanās, ja kursa slaidos to neiesaka?

Slaidos ir taisnība, ja dati ir īsti. Šeit dati ir izdomāti, rīki tikai lasa, un tieši tāpat strādā pasniedzēja paraugs. Ar īstiem datiem es liktu pieteikšanos ar OAuth 2.1, ko claude.ai atbalsta.

**Kur kodā:** `app/mcp_serveris.py`: `_aizsardziba` pieņem tikai pieprasījumus, kas sūtīti uz mūsu adresi. Pieteikšanās tur nav, un tas ir apzināti. `app/sakumdati.py`: izdomātie dati.

### 5. Kā tabulas ir saistītas, un kas notiek, ja izdzēš ierakstu, uz kuru atsaucas?

Vienai kamerai ir daudz apmeklējumu, un vienam briedim ir daudz apmeklējumu. Apmeklējumam vienmēr ir kamera, bet brieža var nebūt. Kameru, kurai ir apmeklējumi, datubāze izdzēst neļauj. Ja izdzēš briedi, apmeklējumi paliek, tikai saite kļūst tukša.

**Kur kodā:** `migracijas/001_sakums.sql`: `kamera_id … ON DELETE RESTRICT` un `briedis_id … ON DELETE SET NULL`. `app/vaicajumi.py`: `APMEKLEJUMS` savieno tabulas ar `JOIN` un `LEFT JOIN`. `LEFT JOIN` vajag, lai sarakstā paliktu arī apmeklējumi bez brieža.

### 6. Kas notiek pēc servera restarta?

Dati paliek, jo tie ir Postgres datubāzē, nevis lietotnes atmiņā. Startējot lietotne pārbauda, vai ir jaunas migrācijas, un izpilda katru tikai vienu reizi. Izdomātos sākumdatus tā ieliek tikai tad, ja kameru tabula ir tukša.

**Kur kodā:** `app/main.py`: `dzive` ir darbi pie starta. `app/db.py`: `migret` atceras izpildītos failus tabulā `migracijas`, `sakumdati` saskaita kameras un, ja tās jau ir, neko nedara.

### 7. Kur glabājas paroles un atslēgas, un kāpēc ne kodā?

Vienīgais noslēpums ir datubāzes adrese ar paroli, un tā ir vides mainīgajā `DATABASE_URL`. Render to ieliek pats, savā datorā tā ir failā `.env`, ko Git neņem līdzi. Kodā paroli rakstīt nedrīkst, jo publiskā GitHub repozitorijā to redz visi un tā paliek vēsturē arī pēc izdzēšanas.

**Kur kodā:** `app/db.py`: `_adrese` nolasa mainīgo. `render.yaml`: `fromDatabase`. `.gitignore`: rinda `.env`. `.env.example`: tikai nosaukums bez vērtības.

### 8. Kā lietotne ir pasargāta no SQL injekcijas?

Lietotāja tekstu es nekad nelīmēju SQL vaicājumā. Tas aiziet atsevišķi kā parametrs, un datubāze to uztver tikai kā vērtību, nevis kā komandu. Ja meklētājā ieraksta `'; DROP TABLE`, lietotne vienkārši meklē šādu tekstu un neko neatrod.

**Kur kodā:** `app/vaicajumi.py`: `apmeklejumu_saraksts` raksta `%(suga)s` un vērtību ieliek vārdnīcā `vertibas`. Tas, kas tur salikts ar `f"…"`, ir tikai mani pašu teksti, piemēram, `APMEKLEJUMS`.

### 9. Kāpēc FastAPI, nevis Flask kā stundās?

MCP bibliotēkas serveris ir asinhrona (ASGI) lietotne, un FastAPI ir tāda pati. Tāpēc lapas un MCP serveris strādā vienā procesā ar vienu adresi. Flask ir cita veida (WSGI) lietotne, tur vajadzētu otru serveri vai pārveidotāju. Pārējais ir ļoti līdzīgs: `@app.get` ir kā `@app.route`, un veidnes abos ir Jinja2.

**Kur kodā:** `app/main.py`: `app = FastAPI(…)`, `mcp.session_manager.run()` funkcijā `dzive` un nākamā rinda aiz `app`, kas pievieno `/mcp`.

### 10. Kur MI kļūdījās?

MI ieteica klasi `FastMCP`, bet MCP bibliotēkas 2. versijā tās vairs nav, tur ir `MCPServer`. MCP serveris uz publisku adresi atbildēja ar kļūdu 421, līdz norādījām atļauto adresi. Ja MCP serveri pievienotu saknes adresei, tas aizsegtu lapu „nav atrasts”, tāpēc pievienojam tikai adresi `/mcp`.

**Kur kodā:** `app/mcp_serveris.py`: `from mcp.server import MCPServer` un `_aizsardziba`. `app/main.py`: `app.router.routes.extend(mcp_lietotne.routes)`. Pilns saraksts ar to, kā kļūdu pamanīja un izlaboja, ir failā `uzvednes.md`.

## Demonstrācija

Kopā 15 minūtes. Dažas minūtes pirms sākuma atver lapu un vienreiz pajautā kaut ko Claude, jo bezmaksas serviss pēc 15 minūtēm bez apmeklētājiem aizmieg un pirmo reizi veras lēni.

1. **Prezentācija**, 8 slaidi (4 minūtes).
2. **Saraksts.** Ieraksti meklētājā „mezacuka” bez garumzīmēm, tad izvēlies filtru. Atver vienu apmeklējumu.
3. **Jautā Claude:** „Kad un kur pēdējoreiz redzēts bullis Nr. 12?” Atbildei jāsakrīt ar buļļa kartīti lapā. Pēc pārbaudes 22. decembrī datos ir 3 apmeklējumi, pēdējais plkst. 19:17 Purva stigā.
4. **Pievieno apmeklējumu:** kamera Meža pļava, klase „Pieaudzis bullis”, bullis Nr. 12. Datums, laiks un suga staltbriedis formā jau ir. Pēc saglabāšanas lapa saka „Apmeklējums ir saglabāts.”
5. **Jautā Claude vēlreiz to pašu.** Tagad jābūt: Meža pļavā, jaunais laiks, kopā 4 apmeklējumi. Tas pierāda, ka Claude lasa tos pašus datus.
6. **Kļūdas.** Atver formu, ieraksti skaitu 80 un rītdienas datumu. Serveris atbild „Skaitam jābūt veselam skaitlim no 1 līdz 50.” un „Laiks nevar būt nākotnē.” Pārējie lauki paliek aizpildīti.
7. **Restarts**, ja pasniedzējs to prasa: Render panelī izvēlies „Manual Deploy”, tad „Restart service”, un parādi, ka jaunais apmeklējums ir vietā.

Lapā nav dzēšanas. Ja 4. soli izmēģini iepriekš, tas apmeklējums paliek, un skaitļi 3. un 5. solī būs lielāki. Pirms aizstāvēšanas pajautā Claude un pieraksti, cik apmeklējumu ir tagad.

## Izmaiņa 25 minūtēs

Kārtība vienmēr ir tā pati:

1. Iedod MI aģentam gatavo teikumu.
2. Izlasi izmaiņas ar `git diff`. Pasaki skaļi, kas mainījās un kāpēc.
3. Pārstartē lietotni savā datorā un pārbaudi, kā rakstīts zemāk.
4. Saglabā ar doto commit nosaukumu un izpildi `git push`. GitHub Actions palaiž testus, un Render pats uzliek jauno versiju. Tas prasa dažas minūtes.

Testus var palaist arī pats ar `python -m pytest`, bet tiem vajag atsevišķu datubāzi ar nemainītiem sākumdatiem.

### A. Jauns lauks tabulā un lapā: vēja virziens `vejs`

**Ko mainīt pēc kārtas**

1. Jauns fails `migracijas/002_vejs.sql`. Veco failu `001_sakums.sql` nemaina, jo tas jau ir izpildīts.

   ```sql
   ALTER TABLE apmeklejumi ADD COLUMN vejs text
     CHECK (vejs IN ('Z', 'ZA', 'A', 'DA', 'D', 'DR', 'R', 'ZR'));
   ```

2. `app/vaicajumi.py`: `APMEKLEJUMS` (pieliek `a.vejs`), `LAUKI` (pieliek `vejs = %(vejs)s`) un `pievienot` (kolonna un vērtība).
3. `app/noteikumi.py`: pie `BULLU_KLASES` pieliek sarakstu `VEJI`. Funkcijā `parbaudi` pieliek `"vejs"` sarakstam `lauki`, pārbaudi un vērtību vārdnīcā `dati` (`f["vejs"] or None`).
4. `app/main.py`: `formas_lauki` (jauns formas lauks), `radit_formu` (`"veji": VEJI` vārdnīcā `izveles`), `jauns` (tukša vērtība) un `labot` (vērtība no datubāzes).
5. `templates/forma.html` (izvēles lauks ar makro `izvele`, tāpat kā klasei) un `templates/apmeklejums.html` (rinda pie faktiem).

Ja vējš jāredz arī Claude, `app/mcp_serveris.py` funkcijā `_apmeklejums` pieliek `"vejs": a["vejs"]`.

**Teikums MI aģentam:** „Pievieno apmeklējumam neobligātu lauku „Vēja virziens” (`vejs`: Z, ZA, A, DA, D, DR, R, ZR). Izveido `migracijas/002_vejs.sql`, tad papildini `vaicajumi.py`, `noteikumi.py`, `main.py`, `forma.html` un `apmeklejums.html`. Veco migrāciju nemaini. Atļautos virzienus glabā sarakstā `VEJI` failā `noteikumi.py`. Nederīgai vērtībai rādi: Izvēlies vēja virzienu no saraksta.”

**Kā pārbaudīt:** pievieno apmeklējumu ar vēju ZR, un tā lapā jābūt ZR. Vecie apmeklējumi atveras kā iepriekš, tikai bez vēja. Pārstartē lietotni: vērtība paliek.

**Commit:** `Jauns lauks: vēja virziens apmeklējumam`

### B. Cita kārtošana: vispirms lielākie bari

**Ko mainīt pēc kārtas**

1. `app/vaicajumi.py`: virs `apmeklejumu_saraksts` pieliek atļautās secības, funkcijai pieliek parametru `seciba="jaunakie"` un vaicājumā aiz `ORDER BY` lieto `{SECIBAS[seciba]}`.

   ```python
   # Kolonnas nosaukumu nevar nodot kā parametru, tāpēc drīkst izvēlēties tikai no šī saraksta.
   SECIBAS = {"jaunakie": "a.laiks DESC, a.id DESC", "lielakie": "a.skaits DESC, a.laiks DESC"}
   ```

2. `app/main.py`: funkcijā `atrast` pieliek `seciba="lielakie"`.

MCP rīku nemaina: tas parametru nenorāda, tāpēc Claude joprojām saņem jaunākos vispirms.

**Teikums MI aģentam:** „Sakārto apmeklējumu sarakstu lapā pēc dzīvnieku skaita, lielākie vispirms, un vienādus pēc laika. Failā `vaicajumi.py` izveido atļauto secību vārdnīcu un parametru `seciba`, `main.py` to nodod funkcijā `atrast`. MCP rīka secību nemaini.”

**Kā pārbaudīt:** saraksta augšā ir „5 mežacūkas”, tad „4 mežacūkas”, tad „3 staltbriežu govis”. Filtri strādā kā iepriekš.

**Commit:** `Saraksts kārtots pēc dzīvnieku skaita`

### C. Jauns pārbaudes noteikums: sugai „cits” vajag piezīmi

**Ko mainīt:** tikai `app/noteikumi.py`, funkciju `parbaudi`, tieši aiz piezīmes garuma pārbaudes.

```python
    if f["suga"] == "cits" and not f["piezime"]:
        kludas["piezime"] = "Ja suga ir „cits”, piezīmē ieraksti, kas tas ir."
```

**Teikums MI aģentam:** „Failā `noteikumi.py` pievieno noteikumu: ja suga ir „cits”, piezīme ir obligāta. Ziņojums: Ja suga ir „cits”, piezīmē ieraksti, kas tas ir. Pievieno arī testu failā `tests/test_noteikumi.py`.”

**Kā pārbaudīt:** formā izvēlies sugu „cits” un atstāj piezīmi tukšu. Zem piezīmes jāparādās ziņojumam, un nekas netiek saglabāts. Ar piezīmi „āpsis” saglabā.

**Commit:** `Jauns noteikums: sugai „cits” vajadzīga piezīme`

### D. Papildu lauks MCP rīka atbildē: vai šim bullim sekoju

**Ko mainīt:** tikai `app/mcp_serveris.py`, funkciju `brieza_kartite`. Datubāzes vaicājums `briedis` lauku `seko` jau atdod.

1. Vārdnīcā `atbilde` aiz rindas `"klase"` pieliek:

   ```python
        "sekoju": "jā" if b["seko"] else "nē",
   ```

2. Rīka aprakstā aiz „kāds ir trofejas diapazons” pieliek „un vai mednieks tam seko”, lai Claude zinātu, kad šo rīku lietot.

**Teikums MI aģentam:** „MCP rīka `brieza_kartite` atbildē pievieno lauku `sekoju` ar vērtību „jā” vai „nē” no datubāzes lauka `seko` un papildini rīka aprakstu. Citus rīkus nemaini.”

**Kā pārbaudīt:** jautā Claude jaunā sarunā: „Kuram bullim es sekoju, Nr. 12 vai Nr. 3?” Jābūt: Nr. 12. To pašu rāda lapa „Brieži”.

**Commit:** `MCP rīks brieza_kartite pasaka, vai bullim seko`
