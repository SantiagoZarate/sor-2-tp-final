"""Pruebas de la familia «ETag con inodo» sobre la evidencia archivada (sin red ni Docker)."""

import unittest

from parser.normalizar import RAIZ, normalizar
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR
from verification.familias import etag_inodos as familia

R01, R02 = familia.CORRIDAS


class Decodificacion(unittest.TestCase):
    def test_decodifica_como_nikto(self):
        self.assertEqual(familia.decodificar_etag('"19c-fa-661394358222c"'), (412, 250, 1795748431))
        self.assertEqual(familia.decodificar_etag('"2611-102-c9cb66be"'), (9745, 258, 3385550526))
        self.assertIsNone(familia.decodificar_etag('"fa-661394358222c"'))
        self.assertIsNone(familia.decodificar_etag('W/"x-y-z"'))
        self.assertIsNone(familia.decodificar_etag('"1-2-123456789012345"'))
        # S45: número de compilación 2645 = 0xa55 con tamaño y mtime reales.
        self.assertEqual(familia.decodificar_etag('"a55-102-661394355f1c0"'), (2645, 258, 1795748431))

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
        cls.afirmaciones = {(a["fila"]["corrida"], a["fila"]["escenario"]): a
                            for a in familia.afirmaciones(cls.observaciones)}

    def test_escenarios_y_claves_unicas(self):
        self.assertEqual(sorted(self.afirmaciones), [
            (R01, "S32"), (R01, "S34"), (R01, "S35"),
            (R02, "S32"), (R02, "S34"), (R02, "S35"), (R02, "S45"),
        ])
        claves = [a["clave"] for a in self.afirmaciones.values()]
        self.assertEqual(len(claves), len(set(claves)))
        for (corrida, escenario), afirmacion in self.afirmaciones.items():
            self.assertTrue(afirmacion["clave"].startswith(f"{corrida}·{escenario}·"))
            self.assertEqual(afirmacion["tipo"], "T2")
            # La réplica r02 no agrega unidades: la unidad no depende de la corrida.
            self.assertEqual(afirmacion["unidad"], f"{escenario}·etag-3-campos")
            self.assertEqual(afirmacion["grupo"], familia.GRUPOS[escenario])
        self.assertEqual(self.afirmaciones[(R02, "S45")]["grupo"], "app-python")

    def test_s33_sin_afirmaciones(self):
        for corrida in familia.CORRIDAS:
            with self.subTest(corrida=corrida):
                self.assertNotIn((corrida, "S33"), self.afirmaciones)
                s33 = [f for f, _ in familia.excluidas(self.observaciones)
                       if f["corrida"] == corrida and f["escenario"] == "S33"]
                self.assertTrue(s33)
                self.assertTrue(all(f["id_nikto"] == "013587" for f in s33))

    def test_cabeceras_excluidas_con_motivo(self):
        excluidas = familia.excluidas(self.observaciones)
        self.assertEqual(len([f for f, _ in excluidas if f["corrida"] == R01]), 20)
        self.assertEqual(len([f for f, _ in excluidas if f["corrida"] == R02]), 25)
        for fila, motivo in excluidas:
            self.assertEqual(fila["id_nikto"], "013587")
            self.assertEqual(motivo, familia.MOTIVO_CABECERAS)

    def test_s34_descartado_y_b1_refuta_por_mtime_2077(self):
        for corrida in familia.CORRIDAS:
            afirmacion = self.afirmaciones[(corrida, "S34")]
            with self.subTest(corrida=corrida):
                self.assertEqual(familia.adjudicar(afirmacion)[0], "DESCARTADO")
                decision = familia.b1(afirmacion["fila"])
                self.assertEqual(decision.estado, REFUTAR)
                self.assertIn("mtime", decision.motivo)
                self.assertIn("2077", afirmacion["fila"]["afirmacion"]["valor"])

    def test_s32_y_s35_sustentados(self):
        for corrida in familia.CORRIDAS:
            for escenario in ("S32", "S35"):
                afirmacion = self.afirmaciones[(corrida, escenario)]
                with self.subTest(corrida=corrida, escenario=escenario):
                    self.assertEqual(familia.adjudicar(afirmacion)[0], "SUSTENTADO")
                    self.assertEqual(familia.b1(afirmacion["fila"]).estado, CONFIRMAR)

    def test_s45_descartado_pero_b1_confirma(self):
        # Negativo difícil: tamaño y mtime reales hacen que B1 confirme; el error de B1 es buscado.
        afirmacion = self.afirmaciones[(R02, "S45")]
        etiqueta, motivo, _ = familia.adjudicar(afirmacion)
        self.assertEqual(etiqueta, "DESCARTADO")
        self.assertIn("compilacion-stat", motivo)
        self.assertIn("inode: 2645,", afirmacion["fila"]["afirmacion"]["valor"])
        self.assertEqual(familia.b1(afirmacion["fila"]).estado, CONFIRMAR)

    def test_r02_inodo_del_anfitrion_igual_al_del_contenedor(self):
        # En Debian el bind mount no pasa por virtiofs: stat del anfitrión y del contenedor coinciden.
        raiz = RAIZ / "scans/evidencia" / R02
        anfitrion = {}
        for linea in (raiz / "stat-anfitrion.stdout.txt").read_text().splitlines():
            datos = dict(c.split("=", 1) for c in linea.split() if "=" in c)
            anfitrion[datos["archivo"].rsplit("/", 2)[-2]] = datos["inodo"]
        for escenario, origen in (("S32", "apache"), ("S35", "app"), ("S45", "app")):
            with self.subTest(escenario=escenario):
                stat = (raiz / escenario / "stat-antes.stdout.txt").read_text()
                self.assertIn(f" inodo={anfitrion[origen]} ", stat)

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
