import unittest

from parser.normalizar import normalizar
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR
from verification.comparar_familias import (cargar_familias, corridas, de_desarrollo, evaluar, generar,
                                           matriz_errores, metricas, representativas, reservadas)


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

    def test_matriz_coincide_con_metricas(self):
        unidades = list(representativas([f for f in self.filas if f["tipo"] == "T2"]).values())
        for metodo in ("B0", "B1"):
            c, m = matriz_errores(unidades, metodo), metricas(unidades, metodo)
            self.assertEqual(sum(c.values()), m["n"])
            self.assertEqual(c["SUSTENTADO", CONFIRMAR], m["vp"])
            self.assertEqual(c["DESCARTADO", CONFIRMAR], m["fp"])
            self.assertEqual(c["SUSTENTADO", REFUTAR] + c["SUSTENTADO", REVISAR], m["fn"])
            self.assertEqual(c["DESCARTADO", REFUTAR], m["vn"])
            self.assertEqual(c["SUSTENTADO", REVISAR] + c["DESCARTADO", REVISAR], m["abstencion"])

    def test_ligadas_no_son_unidades(self):
        ligadas = [f for f in self.filas if f["ligada_a"]]
        self.assertTrue(ligadas)
        elegidas = {id(f) for f in representativas(self.filas).values()}
        self.assertFalse(any(id(f) in elegidas for f in ligadas))

    def test_reservadas_fuera_del_desarrollo(self):
        for familia in cargar_familias():
            filas = evaluar(familia, normalizar())[0]
            self.assertFalse([f for f in de_desarrollo(familia, filas) if f["fila"]["corrida"] in reservadas(familia)])
        todas = {c for familia in cargar_familias() for c in reservadas(familia)}
        self.assertEqual(todas, {"2026-11-27-metodos-http-r03"})

    def test_indeterminado_b0_confirma_y_b1_se_abstiene(self):
        indeterminadas = [f for f in self.filas if f["ref"]["etiqueta"] == "INDETERMINADO"]
        self.assertTrue(indeterminadas)
        self.assertTrue(all(f["b0"] == CONFIRMAR and f["b1"].estado == REVISAR for f in indeterminadas))
        texto = "\n".join(generar())
        self.assertIn("## Escenarios reservados", texto)
        self.assertIn("## Afirmaciones INDETERMINADO", texto)

    def test_ningun_b1_usa_la_etiqueta(self):
        for fila in self.filas:
            self.assertFalse(any(r.startswith("data/") for r in fila["b1"].evidencia), fila["clave"])


if __name__ == "__main__":
    unittest.main()
