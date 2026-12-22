"""Testu sagatavošana: pārbauda datubāzes adresi un vienu reizi palaiž lietotni.

Testiem vajag atsevišķu datubāzi ar nemainītiem sākumdatiem. Tās adresi norāda vides mainīgajā DATABASE_URL.
"""
import os

import pytest
from fastapi.testclient import TestClient

from .paligi import ZIME

ADRESE = os.environ.get("DATABASE_URL", "")
if not ADRESE:
    pytest.exit("Testiem vajag savu datubāzi: iestati vides mainīgo DATABASE_URL.", returncode=2)
if "render.com" in ADRESE.lower():
    pytest.exit("DATABASE_URL ved uz Render datubāzi. Testi raksta un dzēš datus, tāpēc tur tos nelaiž.", returncode=2)


def iztirit():
    """Izdzēš tikai testu pievienotos apmeklējumus: tiem piezīme sākas ar vārdu TESTS."""
    from app.db import pool
    with pool.connection() as c:
        c.execute("DELETE FROM apmeklejumi WHERE starts_with(piezime, %s)", (ZIME,))


@pytest.fixture(scope="session")
def lietotne():
    """Palaiž lietotni vienu reizi visiem testiem. „with” izpilda arī tās sākumu un beigas."""
    from app.main import app
    # MCP serveris savā datorā atbild tikai adresei localhost, tāpēc testa adresei jābūt tādai.
    with TestClient(app, base_url="http://localhost:8000") as klients:
        yield klients


@pytest.fixture
def klients(lietotne):
    """Palaistā lietotne; pirms un pēc katra testa iztīra testu datus."""
    iztirit()
    yield lietotne
    iztirit()
