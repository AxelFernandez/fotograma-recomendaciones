from fastapi import APIRouter, Query, Request

from .base import normalizar
from .catalogo import PORTADA, SELECCION, ficha

router = APIRouter(prefix="/api", tags=["Catálogo web"])


@router.get("/portada")
def portada(request: Request):
    c, tmdb = request.app.state.catalogo, request.app.state.tmdb
    def tarjeta(i):
        return {**ficha(c.obtener(i)), "tmdb": tmdb.semillas.get(i)}
    return {"destacado": tarjeta(PORTADA), "seleccion": [tarjeta(i) for i in SELECCION]}


@router.get("/buscar")
def buscar(request: Request, q: str = Query(min_length=1, max_length=120), pagina: int = Query(1, ge=1)):
    c, tmdb = request.app.state.catalogo, request.app.state.tmdb
    termino = normalizar(q)
    if not termino:
        return {"total": 0, "resultados": []}
    locales = c.buscar(termino)
    traducidos = tmdb.buscar(q.strip(), c)
    exactos = [f for f in locales if normalizar(f["title"]) == termino]
    unidos = {f["id"]: f for f in exactos + traducidos + locales}
    inicio = (pagina - 1) * 12
    return {"total": len(unidos), "resultados": [{**ficha(f), "tmdb": tmdb.semillas.get(f["id"])}
            for f in list(unidos.values())[inicio:inicio + 12]]}


@router.get("/titulos/{identificador}")
def detalle(identificador: str, request: Request):
    c, tmdb = request.app.state.catalogo, request.app.state.tmdb
    f = c.obtener(identificador)
    return {**f, "tmdb": tmdb.ficha(f),
            "recomendaciones": [{**ficha(s), "tmdb": tmdb.semillas.get(s["id"])} for s in c.similares(f)]}


@router.get("/titulos/{identificador}/tmdb")
def metadatos(identificador: str, request: Request):
    return {"tmdb": request.app.state.tmdb.ficha(request.app.state.catalogo.obtener(identificador))}
