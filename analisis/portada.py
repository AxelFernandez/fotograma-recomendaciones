"""Genera una muestra de metadatos y carátulas para la portada y la demo sin conexión."""
import json

import httpx
from dotenv import load_dotenv

from app.base import ROOT
from app.catalogo import PORTADA, SELECCION, Catalogo
from app.tmdb import SEMILLAS, TMDB


def ejecutar():
    load_dotenv(ROOT / ".env")
    origen = TMDB()
    fichas = origen.semillas.copy()
    origen.semillas.clear()
    if not origen.activo:
        raise SystemExit("Configurar TMDB_READ_TOKEN o TMDB_API_KEY antes de actualizar la portada.")
    c = Catalogo()
    assets = ROOT / "frontend" / "assets" / "portada"
    assets.mkdir(exist_ok=True)
    seleccion = [PORTADA, *SELECCION, *(f["id"] for f in c.similares(c.obtener(PORTADA)))]
    with origen.http, httpx.Client(timeout=12) as imagenes:
        for id_ in dict.fromkeys(seleccion):
            info = origen.ficha(c.obtener(id_))
            if not info:
                if id_ in [PORTADA, *SELECCION]:
                    raise RuntimeError(f"No se pudo resolver {id_} en TMDB.")
                continue
            for campo in (["poster", "fondo"] if id_ == PORTADA else ["poster"]):
                if not info[campo]:
                    continue
                respuesta = imagenes.get(info[campo])
                respuesta.raise_for_status()
                if not respuesta.headers.get("content-type", "").startswith("image/"):
                    raise ValueError("El CDN no entregó una imagen.")
                nombre = f"{id_}-{campo}.jpg"
                (assets / nombre).write_bytes(respuesta.content)
                info[campo + "_local"] = "/static/assets/portada/" + nombre
            fichas[id_] = info
    SEMILLAS.write_text(json.dumps(fichas, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(fichas)} fichas con metadatos de TMDB.")


if __name__ == "__main__":
    ejecutar()
