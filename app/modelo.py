import hashlib
import json
import re

import numpy as np
from scipy.sparse import load_npz

from .base import PROCESADOS, normalizar
from .generos import generos_tematicos

VERSION = 2
PESO_SINOPSIS = 0.65
PESO_GENEROS = 0.20
PESO_PALABRAS = 0.15
TITULO_DE_RELLENO = re.compile(
    r"(?:clip:\s*)?act\s+\d+\s*(?:[-–]\s*)?(?:series|title)\s+.+"
    r"|(?:series|title)\s+(?:before 1c onboarding|post onboarding)\s*[-–]?\s*\d+"
)
VERSION_IDIOMA = re.compile(
    r"\s*\((?:(?:in |original )?(?:spanish|english)(?: (?:audio|version|dub|dubbed|subtitled|language))?"
    r"|(?:en )?espanol|dubbed)\)$|\s+en espanol$"
)


def firma(filas):
    huella = hashlib.sha256()
    for f in filas:
        contenido = [f["id"], f["title"], f["description"], f["listed_in"], f["cast"]]
        huella.update(json.dumps(contenido, ensure_ascii=False).encode() + b"\n")
    return huella.hexdigest()


def mejores(similitud, nombres, posicion, *, excluir, candidatos=None, sinopsis=None, limite=5):
    indices = np.arange(len(nombres)) if candidatos is None else np.flatnonzero(candidatos)
    vistos = {nombres[posicion], *excluir}
    tramas = {sinopsis[posicion]} if sinopsis else set()
    resultado = []
    for i in indices[np.argsort(-similitud[indices], kind="stable")]:
        if nombres[i] in vistos:
            continue
        if sinopsis and sinopsis[i] and sinopsis[i] in tramas:
            continue
        vistos.add(nombres[i])
        if sinopsis:
            tramas.add(sinopsis[i])
        resultado.append(int(i))
        if len(resultado) == limite:
            break
    return resultado


def vecinos(matriz, nombres, posicion, limite=5, *, excluir):
    similitud = (matriz @ matriz[posicion].T).toarray().ravel()
    return mejores(similitud, nombres, posicion, excluir=excluir, limite=limite)


class Modelo:
    def __init__(self, filas):
        self.matriz = load_npz(PROCESADOS / "tfidf.npz")
        self.semantica = np.load(PROCESADOS / "sinopsis.npy", allow_pickle=False).astype(np.float32)
        self.semantica /= np.linalg.norm(self.semantica, axis=1, keepdims=True).clip(min=1e-12)
        meta = json.loads((PROCESADOS / "modelo.json").read_text())
        if (meta.get("version") != VERSION or meta["firma"] != firma(filas)
                or self.matriz.shape != tuple(meta["dimensiones"]) or self.matriz.shape[0] != len(filas)
                or self.semantica.shape != (len(filas), 384)):
            raise ValueError("El índice y el catálogo difieren. Ejecutar python -m analisis.modelo.")
        self.nombres = [normalizar(f["title"]) for f in filas]
        self.obras = [VERSION_IDIOMA.sub("", n) for n in self.nombres]
        self.sinopsis = [normalizar(f["description"]) if len(f["description"] or "") >= 40 else None
                         for f in filas]
        self.nombres_de_relleno = frozenset(n for n in self.nombres if TITULO_DE_RELLENO.fullmatch(n))
        generos = [generos_tematicos(f["listed_in"]) for f in filas]
        self.tipo = np.array([f["type"] for f in filas])
        self.documental = np.array(["documentary" in g for g in generos])
        self.infantil = np.array(["kids" in g for g in generos])
        apta_para_ninos = np.array([f["clasificacion"] in {"G", "TV-G", "TV-Y", "TV-Y7", "TV-Y7-FV", "7+"}
                                    for f in filas])
        self.publico_familiar = apta_para_ninos | np.array([bool(g & {"kids", "family"}) for g in generos])
        self.admite_infantil = self.publico_familiar | np.array([bool(g & {"animation", "anime"}) for g in generos])
        self.adultos = np.array([f["clasificacion"] in {"R", "TV-MA", "NC-17", "18+", "AGES_18_"} for f in filas])

    def recomendar(self, posicion):
        compatibles = (self.tipo == self.tipo[posicion]) & (self.documental == self.documental[posicion])
        if not self.admite_infantil[posicion] or self.adultos[posicion]:
            compatibles &= ~self.infantil
        if self.publico_familiar[posicion] and not self.adultos[posicion]:
            compatibles &= ~self.adultos
        puntajes = (self.matriz @ self.matriz[posicion].T).toarray().ravel()
        puntajes += PESO_SINOPSIS * (self.semantica @ self.semantica[posicion])
        return mejores(puntajes, self.obras, posicion, excluir=self.nombres_de_relleno,
                       candidatos=compatibles, sinopsis=self.sinopsis)
