"""Equivalencias entre las etiquetas de los cuatro catálogos históricos."""

from .base import normalizar

# Las etiquetas de distribución, idioma y formato aportan poco sobre la trama.
GENERICAS = {
    "movies", "series", "tv shows", "international", "international movies",
    "international tv shows", "british tv shows", "korean tv shows",
    "spanish-language tv shows", "independent movies", "special interest",
    "arts", "entertainment", "and culture",
}

EQUIVALENCIAS = {
    "action & adventure": ("action", "adventure"),
    "action-adventure": ("action", "adventure"),
    "sci-fi & fantasy": ("science fiction", "fantasy"),
    "dramas": ("drama",), "comedies": ("comedy",), "sitcom": ("comedy",),
    "romantic movies": ("romance",), "romantic tv shows": ("romance",),
    "romantic comedy": ("romance", "comedy"),
    "thrillers": ("thriller",), "suspense": ("thriller",),
    "mysteries": ("mystery",), "crime tv shows": ("crime",),
    "docuseries": ("documentary",), "documentaries": ("documentary",),
    "kids' tv": ("kids",), "children & family movies": ("kids", "family"),
    "anime series": ("anime",), "anime features": ("anime",),
    "cartoons": ("animation",),
    "unscripted": ("reality",), "reality tv": ("reality",),
    "music & musicals": ("music", "musical"), "music videos and concerts": ("music",),
    "historical": ("history",), "lgbtq+": ("lgbtq",), "lgbtq movies": ("lgbtq",),
    "stand up": ("stand-up comedy",), "teen tv shows": ("teen",),
    "sports movies": ("sports",), "young adult audience": ("teen",),
    "horror movies": ("horror",),
}


def generos_tematicos(etiquetas):
    generos = set()
    for etiqueta in etiquetas:
        nombre = normalizar(etiqueta)
        if nombre not in GENERICAS:
            nombre = nombre.removeprefix("tv ")
            generos.update(EQUIVALENCIAS.get(nombre, (nombre,)))
    return generos
