from collections import Counter, defaultdict
from random import choice, sample
import re
from statistics import mean

from fastapi import HTTPException

from .base import leer_catalogo, normalizar
from .modelo import Modelo

PORTADA = "ns341"
TITULO_DE_RELLENO = re.compile(r"(?:clip:\s*)?act\s+\d+\s*[-–]\s*series\s+\d+")


def ficha(fila):
    return {k: fila[k] for k in ("id", "title", "type", "release_year", "plataforma", "score", "listed_in")}


def promedio(filas):
    valores = [f["score"] for f in filas if f["score"] is not None]
    return round(mean(valores), 3) if valores else None


class Catalogo:
    def __init__(self):
        self.filas = list(leer_catalogo())
        self.modelo = Modelo(self.filas)
        self.ids = {}
        self.titulos = defaultdict(list)
        self.actores = defaultdict(list)
        self.directores = defaultdict(list)
        self.meses, self.dias = Counter(), Counter()
        for i, f in enumerate(self.filas):
            self.ids[f["id"]] = i
            self.titulos[normalizar(f["title"])].append(f)
            for nombres, indice in [(f["cast"], self.actores), (f["director"], self.directores)]:
                for nombre in {normalizar(n) for n in nombres}:
                    indice[nombre].append(f)
            if f["date_added"]:
                self.meses[f["mes"]] += 1
                self.dias[f["dia"]] += 1
        destacado = normalizar(self.obtener(PORTADA)["title"])
        self.opciones_explorar = [filas for nombre, filas in self.titulos.items()
                                  if nombre != destacado and not TITULO_DE_RELLENO.fullmatch(nombre)]

    def explorar(self):
        return [choice(filas) for filas in sample(self.opciones_explorar, 8)]

    def obtener(self, identificador):
        if identificador not in self.ids:
            raise HTTPException(404, "No se encontró ese título en el catálogo.")
        return self.filas[self.ids[identificador]]

    def coincidencias(self, consulta, indice, entidad):
        filas = indice.get(normalizar(consulta))
        if not filas:
            raise HTTPException(404, f"No se encontró {entidad} en el catálogo.")
        return filas

    def similares(self, fila):
        return [self.filas[j] for j in self.modelo.recomendar(self.ids[fila["id"]])]

    def buscar(self, consulta):
        exactas, prefijos, otras = [], [], []
        for nombre, filas in self.titulos.items():
            if nombre == consulta:
                exactas.extend(filas)
            elif nombre.startswith(consulta):
                prefijos.extend(filas)
            elif consulta in nombre:
                otras.extend(filas)
        return exactas + prefijos + otras
