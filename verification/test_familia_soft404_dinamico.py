"""Pruebas de la familia soft-404 dinámico (S36–S39), corridas r01 y r02. Solo leen evidencia archivada."""

import csv
import unittest
from collections import Counter
from unittest import mock

from parser.normalizar import RAIZ, normalizar
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR
from verification.familias import soft404_dinamico as familia

R01, R02 = familia.CORRIDAS
# Referencia por unidad y corrida. La unidad no incluye la corrida: r02 replica el mismo escenario.
ESPERADO = {
    R01: {
        ("S36·reserva-con-token", "DESCARTADO"): 919,
        ("S38·reserva-con-token", "DESCARTADO"): 917,
        ("S38·archivo-real", "SUSTENTADO"): 2,
        ("S39·archivo-real", "SUSTENTADO"): 2,
    },
    R02: {
        ("S36·reserva-con-token", "DESCARTADO"): 919,
        ("S38·reserva-con-token", "DESCARTADO"): 917,
        ("S38·archivo-real", "SUSTENTADO"): 2,
        ("S39·archivo-real", "SUSTENTADO"): 2,
    },
}
# B1 se abstiene con token (el cuerpo crudo cambia al repetir) y confirma los README estables.
ESPERADO_B1 = {
    corrida: {
        ("S36·reserva-con-token", REVISAR): 919,
        ("S38·reserva-con-token", REVISAR): 917,
        ("S38·archivo-real", CONFIRMAR): 2,
        ("S39·archivo-real", CONFIRMAR): 2,
    }
    for corrida in familia.CORRIDAS
}


