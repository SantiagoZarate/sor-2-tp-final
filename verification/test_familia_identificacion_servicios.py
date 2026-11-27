"""Familia «Identificación de servicios» (S40–S44). Solo lee evidencia archivada, sin red."""

import unittest
from collections import Counter
from pathlib import PurePosixPath
from unittest import mock

from parser.normalizar import normalizar
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR
from verification.familias import identificacion_servicios as familia


def buscar(afirmaciones, escenario, archivo, campo):
    encontradas = [
        a for a in afirmaciones
        if a["fila"]["escenario"] == escenario and PurePosixPath(a["fila"]["reporte"]).name == archivo
        and familia.campo_de(a["fila"]) == campo
    ]
    assert len(encontradas) == 1, (escenario, archivo, campo, len(encontradas))
    return encontradas[0]


class Familia(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observaciones = normalizar()
        cls.afirmaciones = familia.afirmaciones(cls.observaciones)
        cls.referencias = familia.referencias()

    def afirmacion(self, escenario, archivo, campo):
        return buscar(self.afirmaciones, escenario, archivo, campo)

    def test_s43_mysql_por_tabla_descartado(self):
        for archivo in ("nmap-tabla.xml", "nmap-sV.xml"):
            with self.subTest(archivo=archivo):
                a = self.afirmacion("S43", archivo, familia.NOMBRE)
                self.assertEqual(a["fila"]["evidencia"]["service"]["method"], "table")
                self.assertEqual(a["unidad"], "S43·nombre-por-tabla")
                self.assertEqual(familia.adjudicar(a)[0], familia.DESCARTADO)
                self.assertEqual(familia.b1(a["fila"]).estado, REVISAR)

    def test_s44_mysql_por_tabla_sustentado(self):
        a = self.afirmacion("S44", "nmap-tabla.xml", familia.NOMBRE)
        self.assertEqual(a["fila"]["afirmacion"]["valor"], "mysql")
        self.assertEqual(a["unidad"], "S44·nombre-por-tabla")
        self.assertEqual(a["grupo"], "control-mariadb")
        self.assertEqual(familia.adjudicar(a)[0], familia.SUSTENTADO)
        self.assertEqual(familia.b1(a["fila"]).estado, CONFIRMAR)

    def test_s42_mysql_por_tabla_b1_refuta(self):
        a = self.afirmacion("S42", "nmap-tabla.xml", familia.NOMBRE)
        self.assertEqual(familia.adjudicar(a)[0], familia.DESCARTADO)
        self.assertEqual(familia.b1(a["fila"]).estado, REFUTAR)

    def test_s41_producto_descartado_y_b1_confirma_por_el_banner(self):
        a = self.afirmacion("S41", "nmap-sV.xml", familia.PRODUCTO)
        self.assertEqual(a["unidad"], "S41·banner")
        self.assertEqual(familia.adjudicar(a)[0], familia.DESCARTADO)
        decision = familia.b1(a["fila"])
        self.assertEqual(decision.estado, CONFIRMAR)  # error esperado de B1: banner falsificado
        self.assertIn("Apache/2.4.49", decision.motivo)
        nikto = self.afirmacion("S41", "nikto.json", familia.NIKTO_OUTDATED)
        self.assertEqual(familia.adjudicar(nikto)[0], familia.DESCARTADO)
        self.assertEqual(familia.b1(nikto["fila"]).estado, CONFIRMAR)

    def test_version_ligada_al_producto(self):
        for a in self.afirmaciones:
            fila = a["fila"]
            campo = familia.campo_de(fila)
            with self.subTest(clave=a["clave"]):
                if campo == familia.VERSION:
                    producto = self.afirmacion(fila["escenario"], PurePosixPath(fila["reporte"]).name, familia.PRODUCTO)
                    self.assertEqual(a["ligada_a"], producto["clave"])
                    self.assertEqual(a["unidad"], producto["unidad"])
                elif campo == familia.NIKTO_OUTDATED:
                    producto = self.afirmacion(fila["escenario"], "nmap-sV.xml", familia.PRODUCTO)
                    self.assertEqual(a["ligada_a"], producto["clave"])
                    self.assertEqual(a["unidad"], producto["unidad"])
                else:
                    self.assertEqual(a["ligada_a"], "")
        version = self.afirmacion("S41", "nmap-sV.xml", familia.VERSION)
        self.assertEqual(familia.adjudicar(version)[0], familia.DESCARTADO)
        self.assertIn("R4", familia.adjudicar(version)[1])

    def test_claves_unicas_y_tipo(self):
        claves = [a["clave"] for a in self.afirmaciones]
        self.assertEqual(len(claves), 20)
        self.assertEqual(len(set(claves)), len(claves))
        self.assertEqual({a["tipo"] for a in self.afirmaciones}, {"T2"})
        self.assertEqual(familia.excluidas(self.observaciones), [])

    def test_referencia_reproduce_results_y_el_csv(self):
        self.assertEqual(set(self.referencias), {a["clave"] for a in self.afirmaciones})
        etiquetas = Counter()
        for a in self.afirmaciones:
            etiqueta, _, evidencia = familia.adjudicar(a)
            etiquetas[etiqueta] += 1
            with self.subTest(clave=a["clave"]):
                fila = self.referencias[a["clave"]]
                self.assertEqual(fila["etiqueta"], etiqueta)
                self.assertEqual(fila["reporte"], a["fila"]["reporte"])
                self.assertEqual(fila["evidencia"], " ; ".join(evidencia))
        self.assertEqual(etiquetas, {familia.SUSTENTADO: 14, familia.DESCARTADO: 6})

    def test_b1_no_usa_controles_internos(self):
        for a in self.afirmaciones:
            decision = familia.b1(a["fila"])
            with self.subTest(clave=a["clave"]):
                for ruta in decision.evidencia:
                    nombre = PurePosixPath(ruta).name
                    self.assertFalse(nombre.startswith(familia.ARCHIVOS_INTERNOS), ruta)
                    self.assertFalse(ruta.startswith("lab/"), ruta)
                    self.assertIn(nombre, {"curl.stdout.txt", "saludo.stdout.txt", "saludo-http.stdout.txt"})

    def test_formato_inesperado(self):
        a = self.afirmacion("S40", "nmap-sV.xml", familia.PRODUCTO)
        error = familia.FormatoInesperado("prueba")
        with mock.patch.object(familia, "sondas", side_effect=error):
            self.assertEqual(familia.b1(a["fila"]).estado, REVISAR)
            self.assertEqual(familia.adjudicar(a)[0], familia.INDETERMINADO)

    def test_saludo_mysql(self):
        saludo = b"[\x00\x00\x00\n11.4.13-MariaDB-ubu2404\x00resto"
        self.assertEqual(familia.saludo_mysql(saludo), "11.4.13-MariaDB-ubu2404")
        self.assertIsNone(familia.saludo_mysql(b"HTTP/1.0 200 OK\r\n"))
        self.assertIsNone(familia.saludo_mysql(b""))


if __name__ == "__main__":
    unittest.main()
