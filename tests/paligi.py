"""Palīgi testiem: pareizi aizpildīta forma un MCP izsaukums."""
import json
from datetime import datetime

from app.formati import RIGA

ZIME = "TESTS"  # ar šo vārdu sākas katra testu piezīme, un pēc tās testi savus ierakstus izdzēš


def forma(**izmainas):
    """Pareizi aizpildīta forma par šo brīdi. Tests maina tikai tos laukus, ko pārbauda."""
    tagad = datetime.now(RIGA)
    return {"kamera": "RDE-02", "datums": tagad.strftime("%Y-%m-%d"), "laiks": tagad.strftime("%H:%M"),
            "suga": "stirna", "klase": "", "skaits": "1", "bullis": "", "temperatura": "", "piezime": ZIME, **izmainas}


def mcp_sauc(klients, metode, parametri):
    """Nosūta MCP serverim vienu JSON-RPC pieprasījumu, tāpat kā to dara Claude."""
    atbilde = klients.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": metode, "params": parametri},
                           headers={"Accept": "application/json, text/event-stream"})
    assert atbilde.status_code == 200, atbilde.text
    return atbilde.json()["result"]


def riks(klients, nosaukums, **argumenti):
    """Izsauc MCP rīku un atgriež tā atbildi kā vārdnīcu."""
    rezultats = mcp_sauc(klients, "tools/call", {"name": nosaukums, "arguments": argumenti})
    assert not rezultats.get("isError"), rezultats
    return json.loads(rezultats["content"][0]["text"])
