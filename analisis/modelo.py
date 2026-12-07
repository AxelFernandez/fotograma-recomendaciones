import json

import numpy as np
from scipy.sparse import hstack, save_npz
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.preprocessing import MultiLabelBinarizer, normalize

from app.base import PROCESADOS, leer_catalogo
from app.generos import generos_tematicos
from app.modelo import PESO_GENEROS, PESO_PALABRAS, VERSION, firma
from .semantica import REVISION, codificar, sinopsis_de_obras

# Los créditos promocionales de las sinopsis pueden coincidir sin compartir trama.
PALABRAS_VACIAS = sorted(ENGLISH_STOP_WORDS | {
    "academy", "award", "awards", "nominee", "nominated", "oscar", "winner", "winning",
})


def vectorizar(filas, incluir_generos=True):
    """Versión inicial, para reproducir las comparaciones del notebook."""
    textos = [(f["description"] or "") + (" " + " ".join(f["listed_in"]) if incluir_generos else "")
              for f in filas]
    return TfidfVectorizer(stop_words="english", dtype=np.float32).fit_transform(textos).tocsr()


def indice_tematico(filas, sinopsis):
    textos = [f'{f["title"]}. {s}' for f, s in zip(filas, sinopsis)]
    palabras = TfidfVectorizer(stop_words=PALABRAS_VACIAS, min_df=2, ngram_range=(1, 2),
                               sublinear_tf=True, dtype=np.float32).fit_transform(textos)
    etiquetas = MultiLabelBinarizer(sparse_output=True).fit_transform(
        [generos_tematicos(f["listed_in"]) for f in filas])
    generos = normalize(etiquetas.astype(np.float32))
    # Cada peso lleva raíz porque se aplica a los dos vectores del producto escalar.
    bloques = [palabras * np.float32(np.sqrt(PESO_PALABRAS)), generos * np.float32(np.sqrt(PESO_GENEROS))]
    return hstack(bloques, format="csr")


def preparar():
    filas = list(leer_catalogo())
    sinopsis = sinopsis_de_obras(filas)
    matriz = indice_tematico(filas, sinopsis)
    semantica = codificar([s or f["title"] for f, s in zip(filas, sinopsis)])
    np.save(PROCESADOS / "sinopsis.npy", semantica, allow_pickle=False)
    save_npz(PROCESADOS / "tfidf.npz", matriz)
    meta = {"version": VERSION, "revision_minilm": REVISION, "firma": firma(filas), "dimensiones": matriz.shape}
    (PROCESADOS / "modelo.json").write_text(json.dumps(meta) + "\n")
    return matriz.shape


if __name__ == "__main__":
    print(preparar())
