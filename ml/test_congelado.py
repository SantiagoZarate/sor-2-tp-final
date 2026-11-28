import unittest

from ml.congelado import RUTA, VARIANTE, cargar, congelar, decidir, probabilidad
from ml.dataset import construir
from ml.m1 import VARIANTES, matriz, modelo, objetivo
from ml.rasgos import COLUMNAS


class M1Congelado(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.filas = construir()
        cls.congelado = cargar()
        cls.columnas = VARIANTES[VARIANTE]
        cls.clasificador = modelo().fit(matriz(cls.filas, cls.columnas), objetivo(cls.filas))

    def test_columnas_en_orden(self):
        self.assertEqual(tuple(self.congelado["coeficientes"]), COLUMNAS)

    def test_reproduce_predict_proba(self):
        """El JSON da las mismas probabilidades y decisiones que LogisticRegression."""
        esperadas = self.clasificador.predict_proba(matriz(self.filas, self.columnas))[:, 1]
        for f, esperada in zip(self.filas, esperadas):
            with self.subTest(unidad=f["unidad"]):
                self.assertAlmostEqual(probabilidad(self.congelado, f), esperada, places=12)
        decisiones = self.clasificador.predict(matriz(self.filas, self.columnas))
        self.assertEqual([decidir(self.congelado, f) == "CONFIRMAR" for f in self.filas],
                         [bool(d) for d in decisiones])

    def test_reproduce_vectores_sinteticos(self):
        """También fuera de los vectores de entrenamiento: todo en 0, todo en 1 y uno por rasgo."""
        vectores = [dict.fromkeys(self.columnas, 0), dict.fromkeys(self.columnas, 1)]
        vectores += [{**dict.fromkeys(self.columnas, 0), c: 1} for c in self.columnas]
        esperadas = self.clasificador.predict_proba(matriz(vectores, self.columnas))[:, 1]
        for v, esperada in zip(vectores, esperadas):
            self.assertAlmostEqual(probabilidad(self.congelado, v), esperada, places=12)

    def test_archivo_al_dia(self):
        """El JSON guardado coincide con reentrenar sobre el dataset actual (30 unidades, sin reservados)."""
        nuevo = congelar(self.filas)
        self.assertEqual(self.congelado["entrenamiento"], nuevo["entrenamiento"])
        self.assertEqual(self.congelado["entrenamiento"]["unidades"], 30)
        self.assertAlmostEqual(self.congelado["intercepto"], nuevo["intercepto"], places=9)
        for c, coef in nuevo["coeficientes"].items():
            self.assertAlmostEqual(self.congelado["coeficientes"][c], coef, places=9, msg=c)

    def test_ruta(self):
        self.assertTrue(RUTA.is_file())


if __name__ == "__main__":
    unittest.main()
