import hashlib
import json

import numpy as np
from scipy.sparse import load_npz

from .base import PROCESADOS, normalizar


def firma(filas):
    huella = hashlib.sha256()
    for f in filas:
        contenido = [f["id"], f["title"], f["description"], f["listed_in"]]
        huella.update(json.dumps(contenido, ensure_ascii=False).encode() + b"\n")
    return huella.hexdigest()


def vecinos(matriz, nombres, posicion, limite=5):
    similitud = (matriz @ matriz[posicion].T).toarray().ravel()
    vistos = {nombres[posicion]}
    resultado = []
    for i in np.argsort(-similitud, kind="stable"):
        if nombres[i] in vistos:
            continue
        vistos.add(nombres[i])
        resultado.append(int(i))
        if len(resultado) == limite:
            break
    return resultado


class Modelo:
    def __init__(self, filas):
        self.matriz = load_npz(PROCESADOS / "tfidf.npz")
        self.nombres = [normalizar(f["title"]) for f in filas]
        meta = json.loads((PROCESADOS / "modelo.json").read_text())
        if meta["firma"] != firma(filas) or self.matriz.shape[0] != len(filas):
            raise ValueError("El índice y el catálogo difieren. Ejecutar python -m analisis.modelo.")

    def recomendar(self, posicion):
        return vecinos(self.matriz, self.nombres, posicion)
