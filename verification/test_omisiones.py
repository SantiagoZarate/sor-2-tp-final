import re
import unittest

from parser.normalizar import normalizar
from verification.omisiones import RAIZ, cargar, conteos, evaluar, generar


class Omisiones(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observaciones = normalizar()
        cls.filas = {f["escenario"]: f for f in evaluar(observaciones=cls.observaciones)}

    def test_reportado_se_calcula_de_los_reportes(self):
        esperado = {"S01": True, "S02": False, "S14": True, "S21": False, "S28": True, "S29": True,
                    "S33": False, "S37": False, "S38": True, "S48": True, "S09": None, "S26": None}
        self.assertEqual({e: self.filas[e]["reportado"] for e in esperado}, esperado)

    def test_replicas_coinciden(self):
        self.assertEqual(set(self.filas["S28"]["por_corrida"]),
                         {"2026-11-26-metodos-http-r01", "2026-11-27-metodos-http-r02"})

    def test_sin_omisiones_en_el_laboratorio_actual(self):
        c = conteos(self.filas.values())
        self.assertEqual((c["si", True], c["si", False], c["no", True], c["no", False]), (14, 0, 6, 12))

    def test_una_omision_se_cuenta_y_se_nombra(self):
        falsa = {**cargar()[0], "escenario": "S99", "presente": "si"}
        filas = evaluar([falsa], self.observaciones)
        self.assertIs(filas[0]["reportado"], False)
        self.assertEqual(conteos(filas)["si", False], 1)
        texto = "\n".join(generar(filas))
        self.assertIn("**FN (omisión)**", texto)
        self.assertIn("problema(s) presente(s) sin aviso: S99", texto)

    def test_inventario_contradice_referencia(self):
        inventario = [{**f, "presente": "si"} if f["escenario"] == "S29" else f for f in cargar()]
        with self.assertRaises(ValueError):
            evaluar(inventario, self.observaciones)

    def test_evidencia_existe(self):
        for f in cargar():
            for ruta in f["evidencia"].split(";"):
                self.assertTrue((RAIZ / ruta.strip()).is_file(), ruta)

    def test_enlaces_del_resultado(self):
        texto = "\n".join(generar(list(self.filas.values())))
        for destino in re.findall(r"\]\(\.\./([^)#]+)\)", texto):
            self.assertTrue((RAIZ / destino).exists(), destino)


if __name__ == "__main__":
    unittest.main()
