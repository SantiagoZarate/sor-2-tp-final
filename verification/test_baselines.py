import unittest
from collections import Counter

from verification.baselines import CONFIRMAR, REFUTAR, REVISAR, decidir_cabecera, decidir_identidad
from verification.comparar import (
    CABECERAS, FRONTAL, IDENTIFICACION, comparar, controles, generar, resultado,
)


class Reglas(unittest.TestCase):
    def test_cabecera_presente_ausente_o_control_no_comparable(self):
        self.assertEqual(decidir_cabecera("x-test", {"x-test": [""]})[0], REFUTAR)
        self.assertEqual(decidir_cabecera("x-test", {"server": ["nginx"]})[0], CONFIRMAR)
        self.assertEqual(decidir_cabecera("x-test", None)[0], REVISAR)

    def test_identidad_con_o_sin_inventario(self):
        self.assertEqual(decidir_identidad("nginx", "nginx")[0], CONFIRMAR)
        self.assertEqual(decidir_identidad("nginx", "Apache httpd")[0], REFUTAR)
        self.assertEqual(decidir_identidad("nginx", None)[0], REVISAR)

    def test_indeterminado_no_es_negativo(self):
        self.assertEqual(resultado(CONFIRMAR, "INDETERMINADO"), "No adjudicable")
        self.assertEqual(resultado(REFUTAR, "INDETERMINADO"), "No adjudicable")
        self.assertEqual(resultado(REVISAR, "DESCARTADO"), "Abstención")


class ComparacionArchivada(unittest.TestCase):
    def test_familias_y_resultados(self):
        filas = list(comparar())
        self.assertEqual(Counter(f[0] for f in filas), {CABECERAS: 15, IDENTIFICACION: 3, FRONTAL: 3})
        for familia, fila, _, b0, b1, ref in filas:
            with self.subTest(familia=familia, escenario=fila["escenario"]):
                self.assertEqual(b0, CONFIRMAR)
                if familia == FRONTAL:
                    self.assertEqual(b1.estado, REVISAR)
                    self.assertEqual(b1.evidencia, (fila["reporte"].replace("nmap.xml", "curl.stdout.txt"),))
                    self.assertIn("Server: Apache/", b1.motivo)
                    self.assertEqual(ref["etiqueta"], "SUSTENTADO" if fila["escenario"] == "S11" else "DESCARTADO")
                else:
                    self.assertEqual(b1.estado, CONFIRMAR)
                    self.assertEqual(ref["etiqueta"], "SUSTENTADO")
                    self.assertTrue(set(b1.evidencia) & set(ref["evidencia"]))

    def test_controles_sin_afirmacion_separados(self):
        filas = list(controles())
        self.assertEqual([f[0] for f in filas], ["S02", "S04", "S06", "S08", "S09", "S09", "S10", "S10"])
        tabla = "\n".join(generar())
        self.assertEqual(tabla.count("| S13:"), 1)
        self.assertIn("| Atribución al frontal | B0 | 1 | 2 | 0 | 0 |", tabla)
        self.assertIn("| Atribución al frontal | B1 | 0 | 0 | 3 | 0 |", tabla)


if __name__ == "__main__":
    unittest.main()
