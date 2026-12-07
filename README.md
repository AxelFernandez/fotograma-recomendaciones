# Fotograma

Proyecto final de Ingeniería de Datos y Sistema de Recomendación. La aplicación reúne los catálogos históricos de Netflix, Amazon Prime, Hulu y Disney+. Permite buscar una película o serie, consultar su ficha y descubrir cinco títulos con contenido similar. El ranking compara el contenido de las obras del catálogo de la cátedra. TMDB aporta títulos en español, sinopsis y carátulas.

[Abrir Fotograma](https://fotograma-recomendaciones.vercel.app/) · [Probar la API en Swagger](https://fotograma-recomendaciones.vercel.app/docs)

## Etapas y tecnologías

| Etapa | Qué se hizo | Herramientas |
|---|---|---|
| [ETL](notebooks/01_ETL.ipynb) | Unir cuatro catálogos, depurar las valoraciones y calcular votos y promedios por título | Python 3.12, pandas |
| [Análisis exploratorio](notebooks/02_EDA.ipynb) | Medir faltantes por plataforma, estudiar duraciones y votos, y justificar el umbral de 100 votos | Jupyter, pandas, Matplotlib, Seaborn y WordCloud |
| [Recomendación](notebooks/03_recomendacion.ipynb) | Representar tramas y géneros, comparar cuatro métodos y comprobar la recuperación de secuelas | MiniLM, ONNX Runtime, scikit-learn, NumPy y SciPy |
| API y catálogo web | Servir las consultas, la búsqueda y las fichas. Enriquecer los datos con TMDB desde el servidor | FastAPI, Uvicorn, HTTPX, HTML, CSS y JavaScript |
| Pruebas y publicación | Verificar consultas y publicar código, notebooks y demo | unittest, FastAPI TestClient, GitHub y Vercel |

## Ejecutar en local

Se verificó con Python 3.12.13. Desde la raíz del repositorio, en macOS o Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000
```

[Catálogo local](http://127.0.0.1:8000/) · [Swagger y consultas interactivas](http://127.0.0.1:8000/docs).

El repositorio incluye el catálogo comprimido y su índice. Para probar la demo, abrí **Origen**, seleccioná **Ver recomendaciones** y elegí una de las cinco películas. Para probar una traducción fuera de la portada, buscá **Buscando a Nemo**. Con TMDB activo, la aplicación abre la ficha de **Finding Nemo** del catálogo de Disney+.

### Conexión con TMDB

El backend admite `TMDB_READ_TOKEN` (token de lectura) o `TMDB_API_KEY` (clave v3). En una instalación nueva, copiá `.env.example` como `.env`, completá una de las variables y reiniciá el servidor. El servidor lee el secreto y envía a los clientes únicamente los datos de las fichas. Git excluye `.env`.

La búsqueda combina coincidencias locales de texto con candidatos de TMDB y devuelve los títulos presentes en los datos de la cátedra. Para vincular una carátula se comprueban tipo, año y nombre localizado u original. Para obras extranjeras se contrasta también el título de distribución en inglés usando el mismo identificador de TMDB. Los candidatos ambiguos quedan sin imagen. En la portada se verificaron manualmente dos casos, *Arrival* de 2016 y *WALL-E* de 2008. Las diferencias de traducción, de puntuación o entre el año de una temporada y el estreno de una serie pueden dejar títulos sin correspondencia. Los catálogos representan una captura histórica de las plataformas.

La portada conserva una pequeña selección de metadatos e imágenes para la demo. Si falta la credencial, TMDB limita las solicitudes o falla la conexión, funcionan la búsqueda por título del catálogo, las fichas, las consultas estadísticas y el recomendador local. Las traducciones guardadas de la selección siguen disponibles. Para actualizar esa selección con una credencial activa, ejecutá `python -m analisis.portada`. [Documentación de búsqueda de TMDB](https://developer.themoviedb.org/docs/search-and-query-for-details) · [Imágenes y atribución](https://developer.themoviedb.org/docs/faq).

## Organización

| Ruta | Contenido |
|---|---|
| `main.py`, `app/` | FastAPI, consultas, búsqueda, modelo e integración con TMDB |
| `frontend/` | Interfaz, páginas del catálogo, módulos JavaScript y recursos |
| `datos/procesados/` | Catálogo CSV comprimido, matriz TF-IDF y géneros, vectores de sinopsis, firma del catálogo y muestra de TMDB |
| `analisis/` | Transformaciones y construcción reproducible del índice |
| `notebooks/` | Tres notebooks ejecutados con sus tablas, gráficos y conclusiones |
| `tests/` | Pruebas de consultas, títulos homónimos, umbral, recomendaciones y fallas del proveedor |
| `render.yaml` | Configuración de despliegue de un servicio web |

## Reproducir los datos y los notebooks

Los seis archivos de origen están en la [carpeta de la cátedra](https://drive.google.com/drive/folders/1d5cZwd4Fw5cHL_QtWL_9qW5sqZwxsaYe). Extraé los cuatro catálogos y `rating1.rar` con una herramienta compatible con RAR. Descomprimí `rating2.zip`. Los archivos `netflix_titles.csv`, `amazon_prime_titles.csv`, `hulu_titles.csv`, `disney_plus_titles.csv`, `rating1.csv` y `rating2.csv` deben quedar en `datos/originales/`. Los originales quedan fuera del control de versiones.

Con el entorno virtual activo:

```bash
python -m pip install -r requirements-analisis.txt
python -m analisis.etl
python -m analisis.modelo
python -m unittest discover -s tests -v
```

Para reproducir las salidas y los gráficos, ejecutar desde la raíz:

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/01_ETL.ipynb notebooks/02_EDA.ipynb notebooks/03_recomendacion.ipynb
```

El primer notebook regenera el catálogo. El tercero evalúa los índices incluidos en el repositorio. Para reconstruirlos, `python -m analisis.modelo` descarga el codificador público y calcula los vectores en CPU. El servidor carga los índices ya calculados y comprueba la firma de los textos y su orden. Reiniciá Uvicorn después de reconstruirlos.

## ETL y cobertura

| Comprobación | Resultado |
|---|---:|
| Amazon Prime / Netflix / Hulu / Disney+ | 9.668 / 8.807 / 3.073 / 1.450 |
| Registros con clave de plataforma única | 22.998 |
| Valoraciones originales | 2.024.289 |
| Valoraciones sin coincidencia de catálogo | 0 |
| Repeticiones descartadas por usuario y título | 22.612 |
| Valoraciones que alimentan los promedios | 2.001.677 |
| Títulos sin valoraciones | 0 |
| Duraciones recuperadas de la clasificación de Hulu | 292 |

- Se combina el prefijo de plataforma con `show_id` para obtener identificadores como `ds781`. Se conservan títulos homónimos y registros de distintas plataformas.
- Director, elenco, país y géneros se representan como listas. Una lista vacía señala falta de información. Las búsquedas de personas comparan nombres completos normalizados.
- La fecha de incorporación, duración, clasificación por edad y descripción pueden ser nulas. Las consultas por mes o día excluyen fechas desconocidas. El año de estreno procede de `release_year`. Las unidades de duración se conservan como minutos o temporadas. Las anomalías ajenas a la corrección de Hulu permanecen visibles en el EDA.
- Se conserva la valoración más reciente de cada usuario por título. Si hay empate de fecha, prevalece la última fila de origen, leyendo primero rating1 y luego rating2. La cantidad y el promedio se calculan después de depurar. Para un eventual título sin votos, se usarían cantidad cero y promedio nulo.
- La API carga una vez los agregados, los índices de búsqueda y los dos índices de recomendación. Los archivos individuales de valoraciones solo se usan en el análisis.

## Qué mostró el EDA

Se encontraron **28 grupos** de nombres repetidos dentro de una plataforma y **878 nombres** presentes en más de una. La normalización incluye espacios exteriores, mayúsculas y tildes. Un mismo nombre puede corresponder a obras distintas. Se mantienen los registros de relleno del origen.

Amazon Prime carece de fecha de incorporación en 9.513 de sus 9.668 registros. Hulu carece de elenco registrado en sus 3.073 títulos. Estas diferencias condicionan las consultas de calendario, actores y directores. Los gráficos por género y país cuentan una participación por etiqueta.

Cada título recibe entre 54 y 125 votos. La mediana es 87 y el percentil 90 es 99. El endpoint de votos exige **100 valoraciones**, que alcanzan 2.085 títulos (9,1 %). La desviación de los promedios por título es 0,114 frente a 0,115 esperados bajo una referencia aleatoria. Entre usuarios es 0,581 frente a 0,292 esperados. Los promedios describen las valoraciones recibidas, con poca evidencia para ordenar las obras por calidad. El notebook contiene el cálculo, los atípicos de duración y la nube de palabras.

## Modelo de recomendación

El puntaje combina tres señales de contenido. El **65 %** corresponde a la similitud semántica entre las sinopsis de ambas obras, el **20 %** a los géneros temáticos y el **15 %** al TF-IDF de palabras y pares de palabras del título y la sinopsis. Los tres componentes usan el coseno. Por ejemplo, las etiquetas *Suspense* y *Thrillers* se comparan como el mismo género. Términos de distribución como *International TV Shows* se descartan del componente de géneros.

Para la parte semántica se usa un codificador en inglés que genera 384 números por obra. El cálculo se hace una vez, localmente, con una versión fijada del modelo. El codificador usa el título como alternativa cuando falta la sinopsis. En las sinopsis se quitan los paréntesis usados habitualmente para créditos y se atenúan posesivos de nombres de pila frecuentes en el elenco. La API compara el vector de la consulta con los 22.998 vectores ya calculados. Las valoraciones de usuarios alimentan las consultas estadísticas. [Ficha técnica de MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41).

Cada ficha recupera cinco títulos del mismo formato. Se distingue el documental del resto y se usan etiquetas de público y clasificación por edad para evitar cruces evidentes con contenido infantil. Se omiten 34 registros técnicos del catálogo, variantes de idioma identificables de una misma obra y sinopsis idénticas de al menos 40 caracteres. Los registros originales se conservan en el ETL para reproducir las estadísticas.

### Evaluación

Se usaron 200 registros sorteados con semilla 42 y cinco sugerencias por registro. Las proporciones se calculan sobre los mismos 1.000 pares por método. Los conteos de relleno usan los 34 registros técnicos identificados en la revisión.

| Método | Comparten género original | Comparten género temático | Cruces película/serie | Sugerencias de relleno |
|---|---:|---:|---:|---:|
| Azar | 12,0 % | 26,0 % | 426 | 1 |
| Solo descripción | 29,4 % | 46,4 % | 330 | 0 |
| Modelo anterior | 55,8 % | 64,8 % | 235 | 8 |
| Modelo publicado | 72,7 % | 97,6 % | 0 | 0 |

Las etiquetas originales permiten comparar con la consigna. La columna temática agrupa equivalencias, por ejemplo *Drama* y *TV Dramas*. Ambas medidas favorecen a los modelos que incorporan géneros. En una comprobación adicional de nueve películas con secuelas disponibles, el modelo recuperó al menos una de las secuelas de largometraje entre las cinco sugerencias en **9 de 9** casos, frente a 8 de 9 antes. La calidad de la sinopsis de origen condiciona el orden. Una descripción muy corta puede acercar obras de tema amplio. Medir satisfacción requeriría valoraciones de los espectadores sobre las sugerencias. [Notebook con la muestra y los casos](notebooks/03_recomendacion.ipynb).

### Caso de prueba · Dark

El catálogo contiene dos obras con ese nombre. En la versión anterior, la película sugería la serie infantil *Go Go Babies in Car City* por las palabras *Sunny*, *car* y *meet*. La tabla muestra el nuevo orden a partir de la descripción y los géneros de cada ficha. Los años corresponden a los registros históricos. [Consultar ambas listas en la API](https://fotograma-recomendaciones.vercel.app/recomendacion/Dark).

| Puesto | [Serie de Netflix · 2020](https://fotograma-recomendaciones.vercel.app/titulo/ns2328) | [Película de Amazon Prime · 2018](https://fotograma-recomendaciones.vercel.app/titulo/as6094) |
|---:|---|---|
| 1 | The Sinner | War Path |
| 2 | The Victims' Game | A Man Possessed |
| 3 | Three Days of Christmas | Assault on Wall Street |
| 4 | Holiday Secrets | Trying Grace |
| 5 | Invisible City | Grand Isle |

## Consultas verificadas

En los endpoints por título se devuelven todas las coincidencias, con año y plataforma. El promedio de una persona es la media simple de los scores disponibles de los títulos en que figura. Una entidad ausente devuelve 404 y un mes o día inválido devuelve 422. Los siguientes ejemplos contienen respuestas obtenidas mediante HTTP del servicio local.

<details>
<summary>GET /cantidad_filmaciones_mes/enero</summary>

```json
{
  "mensaje": "1025 cantidad de títulos fueron incorporados al catálogo en el mes de enero.",
  "mes": "enero",
  "cantidad": 1025
}
```

</details>

<details>
<summary>GET /cantidad_filmaciones_dia/miércoles</summary>

```json
{
  "mensaje": "1838 cantidad de títulos fueron incorporados al catálogo en los días miércoles.",
  "dia": "miércoles",
  "cantidad": 1838
}
```

</details>

<details>
<summary>GET /score_titulo/Inception</summary>

```json
{
  "mensaje": "El título Inception (plataforma Netflix) fue estrenado en el año 2010 con un score promedio de 3.41.",
  "resultados": [
    {
      "titulo": "Inception",
      "anio": 2010,
      "plataforma": "Netflix",
      "mensaje": "El título Inception (plataforma Netflix) fue estrenado en el año 2010 con un score promedio de 3.41.",
      "score": 3.4065933
    }
  ]
}
```

</details>

<details>
<summary>GET /votos_titulo/Nightbooks</summary>

```json
{
  "mensaje": "El título Nightbooks fue estrenado en el año 2021. El mismo cuenta con un total de 107 valoraciones, con un promedio de 3.65.",
  "resultados": [
    {
      "titulo": "Nightbooks",
      "anio": 2021,
      "plataforma": "Netflix",
      "votos": 107,
      "score": 3.6495328,
      "mensaje": "El título Nightbooks fue estrenado en el año 2021. El mismo cuenta con un total de 107 valoraciones, con un promedio de 3.65."
    }
  ]
}
```

</details>

<details>
<summary>GET /get_actor/Ama Qamata</summary>

```json
{
  "mensaje": "El actor Ama Qamata ha participado en 1 títulos, con un score promedio de 3.58 por título.",
  "actor": "Ama Qamata",
  "cantidad": 1,
  "score": 3.577
}
```

</details>

<details>
<summary>GET /get_director/Kirsten Johnson</summary>

```json
{
  "mensaje": "El director Kirsten Johnson ha dirigido 1 títulos, con un score promedio de 3.73.",
  "director": "Kirsten Johnson",
  "cantidad": 1,
  "score": 3.735,
  "titulos": [
    {
      "titulo": "Dick Johnson Is Dead",
      "anio": 2020,
      "plataforma": "Netflix",
      "tipo": "Movie",
      "duracion": 90,
      "unidad": "minutos",
      "score": 3.7345679
    }
  ]
}
```

</details>

<details>
<summary>GET /recomendacion/Inception</summary>

```json
{
  "mensaje": "Recomendaciones para Inception.",
  "resultados": [
    {
      "titulo": "Inception",
      "anio": 2010,
      "plataforma": "Netflix",
      "recomendaciones": [
        "Total Recall",
        "Legend of the Naga Pearls",
        "The City of Lost Children",
        "He Who Lives In Hidden Lakes",
        "Extracted"
      ]
    }
  ]
}
```

</details>

## Rutas del frontend y publicación

`GET /api/portada` devuelve *Origen* como destacado y los ocho títulos fijos de **Explorar el catálogo**, siempre en el mismo orden y con sus carátulas guardadas en el proyecto.

`GET /api/buscar?q=...&pagina=1` devuelve 12 resultados por página y el total de coincidencias. `GET /api/titulos/{id}` entrega la ficha y los cinco vecinos calculados por el modelo. `GET /api/titulos/{id}/tmdb` resuelve la parte visual de una tarjeta.

Los enlaces abren el JSON completo. Para reproducir el extracto de cada respuesta, ejecutá `curl -fsS 'URL' | jq -c 'FILTRO'` con la dirección del enlace y el filtro de su fila.

| Consulta | Filtro de jq | Resultado |
|---|---|---|
| [Portada](https://fotograma-recomendaciones.vercel.app/api/portada) | `{destacado: .destacado.id, cantidad: (.seleccion \| length)}` | `{"destacado":"ns341","cantidad":8}` |
| [Buscar «Buscando a Nemo», página 1](https://fotograma-recomendaciones.vercel.app/api/buscar?q=Buscando%20a%20Nemo&pagina=1) | `{total, ids: [.resultados[].id]}` | `{"total":2,"ids":["ds890","ds889"]}` |
| [Ficha de Dark de Netflix](https://fotograma-recomendaciones.vercel.app/api/titulos/ns2328) | `{id, recomendaciones: [.recomendaciones[].id]}` | `{"id":"ns2328","recomendaciones":["ns1336","ns2604","ns3177","ns3253","ns1340"]}` |
| [Ficha TMDB de Finding Nemo](https://fotograma-recomendaciones.vercel.app/api/titulos/ds890/tmdb) | `.tmdb \| {tmdb_id, titulo}` | `{"tmdb_id":12,"titulo":"Buscando a Nemo"}` |

La producción se ejecuta en el plan Hobby de Vercel. La [aplicación](https://fotograma-recomendaciones.vercel.app/) y la [documentación de la API](https://fotograma-recomendaciones.vercel.app/docs) son de acceso público. Se verificaron por HTTP los siete endpoints y se probó en navegador la búsqueda de **Buscando a Nemo** con las cinco recomendaciones de su ficha.

El código, los notebooks ejecutados y los datos procesados están en el [repositorio de GitHub](https://github.com/AxelFernandez/fotograma-recomendaciones). La publicación se realizó desde una exportación limpia de `main` con la CLI de Vercel. Las actualizaciones del sitio se despliegan manualmente después de subir los cambios a GitHub:

```bash
vercel deploy --prod --scope axel-fernandezs-projects --project fotograma-recomendaciones
```

El token de lectura de TMDB está configurado como variable sensible del proyecto únicamente en el entorno de producción. El archivo `.vercelignore` excluye los archivos de credenciales, el entorno virtual y los datos originales. Para usar Render como alojamiento alternativo, el repositorio incluye `render.yaml`.
