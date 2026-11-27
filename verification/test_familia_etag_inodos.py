"""Pruebas de la familia «ETag con inodo» sobre la evidencia archivada (sin red ni Docker)."""

import unittest

from parser.normalizar import normalizar
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR
from verification.familias import etag_inodos as familia


class Decodificacion(unittest.TestCase):
    def test_decodifica_como_nikto(self):
        self.assertEqual(familia.decodificar_etag('"19c-fa-661394358222c"'), (412, 250, 1795748431))
        self.assertEqual(familia.decodificar_etag('"2611-102-c9cb66be"'), (9745, 258, 3385550526))
        self.assertIsNone(familia.decodificar_etag('"fa-661394358222c"'))
        self.assertIsNone(familia.decodificar_etag('W/"x-y-z"'))
        self.assertIsNone(familia.decodificar_etag('"1-2-123456789012345"'))

    def test_regla_b1(self):
        lm = "Fri, 27 Nov 2026 03:00:31 GMT"
        self.assertEqual(familia.decidir_b1('"19c-fa-661394358222c"', "250", lm)[0], CONFIRMAR)
        self.assertEqual(familia.decidir_b1('"19c-fb-661394358222c"', "250", lm)[0], REFUTAR)
        self.assertEqual(familia.decidir_b1('"2611-102-c9cb66be"', "258", lm)[0], REFUTAR)
        self.assertEqual(familia.decidir_b1('"fa-661394358222c"', "250", lm)[0], REVISAR)
        self.assertEqual(familia.decidir_b1('"19c-fa-661394358222c"', None, lm)[0], REVISAR)
        self.assertEqual(familia.decidir_b1('"19c-fa-661394358222c"', "250", "ayer")[0], REVISAR)


class CorridaArchivada(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observaciones = normalizar()
        cls.afirmaciones = {a["fila"]["escenario"]: a for a in familia.afirmaciones(cls.observaciones)}

    def test_escenarios_y_claves_unicas(self):
        self.assertEqual(sorted(self.afirmaciones), ["S32", "S34", "S35"])
        claves = [a["clave"] for a in self.afirmaciones.values()]
        self.assertEqual(len(claves), len(set(claves)))
        for escenario, afirmacion in self.afirmaciones.items():
            self.assertEqual(afirmacion["tipo"], "T2")
            self.assertEqual(afirmacion["unidad"], f"{escenario}·etag-3-campos")
            self.assertEqual(afirmacion["grupo"], familia.GRUPOS[escenario])

    def test_s33_sin_afirmaciones(self):
        self.assertNotIn("S33", self.afirmaciones)
        s33 = [f for f, _ in familia.excluidas(self.observaciones) if f["escenario"] == "S33"]
        self.assertTrue(s33)
        self.assertTrue(all(f["id_nikto"] == "013587" for f in s33))

    def test_cabeceras_excluidas_con_motivo(self):
        excluidas = familia.excluidas(self.observaciones)
        self.assertEqual(len(excluidas), 20)
        for fila, motivo in excluidas:
            self.assertEqual(fila["id_nikto"], "013587")
            self.assertEqual(motivo, familia.MOTIVO_CABECERAS)

    def test_s34_descartado_y_b1_refuta_por_mtime_2077(self):
        etiqueta, _, _ = familia.adjudicar(self.afirmaciones["S34"])
        self.assertEqual(etiqueta, "DESCARTADO")
        decision = familia.b1(self.afirmaciones["S34"]["fila"])
        self.assertEqual(decision.estado, REFUTAR)
        self.assertIn("mtime", decision.motivo)
        self.assertIn("2077", self.afirmaciones["S34"]["fila"]["afirmacion"]["valor"])

    def test_s32_y_s35_sustentados(self):
        for escenario in ("S32", "S35"):
            with self.subTest(escenario=escenario):
                self.assertEqual(familia.adjudicar(self.afirmaciones[escenario])[0], "SUSTENTADO")
                self.assertEqual(familia.b1(self.afirmaciones[escenario]["fila"]).estado, CONFIRMAR)

    def test_b1_sin_controles_internos(self):
        prohibidos = ("stat", "apache-", "app-", "cobertura", "acceso", "escenario.txt", "montaje")
        for escenario, afirmacion in self.afirmaciones.items():
            evidencia = familia.b1(afirmacion["fila"]).evidencia
            with self.subTest(escenario=escenario):
                self.assertTrue(evidencia)
                for ruta in evidencia:
                    nombre = ruta.rsplit("/", 1)[-1]
                    self.assertFalse(any(p in nombre for p in prohibidos), ruta)

    def test_csv_coincide_con_adjudicacion(self):
        indice = familia.referencias()
        self.assertEqual(set(indice), {a["clave"] for a in self.afirmaciones.values()})
        for afirmacion in self.afirmaciones.values():
            fila = indice[afirmacion["clave"]]
            self.assertEqual(fila["etiqueta"], familia.adjudicar(afirmacion)[0])
            self.assertEqual(fila["reporte"], afirmacion["fila"]["reporte"])


if __name__ == "__main__":
    unittest.main()