class FamiliaSoft404Dinamico(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observaciones = normalizar()
        cls.afirmaciones = familia.afirmaciones(cls.observaciones)
        cls.por_clave = {a["clave"]: a for a in cls.afirmaciones}

    def buscar(self, corrida, escenario, id_nikto, ruta):
        return self.por_clave[familia.clave_de(corrida, escenario, id_nikto, "GET", ruta)]

    def de(self, corrida):
        return [a for a in self.afirmaciones if a["fila"]["corrida"] == corrida]

    def test_aviso_de_s36_descartado(self):
        for corrida in familia.CORRIDAS:
            with self.subTest(corrida=corrida):
                etiqueta, motivo, evidencia = familia.adjudicar(self.buscar(corrida, "S36", "006205", "/config/readme.txt"))
                self.assertEqual(etiqueta, "DESCARTADO")
                self.assertIn("/usr/share/nginx/html/index.html", motivo)
                self.assertIn(f"{corrida}/S36/acceso.stdout.txt", evidencia)

    def test_readme_real_sustentado_en_s38_y_s39(self):
        for corrida in familia.CORRIDAS:
            for escenario in ("S38", "S39"):
                with self.subTest(corrida=corrida, escenario=escenario):
                    afirmacion = self.buscar(corrida, escenario, "006206", "/data/readme.txt")
                    self.assertEqual(afirmacion["unidad"], f"{escenario}·archivo-real")
                    self.assertEqual(familia.adjudicar(afirmacion)[0], "SUSTENTADO")

    def test_conteos_por_unidad(self):
        for corrida in familia.CORRIDAS:
            with self.subTest(corrida=corrida):
                conteo = Counter((a["unidad"], familia.adjudicar(a)[0]) for a in self.de(corrida))
                self.assertEqual(conteo, ESPERADO[corrida])
        self.assertEqual({a["grupo"] for a in self.afirmaciones if a["fila"]["escenario"] in {"S38", "S39"}},
                         {"python"})
        self.assertEqual({a["tipo"] for a in self.afirmaciones}, {"T2"})

    def test_unidad_no_depende_de_la_corrida(self):
        unidades = {c: {a["unidad"] for a in self.de(c)} for c in familia.CORRIDAS}
        self.assertEqual(unidades[R01], unidades[R02])
        self.assertFalse(any(c in u for c in familia.CORRIDAS for u in unidades[R02]))

    def test_cabeceras_excluidas(self):
        excluidas = familia.excluidas(self.observaciones)
        for corrida in familia.CORRIDAS:
            with self.subTest(corrida=corrida):
                propias = [(o, m) for o, m in excluidas if o["corrida"] == corrida]
                self.assertEqual(Counter(o["id_nikto"] for o, _ in propias), {"007342": 4, "007352": 4})
                self.assertTrue(all(o["evidencia"]["aviso"]["url"] == "/" and "cabecera" in m for o, m in propias))
                corrida_obs = [o for o in self.observaciones if o["corrida"] == corrida]
                self.assertEqual(len(self.de(corrida)) + len(propias), len(corrida_obs))
        adjudicadas = {a["fila"]["id_nikto"] for a in self.afirmaciones}
        self.assertFalse(adjudicadas & {"007342", "007352"})

    def test_claves_unicas(self):
        claves = [a["clave"] for a in self.afirmaciones]
        self.assertEqual(len(claves), len(set(claves)))
        for corrida in familia.CORRIDAS:
            with self.subTest(corrida=corrida):
                propias = [a["clave"] for a in self.de(corrida)]
                self.assertEqual(len(propias), sum(ESPERADO[corrida].values()))
                self.assertTrue(all(c.startswith(corrida + "·") for c in propias))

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
        for corrida in familia.CORRIDAS:
            with self.subTest(corrida=corrida):
                conteo = Counter((self.por_clave[c]["unidad"], d.estado) for c, d in decisiones.items()
                                 if self.por_clave[c]["fila"]["corrida"] == corrida)
                self.assertEqual(conteo, ESPERADO_B1[corrida])

    def test_b1_no_usa_columnas_normalizadas(self):
        for corrida in familia.CORRIDAS:
            with self.subTest(corrida=corrida):
                afirmacion = self.buscar(corrida, "S38", "006206", "/data/readme.txt")
                base, filas = familia.control(corrida, "S38")
                n = int(familia.fila_control(afirmacion["fila"])["n"])
                fila = dict(filas[n])
                for columna in ("sha_norm_informada", "sha_norm_ausente", "igual_a_ausente"):
                    fila[columna] = "alterado"
                with mock.patch.object(familia, "control", return_value=(base, {n: fila})):
                    self.assertEqual(familia.b1(afirmacion["fila"]).estado, CONFIRMAR)

    def test_r02_archiva_sha_crudo_de_la_ruta_aleatoria(self):
        """r02 agrega `sha_crudo_ausente`; r01 sigue legible sin esa columna."""
        _, filas_r01 = familia.control(R01, "S36")
        self.assertNotIn("sha_crudo_ausente", next(iter(filas_r01.values())))
        for escenario in ("S36", "S38", "S39"):
            _, filas = familia.control(R02, escenario)
            with self.subTest(escenario=escenario):
                self.assertTrue(filas)
                for fila in filas.values():
                    self.assertRegex(fila["sha_crudo_ausente"], r"^[0-9a-f]{64}$")
                    path, datos = familia.cuerpo(R02, escenario, fila["n"], "ausente")
                    if fila["sha_crudo_ausente"] != fila["sha_crudo_informada"]:
                        self.assertIsNotNone(datos, path)
                    if datos is not None:
                        self.assertEqual(familia.sha(datos), fila["sha_crudo_ausente"])

    def test_b1_refuta_con_sha_crudo_identico(self):
        """Con la columna de r02, B1 puede refutar si el cuerpo crudo coincide (aquí, simulado)."""
        afirmacion = self.buscar(R02, "S36", "006205", "/config/readme.txt")
        base, filas = familia.control(R02, "S36")
        n = int(familia.fila_control(afirmacion["fila"])["n"])
        fila = dict(filas[n])
        fila["sha_crudo_ausente"] = fila["sha_crudo_informada"]
        with mock.patch.object(familia, "control", return_value=(base, {n: fila})), \
                mock.patch.object(familia, "cuerpo", return_value=(RAIZ / "inexistente", None)):
            self.assertEqual(familia.b1(afirmacion["fila"]).estado, REFUTAR)

    def test_csv_de_referencia_coincide(self):
        referencias = familia.referencias()
        self.assertEqual(set(referencias), set(self.por_clave))
        self.assertEqual(list(next(iter(referencias.values()))), list(familia.COLUMNAS))
        for corrida, ruta in familia.REFERENCIA_DE.items():
            with self.subTest(corrida=corrida), (RAIZ / ruta).open(encoding="utf-8", newline="") as archivo:
                self.assertEqual({f["corrida"] for f in csv.DictReader(archivo)}, {corrida})


if __name__ == "__main__":
    unittest.main()
