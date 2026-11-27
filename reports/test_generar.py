import re
import unittest

from parser.normalizar import RAIZ, normalizar
from reports.generar import generar

R03 = "2026-11-27-metodos-http-r03"


class GeneradorReportes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.textos = {e: "\n".join(generar(R03, e)) for e in ("S47", "S48")}

    def test_determinista(self):
        self.assertEqual("\n".join(generar(R03, "S47")), self.textos["S47"])

    def test_cubre_cada_observacion(self):
        for escenario, texto in self.textos.items():
            observaciones = [o for o in normalizar() if o["corrida"] == R03 and o["escenario"] == escenario]
            self.assertTrue(observaciones)
            for o in observaciones:
                with self.subTest(escenario=escenario, ubicacion=o["ubicacion"]):
                    self.assertIn(f"`{o['ubicacion']}`", texto)
            self.assertEqual(texto.count("\n## Hallazgo "), len(observaciones))

    def test_trace_excluido_con_motivo(self):
        self.assertIn("No adjudicada", self.textos["S47"])
        self.assertIn("**No se adjudica:** TRACE", self.textos["S47"])

    def test_confianza_separada_de_la_confirmacion(self):
        for texto in self.textos.values():
            self.assertIn("### Confirmación empírica", texto)
            self.assertIn("### Confianza estimada de M1", texto)
            self.assertIn("Estimación estadística, no prueba", texto)
            for bloque in texto.split("### Confirmación empírica")[1:]:
                self.assertNotIn("P(SUSTENTADO)", bloque.split("### Confianza estimada de M1")[0])

    def test_decisiones_de_los_reservados(self):
        s47, s48 = self.textos["S47"], self.textos["S48"]
        self.assertIn("Escenario reservado", s47)
        self.assertRegex(s47, r"\| 2 \| .*'DELETE'.* \| T2 \| CONFIRMAR \| REVISAR \| REFUTAR \(P=0\.19\) \| INDETERMINADO \|")
        self.assertRegex(s48, r"\| 2 \| .*'PUT'.* \| T2 \| CONFIRMAR \| REFUTAR \| REFUTAR \(P=0\.12\) \| DESCARTADO \|")
        self.assertIn("Repetir el control con credenciales autorizadas", s47)
        self.assertIn("Control `DELETE` → **401**", s47)
        self.assertIn("Control `PUT` → **403**", s48)

    def test_enlaces_a_evidencia_existente(self):
        for texto in self.textos.values():
            for ruta in re.findall(r"\]\(\.\./([^)#]+)\)", texto):
                with self.subTest(ruta=ruta):
                    self.assertTrue((RAIZ / ruta).exists(), ruta)

    def test_sin_credenciales(self):
        for texto in self.textos.values():
            self.assertNotRegex(texto.lower(), r"htpasswd -|authorization:|password=")


if __name__ == "__main__":
    unittest.main()
