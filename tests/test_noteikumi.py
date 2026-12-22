"""Formas pārbaudes noteikumi. Datubāzi šie testi neizmanto."""
from datetime import datetime, timedelta

import pytest

from app.formati import RIGA
from app.noteikumi import parbaudi

from .paligi import forma

KAMERAS, BULLI = ["RDE-01", "RDE-02", "RDE-03"], [3, 4, 7, 9, 12, 15]
BULLIS = {"suga": "staltbriedis", "klase": "pieaudzis bullis", "bullis": "12"}


def kludas(**izmainas):
    return parbaudi(forma(**izmainas), KAMERAS, BULLI)[1]


def test_pareiza_forma_ir_bez_kludam():
    dati, kludas = parbaudi(forma(**BULLIS, skaits="1", temperatura="-3"), KAMERAS, BULLI)
    assert kludas == {}
    assert (dati["kamera"], dati["bullis"], dati["skaits"], dati["temperatura"]) == ("RDE-02", 12, 1, -3)
    assert dati["laiks"].tzinfo is not None


@pytest.mark.parametrize("izmainas, lauks, zinojums", [
    ({"kamera": ""}, "kamera", "Izvēlies kameru no saraksta."),
    ({"kamera": "RDE-99"}, "kamera", "Izvēlies kameru no saraksta."),
    ({"suga": ""}, "suga", "Izvēlies sugu no saraksta."),
    ({"suga": "lācis"}, "suga", "Izvēlies sugu no saraksta."),
    ({"datums": ""}, "laiks", "Ievadi datumu un laiku."),
    ({"laiks": ""}, "laiks", "Ievadi datumu un laiku."),
    ({"datums": "2026-02-30"}, "laiks", "Ievadi datumu un laiku."),
    ({"skaits": ""}, "skaits", "Skaitam jābūt veselam skaitlim no 1 līdz 50."),
    ({"skaits": "0"}, "skaits", "Skaitam jābūt veselam skaitlim no 1 līdz 50."),
    ({"skaits": "51"}, "skaits", "Skaitam jābūt veselam skaitlim no 1 līdz 50."),
    ({"skaits": "2.5"}, "skaits", "Skaitam jābūt veselam skaitlim no 1 līdz 50."),
    ({"skaits": "daudz"}, "skaits", "Skaitam jābūt veselam skaitlim no 1 līdz 50."),
    ({"temperatura": "46"}, "temperatura", "Temperatūrai jābūt no −45 līdz 45 °C."),
    ({"temperatura": "-46"}, "temperatura", "Temperatūrai jābūt no −45 līdz 45 °C."),
    ({"temperatura": "auksts"}, "temperatura", "Temperatūrai jābūt no −45 līdz 45 °C."),
    ({"suga": "stirna", "klase": "govs"}, "klase", "Klasi var norādīt tikai staltbriedim."),
    ({**BULLIS, "klase": "govs"}, "bullis",
     "Bulli ar numuru var norādīt tikai tad, ja klase ir „jauns bullis” vai „pieaudzis bullis”."),
    ({**BULLIS, "klase": ""}, "bullis",
     "Bulli ar numuru var norādīt tikai tad, ja klase ir „jauns bullis” vai „pieaudzis bullis”."),
    ({"piezime": "x" * 301}, "piezime", "Piezīme ir par garu: atļautas 300 rakstzīmes."),
])
def test_nepareizs_lauks_dod_savu_zinojumu(izmainas, lauks, zinojums):
    assert kludas(**izmainas) == {lauks: zinojums}


def test_laiks_nevar_but_nakotne():
    velak = datetime.now(RIGA) + timedelta(minutes=5)
    assert kludas(datums=velak.strftime("%Y-%m-%d"), laiks=velak.strftime("%H:%M")) == {"laiks": "Laiks nevar būt nākotnē."}


@pytest.mark.parametrize("izmainas", [
    {"skaits": "1"}, {"skaits": "50"}, {"temperatura": "-45"}, {"temperatura": "45"}, {"temperatura": ""},
    {"piezime": "x" * 300}, {**BULLIS, "klase": "jauns bullis", "bullis": "15"}, {"suga": "staltbriedis", "klase": "teļš"},
])
def test_robezvertibas_ir_atlautas(izmainas):
    assert kludas(**izmainas) == {}


def test_nezinams_bullis_nav_atlauts():
    assert list(kludas(**{**BULLIS, "bullis": "99"})) == ["bullis"]


def test_vairakas_kludas_parada_reize():
    assert set(kludas(kamera="", suga="", laiks="", skaits="0")) == {"kamera", "suga", "laiks", "skaits"}
