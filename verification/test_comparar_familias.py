import unittest

from parser.normalizar import normalizar
from verification.comparar_familias import cargar_familias, corridas, evaluar, metricas, representativas


class ComparacionFamilias(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        observaciones = normalizar()
        cls.filas = [f for familia in cargar_familias() for f in evaluar(familia, observaciones)[0]]

    def test_unidades_t2_y_metricas_b0(self):
        unidades = []
        for familia in cargar_familias():
            primera = corridas(familia)[0]  # r01: las cifras fijadas antes de la réplica
            filas = [f for f in self.filas if f["fila"]["corrida"] == primera and f["tipo"] == "T2"]
            unidades += representativas(filas).values()
        m = metricas(unidades, "B0")
        self.assertEqual((m["n"], m["vp"], m["fp"]), (26, 18, 8))

    def test_ligadas_no_son_unidades(self):
        ligadas = [f for f in self.filas if f["ligada_a"]]
        self.assertTrue(ligadas)
        elegidas = {id(f) for f in representativas(self.filas).values()}
        self.assertFalse(any(id(f) in elegidas for f in ligadas))

    def test_ningun_b1_usa_la_etiqueta(self):
        for fila in self.filas:
            self.assertFalse(any(r.startswith("data/") for r in fila["b1"].evidencia), fila["clave"])


if __name__ == "__main__":
    unittest.main()
