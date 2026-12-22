# Uzvedņu žurnāls

Red Deer Edge, 2026. gada 22. decembris. Kodu un dokumentu pirmos variantus rakstīja MI aģents Claude Code (modelis Claude Opus 5.6). Tēmu, prasības un termiņu noteicu es, un es atbildu par rezultātu.

## Uzvednes pa posmiem

### 1. Specifikācija un izskats

Uzvedne (īsināta vietā, kur minēta kursa vietne):

> Create a prompt for demo app creation for my wildlife camera. Resource can be find in prevous chats also artifacts. […] index all available information regarding my programming course, and then create a technical specification, what is needed to create a graduation work for my course. And then with this specification in mind, you will determine how the app should look like.

Rezultāts: specifikācija pēc prasībām O1–O7 un V1–V10, seši ekrānu zīmējumi un būvēšanas uzvedne. Pirms uzvednes pabeigšanas aģents nelielā izmēģinājumā pārbaudīja datubāzes shēmu, sākumdatus un MCP servera pieslēgšanu.

### 2. Būvēšanas uzvedne

Pilns teksts: [docs/uzvednes/01_buvesanas_uzvedne.md](docs/uzvednes/01_buvesanas_uzvedne.md). Tai ir kursā mācītā uzbūve: loma, mērķis, tehnoloģijas, funkcijas, ierobežojumi, darba secība un rezultāts.

### 3. Būvēšana ar pieciem aģentiem

> Now execute this prompt in new chat window and use subagents as Opus 0.56 to build it. I need it in max 30 minutes.

Galvenais aģents pats uzrakstīja datubāzi, sākumdatus un SQL vaicājumus. Tad tas sagatavoja kopīgu līgumu ([docs/uzvednes/02_agentu_ligums.md](docs/uzvednes/02_agentu_ligums.md)) un sadalīja darbu. Līgums nosaka, kuram pieder kurš fails un kādus datus katra lapa saņem, lai aģenti var strādāt vienlaikus un netraucē cits citam.

| Aģents | Uzdevums īsumā |
| --- | --- |
| Skats | Veidnes un stils pēc zīmējumiem: telefons 390 px, dators ar tabulu, bez iekļautiem skriptiem |
| Serveris | Lapu adreses, forma, datu pārbaude ar precīziem paziņojumiem, kļūdu lapas, drošības galvenes |
| MCP | Četri rīki, kas tikai lasa, teikums, ja nekas nav atrasts, automātiskie testi un GitHub Actions |
| Dokumenti | README, tehniskais apraksts ar shēmu, lietotāja pamācība |
| Prezentācija | Astoņi slaidi un piezīmes aizstāvēšanai |

### 4. Pārbaude

- 107 automātiskie testi pārbauda noteikumus, lapas un MCP rīkus. GitHub Actions tos palaiž pēc katra `git push`.
- Atsevišķs pārbaudes skripts savā datorā un publicētajā adresē izgāja cauri prasībām O1–O5: lapas, filtri, nederīga forma, neesošas adreses un četri MCP rīki.
- Serveri pārstartējot, pievienotais apmeklējums saglabājās. Pārtraucot savienojumu ar datubāzi, lapa parādīja saprotamu tekstu, nevis kļūdu.
- Cits MI aģents projektu pārbaudīja no malas: noklonēja repozitoriju, izpildīja README soļus un salīdzināja MCP atbildes ar lapu. Pēc tā laboja meklēšanu un valodas kļūdas.
- MCP serveris pievienots claude.ai kā savienotājs. Claude pareizi atbildēja uz visiem pieciem tabulas T2 jautājumiem; ekrānuzņēmumi ir mapē [docs/ekranuznemumi](docs/ekranuznemumi).
- Visas lapas apskatītas telefona (390 × 844) un datora (1280 × 880) izmērā.

## MI kļūdas: kas bija nepareizi, kā to pamanīja un kā izlaboja

