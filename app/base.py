import csv
import gzip
import json
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROCESADOS = ROOT / "datos" / "procesados"
CATALOGO = PROCESADOS / "catalogo.csv.gz"
LISTAS = ("director", "cast", "country", "listed_in")
ENTEROS = ("release_year", "mes", "dia", "duracion_valor", "votos")
UMBRAL = 100


def normalizar(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", texto.casefold().strip())
                   if not unicodedata.combining(c))


def leer_catalogo():
    with gzip.open(CATALOGO, "rt", encoding="utf-8", newline="") as archivo:
        for fila in csv.DictReader(archivo):
            for campo in LISTAS:
                fila[campo] = json.loads(fila[campo])
            for campo in ENTEROS:
                fila[campo] = int(fila[campo]) if fila[campo] else None
            fila["score"] = float(fila["score"]) if fila["score"] else None
            yield {k: None if v == "" else v for k, v in fila.items()}
