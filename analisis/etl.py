"""Transformaciones de las seis fuentes. Ejecutar con python -m analisis.etl."""
import json
import tempfile
from pathlib import Path

import pandas as pd

from app.base import CATALOGO, LISTAS, PROCESADOS, ROOT

ORIGEN = ROOT / "datos" / "originales"
FUENTES = {
    "netflix": ("Netflix", "n", 8807),
    "amazon_prime": ("Amazon Prime", "a", 9668),
    "hulu": ("Hulu", "h", 3073),
    "disney_plus": ("Disney+", "d", 1450),
}
PATRON = r"(\d+) (min|Seasons?)"


def separar(valor):
    return [parte.strip() for parte in valor.split(",") if parte.strip()] if pd.notna(valor) else []


def catalogos():
    tablas = []
    correcciones = {}
    for nombre, (plataforma, prefijo, esperado) in FUENTES.items():
        df = pd.read_csv(ORIGEN / f"{nombre}_titles.csv", keep_default_na=False, na_values=[""])
        if len(df) != esperado or not df.show_id.str.fullmatch(r"s\d+").all():
            raise ValueError(f"Revisar filas e identificadores en {plataforma}")
        df["id"] = prefijo + df.pop("show_id")
        df["plataforma"] = plataforma
        df = df.rename(columns={"rating": "clasificacion"})
        # Solo Hulu se corrige según la consigna. Otras anomalías se describen en el EDA.
        if nombre == "hulu":
            mover = df.duration.isna() & df.clasificacion.str.fullmatch(PATRON, na=False)
            correcciones[plataforma] = int(mover.sum())
            df.loc[mover, "duration"] = df.loc[mover, "clasificacion"]
            df.loc[mover, "clasificacion"] = None
        duracion = df.pop("duration").str.extract(PATRON)
        df["duracion_valor"] = duracion[0].astype("Int64")
        df["duracion_unidad"] = duracion[1].map({"min": "minutos", "Season": "temporadas", "Seasons": "temporadas"})
        fechas = pd.to_datetime(df.date_added.str.strip(), format="%B %d, %Y")
        df["date_added"] = fechas.dt.strftime("%Y-%m-%d")
        df["mes"] = fechas.dt.month.astype("Int64")
        df["dia"] = fechas.dt.day_of_week.astype("Int64")
        for columna in LISTAS:
            df[columna] = df[columna].map(separar)
        tablas.append(df)
    catalogo = pd.concat(tablas, ignore_index=True)
    if catalogo.id.duplicated().any():
        raise ValueError("Clave de plataforma repetida")
    return catalogo, correcciones


def valoraciones(ids):
    partes = [pd.read_csv(ORIGEN / f"rating{i}.csv",
                          dtype={"userId": "int32", "rating": "float32", "timestamp": "int64"})
              for i in (1, 2)]
    votos = pd.concat(partes, ignore_index=True)
    huerfanos = int((~votos.movieId.isin(ids)).sum())
    if [len(p) for p in partes] != [524289, 1500000] or huerfanos:
        raise ValueError(f"Revisar volumen y correspondencia de valoraciones ({huerfanos} huérfanas)")
    if votos.isna().any().any() or not votos.rating.between(.5, 5).all():
        raise ValueError("Hay valoraciones incompletas o fuera de escala")
    # El orden estable conserva la última fila de origen cuando coincide el timestamp.
    limpias = votos.sort_values("timestamp", kind="stable").drop_duplicates(["userId", "movieId"], keep="last")
    resumen = {"filas_originales": len(votos), "huerfanas": huerfanos, "filas_limpias": len(limpias),
               "repetidas_descartadas": len(votos) - len(limpias)}
    return limpias, resumen


def ejecutar():
    catalogo, correcciones = catalogos()
    votos, resumen = valoraciones(catalogo.id)
    agregado = votos.groupby("movieId").rating.agg(votos="size", score="mean")
    catalogo = catalogo.join(agregado, on="id")
    catalogo["votos"] = catalogo.votos.fillna(0).astype(int)
    resumen.update(titulos=len(catalogo), sin_votos=int(catalogo.score.isna().sum()), duraciones_corregidas=correcciones)
    for campo in LISTAS:
        catalogo[campo] = catalogo[campo].map(lambda x: json.dumps(x, ensure_ascii=False))
    PROCESADOS.mkdir(parents=True, exist_ok=True)
    # Publicar solo después de completar las validaciones y la escritura.
    with tempfile.NamedTemporaryFile(dir=PROCESADOS, suffix=".gz", delete=False) as temp:
        destino = Path(temp.name)
    try:
        catalogo.to_csv(destino, index=False, compression={"method": "gzip", "mtime": 0})
        destino.replace(CATALOGO)
    finally:
        destino.unlink(missing_ok=True)
    return resumen


if __name__ == "__main__":
    print(json.dumps(ejecutar(), ensure_ascii=False, indent=2))