| Nr. | Kas bija nepareizi | Kā to pamanīja | Kā izlaboja |
| --- | --- | --- | --- |
| 1 | MI rakstīja `from mcp.server.fastmcp import FastMCP`. MCP bibliotēkas 2. versijā šādas klases vairs nav | Palaižot izmēģinājumu, programma apstājās jau pie importa | Lieto `from mcp.server import MCPServer` (`app/mcp_serveris.py`) |
| 2 | MCP serveris strādāja savā datorā, bet publiskai adresei atbildēja ar kļūdu `421 Invalid Host header` | Izmēģinājumā serverim nosūtīja pieprasījumu ar publisku adresi, nevis `localhost` | Funkcija `_aizsardziba()` atļauj tieši to adresi, ko dod Render |
| 3 | MCP serveri pievienojot saknes adresei `/`, tas pārtvertu visas nezināmās adreses, un lapa „nav atrasts” nekad neparādītos | Pārbaudot neesošu adresi izmēģinājumā | MCP adresi pievieno lietotnes maršrutiem: `app.router.routes.extend(...)` (`app/main.py`) |
| 4 | Specifikācijā MI rakstīja, ka formā ir astoņi lauki. Zīmējumā to ir deviņi, jo datums un laiks ir atsevišķi | Salīdzinot tekstu ar formas zīmējumu | Izlaboja specifikāciju |
| 5 | Meklējot „cūkas”, saraksts bija tukšs. MI meklēja pirmos piecus burtus, bet īsam vārdam tajos ietilpst arī galotne | To atklāja automātiskais tests `test_filtrs_sasaurina_sarakstu` | Funkcija `varda_sakums()` izlaiž pēdējos divus burtus (`app/vaicajumi.py`) |
| 6 | Pēc šī labojuma, meklējot „RDE-01”, lapa rādīja visu trīs kameru apmeklējumus | Izmēģinot lietotāja pamācības piemēru | Vārdus ar cipariem meklē pilnus; pievienots tests |
| 7 | Meklējot „āpsis”, atrada lapsu, jo „āps” ir vārda „lapsa” vidū | Pārbaudot dzīvniekus, kuru datos nav | Meklē tikai vārdu sākumos; pievienots tests |
| 8 | Datorā uz pogas bija „Pievienotapmeklējumu” bez atstarpes, un planšetes izmērā attēls aizsedza daļu jautājuma | Apskatot ekrānuzņēmumus 1280 un 820 pikseļu platumā | Izlabota poga un kartītes izkārtojums (`static/stils.css`) |
| 9 | Pirmajā slaidu variantā attēls bija tik augsts, ka teksts palika zem pogām | Automātiska izmēru pārbaude un ekrānuzņēmumi | Attēls ir zemāks, virsraksts blakus tam (`docs/prezentacija.html`) |
| 10 | Meklējot „stirna”, lapa rādīja 3 apmeklējumus, bet Claude atbildēja, ka ir 2. Lapa meklēja arī piezīmēs, un vienā bija teksts „Var būt arī stirna” | Pārbaudot no malas un salīdzinot lapu ar MCP rīka atbildi | Meklēšana piezīmes vairs neskata; pievienots tests |
| 11 | README solīja, ka testiem pietiek ar komandu `python -m pytest`. Īstenībā testi bez `DATABASE_URL` nestartē | Salīdzinot tekstu ar failu `tests/conftest.py` | README papildināts ar pilnu komandu |

**Kļūda, ko pamanīju es pats.** Kad MI vajadzēja apskatīt kursa vietni, tas pieteikšanās logu atvēra pārlūkā manā datorā, bet man rokās bija tikai telefons. Uzrakstīju: „I can't access computer right now. I'm doing this from phone only.” MI pārgāja uz pārlūku, ko var vadīt no telefona.

## Kas ņemts no lektora parauga „Plaukts”

Pēc parauga [Protagors/plaukts-noliktava](https://github.com/Protagors/plaukts-noliktava) veidota lapa „Jautā Claude” ar MCP adresi un pievienošanas soļiem, dokumentu sadalījums mapē `docs/` un izvietošana ar failu `render.yaml`. Kods nav kopēts: šī lietotne izmanto FastAPI, Postgres un Python MCP serveri, bet paraugs izmanto Flask un n8n.
