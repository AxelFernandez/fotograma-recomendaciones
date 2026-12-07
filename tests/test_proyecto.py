import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from app.base import normalizar
from app.tmdb import TMDB
from main import app


class Consultas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cliente = TestClient(app).__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.cliente.__exit__(None, None, None)

    def test_portada_conserva_la_seleccion_original_en_orden(self):
        esperados = ["hs763", "ds700", "ns8415", "hs391", "ns7508", "ds1378", "ns42", "ds1402"]
        for _ in range(2):
            respuesta = self.cliente.get("/api/portada")
            self.assertEqual(respuesta.status_code, 200)
            datos = respuesta.json()
            self.assertEqual(datos["destacado"]["id"], "ns341")
            self.assertEqual([f["id"] for f in datos["seleccion"]], esperados)
            self.assertTrue(all(f["tmdb"]["poster_local"] for f in datos["seleccion"]))

    def test_fechas(self):
        filas = app.state.catalogo.filas
        for ruta, campo, numero in [("cantidad_filmaciones_mes/%20ENERO%20", "mes", 1),
                                     ("cantidad_filmaciones_dia/MIERCOLES", "dia", 2)]:
            respuesta = self.cliente.get("/" + ruta)
            self.assertEqual(respuesta.json()["cantidad"], sum(f[campo] == numero for f in filas))
        self.assertEqual(self.cliente.get("/cantidad_filmaciones_dia/14").status_code, 422)

    def test_homonimos_y_umbral(self):
        filas = self.cliente.get("/score_titulo/The Social Network").json()["resultados"]
        self.assertEqual({f["plataforma"] for f in filas}, {"Netflix", "Amazon Prime"})
        insuficiente = self.cliente.get("/votos_titulo/Inception").json()["resultados"][0]
        self.assertNotIn("score", insuficiente)
        self.assertNotIn("votos", insuficiente)
        suficiente = self.cliente.get("/votos_titulo/Nightbooks").json()["resultados"][0]
        self.assertEqual(suficiente["votos"], 107)

    def test_personas_y_ausentes(self):
        f = app.state.catalogo.obtener("ds1")
        for director in f["director"]:
            r = self.cliente.get("/get_director/" + director).json()
            self.assertIn(f["title"], [x["titulo"] for x in r["titulos"]])
        self.assertEqual(self.cliente.get("/get_actor/Tom Hanks").status_code, 200)
        for ruta in ["get_actor/Tom Han", "get_director/inexistente000", "recomendacion/inexistente000", "score_titulo/inexistente000"]:
            self.assertEqual(self.cliente.get("/" + ruta).status_code, 404)

    def test_recomendaciones_por_obra(self):
        r = self.cliente.get("/recomendacion/Dark").json()["resultados"]
        ids = {("Netflix", 2020): "ns2328", ("Amazon Prime", 2018): "as6094"}
        self.assertCountEqual([(f["plataforma"], f["anio"]) for f in r], ids.keys())
        for f in r:
            identificador = ids[f["plataforma"], f["anio"]]
            with self.subTest(id=identificador), patch.object(app.state.tmdb, "activo", False):
                originales = f["recomendaciones"]
                nombres = [normalizar(t) for t in originales]
                self.assertEqual(len(nombres), 5)
                self.assertEqual(len(set(nombres)), 5)
                self.assertNotIn("dark", nombres)
                for nombre in nombres:
                    self.assertNotRegex(nombre, r"^(clip:\s*)?act\s+\d+\s*[-–]\s*series\s+\d+$")
                ficha = self.cliente.get("/api/titulos/" + identificador).json()
                self.assertEqual([t["title"] for t in ficha["recomendaciones"]], originales)
        self.assertNotEqual(r[0]["recomendaciones"], r[1]["recomendaciones"])

    def test_busqueda_sin_red(self):
        with patch.object(app.state.tmdb, "activo", False):
            r = self.cliente.get("/api/buscar", params={"q": "Origen"}).json()
            self.assertIn("ns341", [t["id"] for t in r["resultados"]])
            local = self.cliente.get("/api/buscar", params={"q": "Inception"}).json()
            self.assertEqual(local["resultados"][0]["id"], "ns341")
            self.assertIsNone(self.cliente.get("/api/titulos/ds890/tmdb").json()["tmdb"])

    def test_el_ranking_respeta_formato_y_omite_copias_y_registros_de_prueba(self):
        catalogo = app.state.catalogo
        for origen, excluidos in {
            "as6094": {"as2323", "ns1182"},  # Dark y las dos series que coincidían por vocabulario
            "ds700": {"ds701", "as9463"},   # Coco, su doblaje y un clip de prueba
            "ds1378": {"as6419"},           # Toy Story y un registro de onboarding
            "hs763": {"hs2072"},            # La llegada y Empire
        }.items():
            with self.subTest(origen=origen):
                fila = catalogo.obtener(origen)
                similares = catalogo.similares(fila)
                self.assertEqual(len(similares), 5)
                self.assertTrue(all(f["type"] == fila["type"] for f in similares))
                self.assertTrue(excluidos.isdisjoint(f["id"] for f in similares))
        self.assertIn("clip: act 5 - title 5", catalogo.modelo.nombres_de_relleno)
        self.assertIn("series before 1c onboarding - 2", catalogo.modelo.nombres_de_relleno)
        self.assertNotIn("dummy", catalogo.modelo.nombres_de_relleno)

    def test_recupera_peliculas_de_la_misma_saga(self):
        catalogo = app.state.catalogo
        for origen, secuelas in [("ns8415", {"ns8416", "ns8417"}), ("ds1378", {"ds1379", "ds1380", "ds627"})]:
            with self.subTest(origen=origen):
                sugeridos = catalogo.similares(catalogo.obtener(origen))
                self.assertTrue(secuelas.intersection(f["id"] for f in sugeridos))


class Proveedor(unittest.TestCase):
    def test_traduccion_por_identificador(self):
        fila = {"id": "fuera-de-portada", "title": "Lucid Dream", "type": "Movie", "release_year": 2017}
        base = {"id": 17, "original_title": "루시드 드림", "release_date": "2017-02-22"}
        castellano = {**base, "title": "Sueño lúcido"}
        ingles = {**base, "title": "Lucid Dream"}
        cliente = TMDB()
        self.addCleanup(cliente.http.close)
        with patch.object(cliente, "consultar", side_effect=[[castellano], [ingles]]):
            self.assertEqual(cliente.ficha(fila)["titulo"], "Sueño lúcido")
        with patch.object(cliente, "consultar", side_effect=[[castellano], [{**ingles, "id": 18}]]):
            self.assertIsNone(cliente.ficha(fila))

    def test_caida_y_homonimo(self):
        fila = {"id":"prueba", "title":"Test", "type":"Movie", "release_year":2010}
        cliente = TMDB()
        cliente.http.close()
        cliente.activo = True
        with httpx.Client(base_url="https://api.themoviedb.org/3/",
                          transport=httpx.MockTransport(lambda req: httpx.Response(429))) as simulado:
            cliente.http = simulado
            self.assertIsNone(cliente.ficha(fila))
            self.assertGreater(cliente.pausa, 0)
        posibles = [{"id": 1, "title": "Test", "release_date": "2010-02-01"},
                    {"id": 2, "title": "Test", "release_date": "2010-09-02"}]
        with patch.object(cliente, "consultar", return_value=posibles):
            self.assertIsNone(cliente.ficha(fila))


if __name__ == "__main__":
    unittest.main()
