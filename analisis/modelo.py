import json

import numpy as np
from scipy.sparse import save_npz
from sklearn.feature_extraction.text import TfidfVectorizer

from app.base import PROCESADOS, leer_catalogo
from app.modelo import firma


def vectorizar(filas, incluir_generos=True):
    textos = [(f["description"] or "") + (" " + " ".join(f["listed_in"]) if incluir_generos else "")
              for f in filas]
    return TfidfVectorizer(stop_words="english", dtype=np.float32).fit_transform(textos).tocsr()


def preparar():
    filas = list(leer_catalogo())
    matriz = vectorizar(filas)
    save_npz(PROCESADOS / "tfidf.npz", matriz)
    (PROCESADOS / "modelo.json").write_text(json.dumps({"firma": firma(filas), "dimensiones": matriz.shape}) + "\n")
    return matriz.shape


if __name__ == "__main__":
    print(preparar())
