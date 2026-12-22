"""Visi SQL vaicājumi vienuviet.

Šīs funkcijas lieto gan lapas, gan MCP rīki, tāpēc Claude un lapa vienmēr rāda vienus un tos pašus datus.
Vērtības SQL vaicājumos nonāk tikai kā parametri (%(nosaukums)s), nekad kā salīmēts teksts.
"""
import re
from contextlib import contextmanager

from .db import pool

# Kolonnas un tabulu savienojums, kas vajadzīgs katram apmeklējumam.
APMEKLEJUMS = """
    SELECT a.id, a.laiks, a.suga, a.klase, a.skaits, a.drosiba, a.statuss, a.temperatura, a.piezime,
           k.kods AS kamera, k.nosaukums AS vieta, b.numurs AS bullis
    FROM apmeklejumi a
    JOIN kameras k ON k.id = a.kamera_id
    LEFT JOIN briezi b ON b.id = a.briedis_id
"""

# Meklēšanai: mazie burti bez garumzīmēm un mīkstinājumiem, lai „mezacuka” atrod „mežacūka”.
BEZ_ZIMEM = "translate(lower({}), 'āčēģīķļņšūž', 'acegiklnsuz')"
# Pirms katra vārda ir atstarpe, tāpēc var meklēt tikai vārdu sākumos: „āpsis” neatrod „lapsa”.
MEKLEJAMAIS = BEZ_ZIMEM.format(
    """' ' || concat_ws(' ', a.suga, a.klase, k.nosaukums, k.kods, 'nr. ' || b.numurs,
       CASE a.suga WHEN 'staltbriedis' THEN 'briedis' WHEN 'mežacūka' THEN 'cūka' END)""")


@contextmanager
def lasit():
    """Savienojums tikai lasīšanai: rakstīt šeit neļauj pati datubāze."""
    with pool.connection() as c:
        c.execute("SET TRANSACTION READ ONLY")
        yield c


def varda_sakums(vards):
    """Cik burtus meklēt. Latviešu vārdiem mainās galotnes, tāpēc pēdējos divus burtus izlaiž:
    „cūkas” meklē kā „cūk”, „mežacūkas” kā „mežac”. Kodus un numurus (RDE-02) meklē pilnus."""
    if any(zime.isdigit() for zime in vards):
        return len(vards)
    return max(3, min(5, len(vards) - 2))


# ---------- lasīšana ----------

def apmeklejumu_saraksts(teksts=None, kamera=None, suga=None, statuss=None, dienas=None, limits=100):
    """Apmeklējumi, jaunākie vispirms. Katrs filtrs ir neobligāts."""
    nosacijumi, vertibas = ["true"], {"limits": limits}
    for nr, vards in enumerate((teksts or "").replace(".", " ").split()):      # arī „Nr.12” ir divi vārdi
        nosacijumi.append(f"{MEKLEJAMAIS} LIKE '%% ' || {BEZ_ZIMEM.format(f'%(vards{nr})s')} || '%%'")
        sakums = vards[:varda_sakums(vards)]
        # Zīmes % un _ vaicājumā LIKE nozīmē „jebkas”, tāpēc priekšā liek \\ un meklē pašu zīmi.
        vertibas[f"vards{nr}"] = re.sub(r"([\\%_])", r"\\\1", sakums)
    if kamera:
        nosacijumi.append("(k.kods ILIKE %(kamera)s OR k.nosaukums ILIKE %(kamera)s)")
        vertibas["kamera"] = f"%{kamera}%"
    if suga:
        nosacijumi.append("a.suga = %(suga)s")
        vertibas["suga"] = suga
    if statuss:
        nosacijumi.append("a.statuss = %(statuss)s")
        vertibas["statuss"] = statuss
    if dienas:
        nosacijumi.append("a.laiks >= now() - make_interval(days => %(dienas)s)")
        vertibas["dienas"] = dienas
    with lasit() as c:
        return c.execute(
            f"{APMEKLEJUMS} WHERE {' AND '.join(nosacijumi)} ORDER BY a.laiks DESC, a.id DESC LIMIT %(limits)s",
            vertibas).fetchall()


def apmeklejums(apmeklejuma_id):
    """Viens apmeklējums vai None, ja tāda nav."""
    with lasit() as c:
        return c.execute(f"{APMEKLEJUMS} WHERE a.id = %s", (apmeklejuma_id,)).fetchone()


def skaitli():
    """Trīs skaitļi virs saraksta."""
    with lasit() as c:
        return c.execute("""
            SELECT (SELECT count(*) FROM apmeklejumi WHERE laiks >= now() - interval '24 hours') AS diena,
                   (SELECT count(*) FROM apmeklejumi WHERE statuss = 'jāpārbauda') AS japarbauda,
                   (SELECT count(*) FROM kameras WHERE baterija < 20 OR signals = 'nav') AS kameras
        """).fetchone()


def kameras():
    """Visas kameras; maina_bateriju ir patiess, ja baterijā palicis mazāk par 20 %."""
    with lasit() as c:
        return c.execute("""
            SELECT k.kods, k.nosaukums, k.baterija, k.signals, k.pedeja_saite,
                   k.baterija < 20 AS maina_bateriju, count(a.id) AS skaits, max(a.laiks) AS pedejais
            FROM kameras k LEFT JOIN apmeklejumi a ON a.kamera_id = k.id
            GROUP BY k.id ORDER BY k.kods
        """).fetchall()


