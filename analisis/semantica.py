"""Calcula una vez los vectores de las obras. La API solo necesita los vectores."""
from collections import Counter
import re

import numpy as np

MODELO = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"


POSESIVO = re.compile(r"\b([A-Z][a-z]+)['’]s\b")


def sinopsis_de_obras(filas):
    # Los nombres de pila frecuentes en el elenco permiten reconocer posesivos como «Sunny's life».
    nombres = Counter(n.split()[0] for f in filas for n in f["cast"] if len(n.split()) >= 2)

    def posesivo(match):
        return "their" if nombres[match[1]] >= 5 else match[0]

    textos = []
    for f in filas:
        sinopsis = re.sub(r"\([^()]*\)", " ", f["description"] or "").strip()
        textos.append(POSESIVO.sub(posesivo, sinopsis))
    return textos


def codificar(textos):
    import onnxruntime as ort
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(hf_hub_download(MODELO, "tokenizer.json", revision=REVISION, token=False))
    tokenizer.enable_truncation(max_length=256)
    tokenizer.enable_padding()
    opciones = ort.SessionOptions()
    opciones.intra_op_num_threads = 4
    opciones.inter_op_num_threads = 1
    sesion = ort.InferenceSession(hf_hub_download(MODELO, "onnx/model.onnx", revision=REVISION, token=False),
                                  opciones, providers=["CPUExecutionProvider"])
    orden = sorted(range(len(textos)), key=lambda i: len(textos[i]))
    salida = np.empty((len(textos), 384), dtype=np.float16)
    for inicio in range(0, len(orden), 32):
        ids = orden[inicio:inicio + 32]
        tokens = tokenizer.encode_batch([textos[i] for i in ids])
        mascara = np.asarray([t.attention_mask for t in tokens], dtype=np.int64)
        entrada = {"input_ids": np.asarray([t.ids for t in tokens], dtype=np.int64),
                   "attention_mask": mascara, "token_type_ids": np.zeros_like(mascara)}
        estados = sesion.run(None, entrada)[0]
        # Promedio de los tokens válidos, seguido de normalización L2 (model card).
        vectores = np.einsum("bld,bl->bd", estados, mascara.astype(np.float32))
        vectores /= mascara.sum(axis=1, keepdims=True)
        vectores /= np.linalg.norm(vectores, axis=1, keepdims=True).clip(min=1e-12)
        salida[ids] = vectores
        if inicio % 4096 == 0 and inicio:
            print(f"Sinopsis procesadas: {inicio}/{len(textos)}", flush=True)
    return salida
