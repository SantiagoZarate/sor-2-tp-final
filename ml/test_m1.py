import builtins
import pathlib
import re
import unittest
from unittest import mock

from parser.normalizar import RAIZ
from ml.dataset import construir
from ml.rasgos import COLUMNAS, rasgos
from verification.familias import soft404_dinamico

# R8: nada que identifique el caso ni que provenga de la referencia.
PROHIBIDOS = re.compile(r"escenario|puerto|grupo|unidad|corrida|clave|pliegue|etiqueta|cantidad|n_avisos")
# Controles internos que solo usa adjudicar(): rutas que los rasgos nunca deben abrir.
INTERNOS = re.compile(r"(^|/)data/|stat|inventario|binarios|version\.|escenario\.txt|puerto\.|proc|"
                      r"config|registro|arbol|docroot|/lab/")


class DatasetM1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.filas = construir()

    def test_columnas_permitidas(self):
        self.assertFalse([c for c in COLUMNAS if PROHIBIDOS.search(c)])

    def test_treinta_unidades_sin_repetir(self):
        unidades = [f["unidad"] for f in self.filas]
        self.assertEqual(len(unidades), 30)
        self.assertEqual(len(set(unidades)), 30)
        self.assertEqual(sum(f["etiqueta"] == "DESCARTADO" for f in self.filas), 10)

    def test_seis_pliegues_con_ambas_clases(self):
        clases = {}
        for f in self.filas:
            clases.setdefault(f["pliegue"], set()).add(f["etiqueta"])
        mixtos = sorted(p for p, c in clases.items() if len(c) == 2)
        self.assertEqual(mixtos, ["etag·app-python", "ident·banner-apache", "ident·puerto-3306-python",
                                  "metodos·apache", "metodos·nginx", "soft404·python"])

    def test_corridas_reservadas_fuera_del_dataset(self):
        """r03 (S47, S48) se adquirió con M1 congelado: nunca entrena ni entra a la validación."""
        reservadas = {"2026-11-27-metodos-http-r03"}
        self.assertFalse([f["unidad"] for f in self.filas if f["evaluada"]["fila"]["corrida"] in reservadas])
        apartadas = construir(reservadas=True)
        self.assertEqual({f["evaluada"]["fila"]["corrida"] for f in apartadas}, reservadas)
        self.assertEqual({f["unidad"]: f["etiqueta"] for f in apartadas},
                         {"S47·anuncio-allow": "INDETERMINADO", "S48·anuncio-allow": "DESCARTADO"})
        self.assertFalse({f["unidad"] for f in apartadas} & {f["unidad"] for f in self.filas})

    def test_rasgos_no_leen_controles_internos(self):
        leidos = []
        originales = {n: getattr(pathlib.Path, n) for n in ("open", "read_text", "read_bytes")}

        def espia(nombre):
            def envoltura(self, *args, **kwargs):
                leidos.append(pathlib.Path(self))
                return originales[nombre](self, *args, **kwargs)
            return envoltura

        abrir = builtins.open

        def abrir_espia(archivo, *args, **kwargs):
            leidos.append(pathlib.Path(archivo))
            return abrir(archivo, *args, **kwargs)

        soft404_dinamico.control.cache_clear()
        with mock.patch.multiple(pathlib.Path, **{n: espia(n) for n in originales}), \
                mock.patch("builtins.open", abrir_espia):
            for f in self.filas:
                rasgos(f["familia"], f["evaluada"], f["evaluada"]["b1"])
        self.assertTrue(leidos)
        relativas = {p.resolve().relative_to(RAIZ).as_posix() for p in leidos}
        self.assertTrue(all(r.startswith("scans/evidencia/") for r in relativas), sorted(relativas)[:5])
        self.assertFalse([r for r in relativas if INTERNOS.search(r)])


if __name__ == "__main__":
    unittest.main()
