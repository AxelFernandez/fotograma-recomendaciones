from fastapi import APIRouter, HTTPException, Request

from .base import UMBRAL, normalizar
from .catalogo import promedio

router = APIRouter(tags=["Consultas de la consigna"])
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
DIAS = "lunes martes miércoles jueves viernes sábado domingo".split()


def indice(valor, opciones):
    try:
        return [normalizar(o) for o in opciones].index(normalizar(valor))
    except ValueError:
        raise HTTPException(422, "Valores admitidos: " + ", ".join(opciones)) from None


def por_titulo(request, titulo):
    catalogo = request.app.state.catalogo
    return catalogo.coincidencias(titulo, catalogo.titulos, "el título")


def identidad(f):
    return {"titulo": f["title"], "anio": f["release_year"], "plataforma": f["plataforma"]}


def formatear(score):
    return f"{score:.2f}" if score is not None else "sin valoraciones"


def resultados(filas):
    return {"mensaje": " ".join(f["mensaje"] for f in filas), "resultados": filas}


@router.get("/cantidad_filmaciones_mes/{mes}")
def cantidad_filmaciones_mes(mes: str, request: Request):
    i = indice(mes, MESES)
    n = request.app.state.catalogo.meses[i + 1]
    return {"mensaje": f"{n} cantidad de títulos fueron incorporados al catálogo en el mes de {MESES[i]}.",
            "mes": MESES[i], "cantidad": n}


@router.get("/cantidad_filmaciones_dia/{dia}")
def cantidad_filmaciones_dia(dia: str, request: Request):
    i = indice(dia, DIAS)
    n = request.app.state.catalogo.dias[i]
    return {"mensaje": f"{n} cantidad de títulos fueron incorporados al catálogo en los días {DIAS[i]}.",
            "dia": DIAS[i], "cantidad": n}


@router.get("/score_titulo/{titulo:path}")
def score_titulo(titulo: str, request: Request):
    salida = []
    for f in por_titulo(request, titulo):
        msg = (f"El título {f['title']} (plataforma {f['plataforma']}) fue estrenado en el año "
               f"{f['release_year']} con un score promedio de {formatear(f['score'])}.")
        salida.append({**identidad(f), "mensaje": msg, "score": f["score"]})
    return resultados(salida)


@router.get("/votos_titulo/{titulo:path}")
def votos_titulo(titulo: str, request: Request):
    salida = []
    for f in por_titulo(request, titulo):
        registro = identidad(f)
        if f["votos"] < UMBRAL:
            registro["mensaje"] = f"{f['title']} no alcanza el mínimo de {UMBRAL} valoraciones."
        else:
            registro.update(votos=f["votos"], score=f["score"],
                            mensaje=(f"El título {f['title']} fue estrenado en el año {f['release_year']}. "
                                     f"El mismo cuenta con un total de {f['votos']} valoraciones, "
                                     f"con un promedio de {formatear(f['score'])}."))
        salida.append(registro)
    return resultados(salida)


@router.get("/get_actor/{nombre_actor:path}")
def get_actor(nombre_actor: str, request: Request):
    c = request.app.state.catalogo
    filas = c.coincidencias(nombre_actor, c.actores, "el actor")
    score = promedio(filas)
    return {"mensaje": f"El actor {nombre_actor.strip()} ha participado en {len(filas)} títulos, con un score promedio de {formatear(score)} por título.",
            "actor": nombre_actor.strip(), "cantidad": len(filas), "score": score}


@router.get("/get_director/{nombre_director:path}")
def get_director(nombre_director: str, request: Request):
    c = request.app.state.catalogo
    filas = c.coincidencias(nombre_director, c.directores, "el director")
    score = promedio(filas)
    return {"mensaje": f"El director {nombre_director.strip()} ha dirigido {len(filas)} títulos, con un score promedio de {formatear(score)}.",
            "director": nombre_director.strip(), "cantidad": len(filas), "score": score,
            "titulos": [{**identidad(f), "tipo": f["type"], "duracion": f["duracion_valor"],
                         "unidad": f["duracion_unidad"], "score": f["score"]} for f in filas]}


@router.get("/recomendacion/{titulo:path}")
def recomendacion(titulo: str, request: Request):
    c = request.app.state.catalogo
    return {"mensaje": f"Recomendaciones para {titulo.strip()}.",
            "resultados": [{**identidad(f), "recomendaciones": [s["title"] for s in c.similares(f)]}
                           for f in por_titulo(request, titulo)]}
