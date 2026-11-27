"""Pruebas de la familia soft-404 dinámico (S36–S39). Solo leen evidencia archivada."""

import unittest
from collections import Counter
from unittest import mock

from parser.normalizar import normalizar
from verification.baselines import CONFIRMAR, REVISAR
from verification.familias import soft404_dinamico as familia


class FamiliaSoft404Dinamico(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observaciones = normalizar()
        cls.afirmaciones = familia.afirmaciones(cls.observaciones)
        cls.por_clave = {a["clave"]: a for a in cls.afirmaciones}

    def buscar(self, escenario, id_nikto, ruta):
        return self.por_clave[familia.clave_de(escenario, id_nikto, "GET", ruta)]

    def test_aviso_de_s36_descartado(self):
        etiqueta, motivo, evidencia = familia.adjudicar(self.buscar("S36", "006205", "/config/readme.txt"))
        self.assertEqual(etiqueta, "DESCARTADO")
        self.assertIn("/usr/share/nginx/html/index.html", motivo)
        self.assertIn("S36/acceso.stdout.txt", evidencia)

    def test_readme_real_sustentado_en_s38_y_s39(self):
        for escenario in ("S38", "S39"):
            with self.subTest(escenario=escenario):
                afirmacion = self.buscar(escenario, "006206", "/data/readme.txt")
                self.assertEqual(afirmacion["unidad"], f"{escenario}·archivo-real")
                self.assertEqual(familia.adjudicar(afirmacion)[0], "SUSTENTADO")

    def test_conteos_por_unidad(self):
        conteo = Counter((a["unidad"], familia.adjudicar(a)[0]) for a in self.afirmaciones)
        self.assertEqual(conteo, {
            ("S36·reserva-con-token", "DESCARTADO"): 919,
            ("S38·reserva-con-token", "DESCARTADO"): 917,
            ("S38·archivo-real", "SUSTENTADO"): 2,
            ("S39·archivo-real", "SUSTENTADO"): 2,
        })
        self.assertEqual({a["grupo"] for a in self.afirmaciones if a["fila"]["escenario"] in {"S38", "S39"}},
                         {"python"})
        self.assertEqual({a["tipo"] for a in self.afirmaciones}, {"T2"})

    def test_cabeceras_excluidas(self):
        excluidas = familia.excluidas(self.observaciones)
        self.assertEqual(Counter(o["id_nikto"] for o, _ in excluidas), {"007342": 4, "007352": 4})
        self.assertTrue(all(o["evidencia"]["aviso"]["url"] == "/" and "cabecera" in m for o, m in excluidas))
        adjudicadas = {a["fila"]["id_nikto"] for a in self.afirmaciones}
        self.assertFalse(adjudicadas & {"007342", "007352"})
        corrida = [o for o in self.observaciones if o["corrida"] == familia.CORRIDA]
        self.assertEqual(len(self.afirmaciones) + len(excluidas), len(corrida))

    def test_claves_unicas(self):
        claves = [a["clave"] for a in self.afirmaciones]
        self.assertEqual(len(claves), len(set(claves)))
        self.assertEqual(len(claves), 1840)

    def test_b1_solo_evidencia_externa_cruda(self):
        internos = ("arbol", "archivos", "acceso", "nginx-config", "app-config", "alcance")
        leidos = []
        original = familia.leer_archivo

        def registrar(path):
            leidos.append(path.name)
            return original(path)

        familia.control.cache_clear()
        with mock.patch.object(familia, "leer_archivo", registrar):
            decisiones = {a["clave"]: familia.b1(a["fila"]) for a in self.afirmaciones}
        familia.control.cache_clear()
        self.assertFalse([n for n in leidos if n.startswith(internos)])
        for clave, decision in decisiones.items():
            for ruta in decision.evidencia:
                self.assertFalse(ruta.rsplit("/", 1)[-1].startswith(internos), (clave, ruta))
                self.assertNotIn("norm", ruta)
        # B1 se abstiene con token y confirma los README estables.
        conteo = Counter((self.por_clave[c]["unidad"], d.estado) for c, d in decisiones.items())
        self.assertEqual(conteo, {
            ("S36·reserva-con-token", REVISAR): 919,
            ("S38·reserva-con-token", REVISAR): 917,
            ("S38·archivo-real", CONFIRMAR): 2,
            ("S39·archivo-real", CONFIRMAR): 2,
        })

    def test_b1_no_usa_columnas_normalizadas(self):
        afirmacion = self.buscar("S38", "006206", "/data/readme.txt")
        base, filas = familia.control("S38")
        fila = dict(filas[846])
        for columna in ("sha_norm_informada", "sha_norm_ausente", "igual_a_ausente"):
            fila[columna] = "alterado"
        with mock.patch.object(familia, "control", return_value=(base, {846: fila})):
            self.assertEqual(familia.b1(afirmacion["fila"]).estado, CONFIRMAR)

    def test_csv_de_referencia_coincide(self):
        referencias = familia.referencias()
        self.assertEqual(set(referencias), set(self.por_clave))
        self.assertEqual(list(next(iter(referencias.values()))), list(familia.COLUMNAS))


if __name__ == "__main__":
    unittest.main()
