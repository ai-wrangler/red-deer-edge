"""Red Deer Edge: tīmekļa lapas un MCP serveris vienā lietotnē."""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import db


@asynccontextmanager
async def dzive(app):
    db.pool.open(wait=True, timeout=30)
    db.migret()
    db.sakumdati()
    yield
    db.pool.close()


app = FastAPI(title="Red Deer Edge", lifespan=dzive)


@app.get("/veseliba")
def veseliba():
    """Render ar šo adresi pārbauda, vai lietotne strādā."""
    return {"ok": True}