BRIEDIS = """
    SELECT b.numurs, b.klase, b.cic_no, b.cic_lidz, b.pirmoreiz, b.seko,
           count(a.id) AS skaits, max(a.laiks) AS pedejais
    FROM briezi b LEFT JOIN apmeklejumi a ON a.briedis_id = b.id
"""


def briezi():
    """Visi numurētie buļļi: vispirms tie, kuriem seko, tad nesen redzētie."""
    with lasit() as c:
        return c.execute(f"{BRIEDIS} GROUP BY b.id ORDER BY b.seko DESC, max(a.laiks) DESC NULLS LAST, b.numurs").fetchall()


def briedis(numurs, limits=50):
    """Viens bullis ar saviem apmeklējumiem vai None, ja tāda numura nav."""
    with lasit() as c:
        karte = c.execute(f"{BRIEDIS} WHERE b.numurs = %s GROUP BY b.id", (numurs,)).fetchone()
        if karte is None:
            return None
        karte["apmeklejumi"] = c.execute(
            f"{APMEKLEJUMS} WHERE b.numurs = %s ORDER BY a.laiks DESC LIMIT %s", (numurs, limits)).fetchall()
        return karte


def kopsavilkums(dienas=30):
    """Pārskats par periodu: cik apmeklējumu, kādas sugas, kurās stundās un cik gaida pārbaudi."""
    periods = "laiks >= now() - make_interval(days => %(dienas)s)"
    with lasit() as c:
        kopa = c.execute(f"""
            SELECT count(*) AS apmeklejumi, coalesce(sum(skaits), 0) AS dzivnieki,
                   count(*) FILTER (WHERE statuss = 'jāpārbauda') AS japarbauda
            FROM apmeklejumi WHERE {periods}""", {"dienas": dienas}).fetchone()
        sugas = c.execute(f"""
            SELECT suga, count(*) AS apmeklejumi, sum(skaits) AS dzivnieki
            FROM apmeklejumi WHERE {periods}
            GROUP BY suga ORDER BY count(*) DESC, suga""", {"dienas": dienas}).fetchall()
        stundas = c.execute(f"""
            SELECT extract(hour FROM laiks AT TIME ZONE 'Europe/Riga')::int AS stunda, count(*) AS apmeklejumi
            FROM apmeklejumi WHERE {periods}
            GROUP BY 1 ORDER BY 2 DESC FETCH FIRST 3 ROWS WITH TIES""", {"dienas": dienas}).fetchall()
    # WITH TIES: ja vairākām stundām ir vienāds skaits, rāda visas, nevis nejauši izvēlētas.
    stundas.sort(key=lambda s: (-s["apmeklejumi"], s["stunda"]))
    return {**kopa, "sugas": sugas, "stundas": stundas}


# ---------- rakstīšana (to lieto tikai lapas, MCP rīki nekad) ----------

LAUKI = """
    kamera_id = (SELECT id FROM kameras WHERE kods = %(kamera)s),
    briedis_id = (SELECT id FROM briezi WHERE numurs = %(bullis)s),
    laiks = %(laiks)s, suga = %(suga)s, klase = %(klase)s, skaits = %(skaits)s,
    temperatura = %(temperatura)s, piezime = %(piezime)s
"""


def pievienot(dati):
    """Pievieno cilvēka ierakstītu apmeklējumu un atgriež tā id. MI drošības tam nav."""
    with pool.connection() as c:
        return c.execute("""
            INSERT INTO apmeklejumi (kamera_id, briedis_id, laiks, suga, klase, skaits, temperatura, piezime, statuss)
            VALUES ((SELECT id FROM kameras WHERE kods = %(kamera)s),
                    (SELECT id FROM briezi WHERE numurs = %(bullis)s),
                    %(laiks)s, %(suga)s, %(klase)s, %(skaits)s, %(temperatura)s, %(piezime)s, 'apstiprināts')
            RETURNING id""", dati).fetchone()["id"]


def labot(apmeklejuma_id, dati):
    """Saglabā izmaiņas. Ja mainīta suga, klase vai bullis, statuss kļūst „labots”."""
    with pool.connection() as c:
        c.execute(f"""
            UPDATE apmeklejumi SET {LAUKI},
                statuss = CASE WHEN suga IS DISTINCT FROM %(suga)s OR klase IS DISTINCT FROM %(klase)s
                                 OR briedis_id IS DISTINCT FROM (SELECT id FROM briezi WHERE numurs = %(bullis)s)
                               THEN 'labots' ELSE statuss END
            WHERE id = %(id)s""", {**dati, "id": apmeklejuma_id})


def apstiprinat(apmeklejuma_id):
    """Cilvēks apstiprina MI minējumu. Atgriež True, ja bija ko apstiprināt."""
    with pool.connection() as c:
        return c.execute("""UPDATE apmeklejumi SET statuss = 'apstiprināts'
                            WHERE id = %s AND statuss = 'jāpārbauda' RETURNING id""", (apmeklejuma_id,)).fetchone() is not None
