from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.base import ROOT
from app.catalogo import Catalogo
from app.consultas import router as consultas
from app.tmdb import TMDB
from app.web import router as web

FRONT = ROOT / "frontend"


@asynccontextmanager
async def inicio(app):
    load_dotenv(ROOT / ".env")
    app.state.catalogo = Catalogo()
    app.state.tmdb = TMDB()
    try:
        yield
    finally:
        app.state.tmdb.http.close()


app = FastAPI(title="Fotograma · API de streaming", version="1.0.0", lifespan=inicio)
app.include_router(consultas)
app.include_router(web)
app.mount("/static", StaticFiles(directory=FRONT), name="static")


@app.get("/", include_in_schema=False)
@app.get("/buscar", include_in_schema=False)
@app.get("/titulo/{identificador}", include_in_schema=False)
def interfaz():
    return FileResponse(FRONT / "index.html")
