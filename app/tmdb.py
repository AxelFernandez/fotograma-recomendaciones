"""Búsqueda y metadatos de TMDB. Las claves permanecen en el servidor."""
import json
import os
import time
from threading import Lock

import httpx

from .base import PROCESADOS, normalizar

# Homónimo de 2016 y variante tipográfica, contrastados con la sinopsis de los catálogos.
EQUIVALENCIAS = {"hs763": 329865, "ds1402": 10681}
SEMILLAS = PROCESADOS / "tmdb_portada.json"


def nombres(item):
    return {normalizar(item[k]) for k in ("title", "original_title", "name", "original_name") if item.get(k)}


def anio(item):
    fecha = item.get("release_date") or item.get("first_air_date") or ""
    return int(fecha[:4]) if fecha[:4].isdigit() else None


def tipo(fila):
    return "movie" if fila["type"] == "Movie" else "tv"


def imagen(ruta, ancho):
    if isinstance(ruta, str) and ruta.startswith("/") and not ruta.startswith("//"):
        return f"https://image.tmdb.org/t/p/{ancho}{ruta}"
    return None


def metadatos(item, medio):
    return {"tmdb_id": item["id"], "titulo": item.get("title") or item.get("name"),
            "sinopsis": item.get("overview") or None, "poster": imagen(item.get("poster_path"), "w342"),
            "fondo": imagen(item.get("backdrop_path"), "w1280"),
            "url": f"https://www.themoviedb.org/{medio}/{item['id']}"}


class TMDB:
    def __init__(self):
        token = os.getenv("TMDB_READ_TOKEN")
        clave = os.getenv("TMDB_API_KEY")
        self.activo = bool(token or clave)
        self.http = httpx.Client(base_url="https://api.themoviedb.org/3/",
                                 headers={"Authorization": f"Bearer {token}"} if token else {},
                                 params={"api_key": clave} if clave and not token else {},
                                 timeout=httpx.Timeout(3.0), limits=httpx.Limits(max_connections=12))
        self.semillas = json.loads(SEMILLAS.read_text()) if SEMILLAS.exists() else {}
        self.cache = {}
        self.lock = Lock()
        self.pausa = 0

    def consultar(self, medio, consulta, language="es-AR", **filtros):
        clave = (medio, consulta, language, tuple(filtros.items()))
        ahora = time.monotonic()
        with self.lock:
            guardado = self.cache.get(clave)
            if guardado and guardado[0] > ahora:
                return guardado[1]
            if not self.activo or self.pausa > ahora:
                return []
        try:
            respuesta = self.http.get(f"search/{medio}", params={"query": consulta, "language": language, **filtros})
            if respuesta.status_code in (401, 403, 429):
                with self.lock:
                    self.pausa = ahora + 60
                return []
            respuesta.raise_for_status()
            items = respuesta.json()["results"]
        except (httpx.HTTPError, ValueError, KeyError):
            return []
        with self.lock:
            if len(self.cache) >= 2048:
                self.cache.pop(next(iter(self.cache)))
            self.cache[clave] = (ahora + 3600, items)
        return items

    def ficha(self, fila):
        if fila["id"] in self.semillas:
            return self.semillas[fila["id"]]
        medio = tipo(fila)
        filtro = "year" if medio == "movie" else "first_air_date_year"
        items = self.consultar(medio, fila["title"], **{filtro: fila["release_year"]})
        if fila["id"] in EQUIVALENCIAS:
            matches = [i for i in items if i["id"] == EQUIVALENCIAS[fila["id"]] and anio(i) == fila["release_year"]]
        else:
            matches = [i for i in items if anio(i) == fila["release_year"] and normalizar(fila["title"]) in nombres(i)]
        # Algunos catálogos usan el título de distribución en inglés de una obra extranjera.
        if not matches and items and fila["id"] not in EQUIVALENCIAS:
            ingles = self.consultar(medio, fila["title"], language="en-US", **{filtro: fila["release_year"]})
            ids = {i["id"] for i in ingles if anio(i) == fila["release_year"] and normalizar(fila["title"]) in nombres(i)}
            matches = [i for i in items if i["id"] in ids and anio(i) == fila["release_year"]]
        return metadatos(matches[0], medio) if len(matches) == 1 else None

    def buscar(self, consulta, catalogo):
        encontrados = {}
        for identificador, item in self.semillas.items():
            if normalizar(consulta) in normalizar(item.get("titulo") or "") and identificador in catalogo.ids:
                encontrados[identificador] = catalogo.obtener(identificador)
        items = self.consultar("multi", consulta)
        alias = {}
        if any(i.get("original_language") not in (None, "en", "es") for i in items):
            ingles = self.consultar("multi", consulta, language="en-US")
            alias = {(i["media_type"], i["id"]): nombres(i) for i in ingles if i.get("media_type") in ("movie", "tv")}
        for item in items:
            medio = item.get("media_type")
            if medio not in ("movie", "tv"):
                continue
            for nombre in sorted(nombres(item) | alias.get((medio, item["id"]), set())):
                for f in catalogo.titulos.get(nombre, []):
                    confirmado = self.semillas.get(f["id"], {}).get("tmdb_id")
                    if tipo(f) == medio and f["release_year"] == anio(item) and confirmado in (None, item["id"]):
                        encontrados[f["id"]] = f
        return list(encontrados.values())
