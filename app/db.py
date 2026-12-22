"""Savienojums ar datubāzi, migrācijas un izdomātie sākumdati."""
import os
from pathlib import Path

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

SAKNE = Path(__file__).resolve().parent.parent


def _adrese():
    """Datubāzes adrese no vides mainīgā; savā datorā to var ierakstīt failā .env."""
    fails = SAKNE / ".env"
    if "DATABASE_URL" not in os.environ and fails.exists():
        for rinda in fails.read_text("utf-8").splitlines():
            if rinda.startswith("DATABASE_URL="):
                return rinda.split("=", 1)[1].strip()
    return os.environ["DATABASE_URL"]


# Savienojumu krājums: katrs pieprasījums aizņemas gatavu savienojumu, nevis atver jaunu.
# reconnect_timeout=5: ja datubāze uz brīdi pazūd, savienojumu atjauno dažās sekundēs.
pool = ConnectionPool(_adrese(), min_size=1, max_size=5, open=False, timeout=10, reconnect_timeout=5,
                      kwargs={"row_factory": dict_row}, check=ConnectionPool.check_connection)


def migret():
    """Izpilda katru migrācijas failu vienu reizi un atceras to tabulā „migracijas”."""
    with pool.connection() as c:
        # Ja startē divi serveri reizē, otrs šeit pagaida (tikai Postgres iespēja).
        c.execute("SELECT pg_advisory_xact_lock(4242)")
        c.execute("CREATE TABLE IF NOT EXISTS migracijas (fails text PRIMARY KEY, laiks timestamptz DEFAULT now())")
        izpilditi = {r["fails"] for r in c.execute("SELECT fails FROM migracijas")}
        for fails in sorted((SAKNE / "migracijas").glob("*.sql")):
            if fails.name not in izpilditi:
                c.execute(fails.read_text("utf-8"))
                c.execute("INSERT INTO migracijas (fails) VALUES (%s)", (fails.name,))


def sakumdati():
    """Ieliek izdomātos datus tikai tad, ja kameru tabula ir tukša. Restarts datus nemaina."""
    from .sakumdati import APMEKLEJUMI, BRIEZI, KAMERAS
    with pool.connection() as c:
        c.execute("SELECT pg_advisory_xact_lock(4243)")
        if c.execute("SELECT count(*) AS n FROM kameras").fetchone()["n"]:
            return
        cur = c.cursor()
        cur.executemany(
            """INSERT INTO kameras (kods, nosaukums, baterija, signals, pedeja_saite)
               VALUES (%s, %s, %s, %s, now() - make_interval(mins => %s))""", KAMERAS)
        cur.executemany(
            """INSERT INTO briezi (numurs, klase, cic_no, cic_lidz, pirmoreiz, seko)
               VALUES (%s, %s, %s, %s, %s, %s)""", BRIEZI)
        cur.executemany(
            """INSERT INTO apmeklejumi (laiks, kamera_id, suga, klase, skaits, drosiba, briedis_id,
                                        statuss, temperatura, piezime)
               VALUES (date_trunc('minute', now()) - make_interval(mins => %s),
                       (SELECT id FROM kameras WHERE kods = %s), %s, %s, %s, %s,
                       (SELECT id FROM briezi WHERE numurs = %s), %s, %s, %s)""", APMEKLEJUMI)
