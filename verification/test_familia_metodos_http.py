"""Pruebas de la familia «Métodos HTTP» sobre la evidencia archivada (sin red)."""

import re
import unittest
from collections import Counter
from unittest import mock

import verification.baselines as baselines
from parser.normalizar import RAIZ, normalizar
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR
from verification.familias import metodos_http as familia

CORRIDA = familia.CORRIDA
# B1 solo puede leer o citar los controles HTTP externos archivados.
EXTERNO = re.compile(
    rf"scans/evidencia/{CORRIDA}/S(28|29|30|31)/"
    r"(curl-options|control-(put|delete|move|propfind))\.(comando|stdout|exit)\.txt"
)


def clave(escenario, id_nikto):
    return f"{CORRIDA}·{escenario}·nikto·{id_nikto}"


class FamiliaMetodosHttp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observaciones = normalizar()
        cls.afirmaciones = {a["clave"]: a for a in familia.afirmaciones(cls.observaciones)}
        cls.referencias = familia.referencias()

    def b1(self, escenario, id_nikto):
        return familia.b1(self.afirmaciones[clave(escenario, id_nikto)]["fila"])

    def test_s29_put_descartado_y_refutado(self):
        self.assertEqual(self.referencias[clave("S29", "400001")]["etiqueta"], "DESCARTADO")
        self.assertEqual(self.b1("S29", "400001").estado, REFUTAR)

    def test_s28_put_sustentado_y_confirmado(self):
        self.assertEqual(self.referencias[clave("S28", "400001")]["etiqueta"], "SUSTENTADO")
        self.assertEqual(self.b1("S28", "400001").estado, CONFIRMAR)

    def test_webdav_ligado_al_delete_del_mismo_escenario(self):
        for escenario in ("S30", "S31"):
            afirmacion = self.afirmaciones[clave(escenario, "999977")]
            self.assertEqual(afirmacion["ligada_a"], clave(escenario, "400000"))
            self.assertEqual(afirmacion["unidad"], f"{escenario}·anuncio-allow")
            self.assertEqual(self.referencias[afirmacion["clave"]]["ligada_a"], afirmacion["ligada_a"])
        self.assertEqual(self.referencias[clave("S31", "999977")]["etiqueta"], "DESCARTADO")

    def test_trace_excluido(self):
        excluidas = familia.excluidas(self.observaciones)
        self.assertEqual(Counter(f["escenario"] for f, _ in excluidas if f["id_nikto"] == "000434"),
                         {"S30": 1, "S31": 1})
        self.assertFalse(any(a["fila"]["id_nikto"] == "000434" for a in self.afirmaciones.values()))
        self.assertTrue(all("TRACE" in motivo for f, motivo in excluidas if f["id_nikto"] == "000434"))

    def test_claves_unicas_y_csv_completo(self):
        lista = familia.afirmaciones(self.observaciones)
        self.assertEqual(len(lista), len({a["clave"] for a in lista}))
        self.assertEqual(len(lista), 18)
        self.assertEqual(set(self.referencias), set(self.afirmaciones))
        for k, fila in self.referencias.items():
            with self.subTest(clave=k):
                rutas = fila["evidencia"].split(" ; ")
                self.assertTrue(rutas and all((RAIZ / r).is_file() for r in rutas))

    def test_tipos_grupos_y_unidades(self):
        for afirmacion in self.afirmaciones.values():
            fila = afirmacion["fila"]
            with self.subTest(clave=afirmacion["clave"]):
                self.assertEqual(afirmacion["tipo"], "T1" if fila["id_nikto"] == "999990" else "T2")
                self.assertEqual(afirmacion["grupo"], "nginx" if fila["escenario"] in ("S28", "S29") else "apache")
                mecanismo = "prueba-activa" if fila["id_nikto"] in ("999995", "999994") else "anuncio-allow"
                self.assertEqual(afirmacion["unidad"], f"{fila['escenario']}·{mecanismo}")

    def test_b1_coincide_con_la_referencia(self):
        esperado = {"SUSTENTADO": CONFIRMAR, "DESCARTADO": REFUTAR}
        for k, afirmacion in self.afirmaciones.items():
            with self.subTest(clave=k):
                self.assertEqual(familia.b1(afirmacion["fila"]).estado,
                                 esperado[self.referencias[k]["etiqueta"]])

    def test_b1_solo_usa_controles_externos(self):
        leidos = []
        leer_original = baselines.leer

        def registrar(path):
            leidos.append(path.relative_to(RAIZ).as_posix())
            return leer_original(path)

        with mock.patch.object(baselines, "leer", registrar), mock.patch.object(familia, "leer", registrar):
            decisiones = [familia.b1(a["fila"]) for a in self.afirmaciones.values()]
        self.assertTrue(leidos)
        for ruta in leidos:
            self.assertRegex(ruta, EXTERNO)
        for decision in decisiones:
            self.assertTrue(decision.evidencia)
            for ruta in decision.evidencia:
                self.assertRegex(ruta, EXTERNO)
                self.assertNotRegex(ruta, r"config|apache-|arbol|montajes|archivo-tras|cobertura|acceso")

    def test_b1_relacion_declara_controles_compartidos(self):
        self.assertIn("mismos controles HTTP", familia.B1_RELACION)
        self.assertIn("configuración", familia.B1_RELACION)
        self.assertIn("árbol", familia.B1_RELACION)

    def test_formato_inesperado_nunca_confirma(self):
        fila = self.afirmaciones[clave("S28", "400001")]["fila"]
        leer_original = familia.leer
        for sustituto in ("", "HTTP/1.1 201 Created\r\nServer nginx\r\n\r\n", "basura\n\n",
                          "HTTP/1.1 201 Created\r\n\r\nresto inesperado"):
            def alterar(path, sustituto=sustituto):
                return sustituto if path.name == "control-put.stdout.txt" else leer_original(path)
            with self.subTest(stdout=sustituto), mock.patch.object(familia, "leer", alterar):
                self.assertEqual(familia.b1(fila).estado, REVISAR)

        def salida_fallida(path):
            return "7\n" if path.name == "control-put.exit.txt" else leer_original(path)
        with mock.patch.object(familia, "leer", salida_fallida):
            self.assertEqual(familia.b1(fila).estado, REVISAR)

        with mock.patch.object(familia, "comando", lambda carpeta, prefijo: ["curl", "http://otro/"]):
            self.assertEqual(familia.b1(fila).estado, REVISAR)

    def test_codigo_no_concluyente_y_sin_control(self):
        fila = self.afirmaciones[clave("S28", "400001")]["fila"]
        leer_original = familia.leer

        def error_servidor(path):
            if path.name == "control-put.stdout.txt":
                return "HTTP/1.1 500 Internal Server Error\r\nServer: nginx\r\n\r\n"
            return leer_original(path)
        with mock.patch.object(familia, "leer", error_servidor):
            self.assertEqual(familia.b1(fila).estado, REVISAR)
        self.assertEqual(familia.b1(dict(fila, id_nikto="000434")).estado, REVISAR)
        self.assertEqual(familia.b1(dict(fila, corrida="otra")).estado, REVISAR)


if __name__ == "__main__":
    unittest.main()
