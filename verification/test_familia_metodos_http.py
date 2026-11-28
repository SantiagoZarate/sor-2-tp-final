"""Pruebas de la familia «Métodos HTTP» sobre la evidencia archivada (sin red)."""

import re
import unittest
from collections import Counter
from unittest import mock

import verification.baselines as baselines
from parser.normalizar import RAIZ, normalizar
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR
from verification.familias import metodos_http as familia

R01, R02, R03 = familia.CORRIDAS
DESARROLLO = (R01, R02)  # S28–S31; R03 es la corrida reservada con S47 y S48
# B1 solo puede leer o citar los controles HTTP externos archivados.
EXTERNO = re.compile(
    rf"scans/evidencia/({R01}|{R02})/S(28|29|30|31)/|scans/evidencia/{R03}/S(47|48)/"
    r"(curl-options|control-(put|delete|move|propfind))\.(comando|stdout|exit)\.txt"
)


def clave(escenario, id_nikto, corrida=R01):
    return f"{corrida}·{escenario}·nikto·{id_nikto}"


class FamiliaMetodosHttp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observaciones = normalizar()
        cls.afirmaciones = {a["clave"]: a for a in familia.afirmaciones(cls.observaciones)}
        cls.referencias = familia.referencias()

    def b1(self, escenario, id_nikto, corrida=R01):
        return familia.b1(self.afirmaciones[clave(escenario, id_nikto, corrida)]["fila"])

    def test_s29_put_descartado_y_refutado(self):
        for corrida in DESARROLLO:
            with self.subTest(corrida=corrida):
                self.assertEqual(self.referencias[clave("S29", "400001", corrida)]["etiqueta"], "DESCARTADO")
                self.assertEqual(self.b1("S29", "400001", corrida).estado, REFUTAR)

    def test_s28_put_sustentado_y_confirmado(self):
        for corrida in DESARROLLO:
            with self.subTest(corrida=corrida):
                self.assertEqual(self.referencias[clave("S28", "400001", corrida)]["etiqueta"], "SUSTENTADO")
                self.assertEqual(self.b1("S28", "400001", corrida).estado, CONFIRMAR)

    def test_webdav_ligado_al_delete_del_mismo_escenario(self):
        for corrida in DESARROLLO:
            for escenario in ("S30", "S31"):
                with self.subTest(corrida=corrida, escenario=escenario):
                    afirmacion = self.afirmaciones[clave(escenario, "999977", corrida)]
                    self.assertEqual(afirmacion["ligada_a"], clave(escenario, "400000", corrida))
                    self.assertEqual(afirmacion["unidad"], f"{escenario}·anuncio-allow")
                    self.assertEqual(self.referencias[afirmacion["clave"]]["ligada_a"], afirmacion["ligada_a"])
            self.assertEqual(self.referencias[clave("S31", "999977", corrida)]["etiqueta"], "DESCARTADO")

    def test_r02_replica_las_etiquetas_y_unidades_de_r01(self):
        por_corrida = {c: {} for c in familia.CORRIDAS}
        for k, fila in self.referencias.items():
            por_corrida[fila["corrida"]][(fila["escenario"], fila["id"])] = (fila["etiqueta"], fila["unidad"])
        self.assertEqual(len(por_corrida[R02]), 18)
        self.assertEqual(por_corrida[R01], por_corrida[R02])

    def test_referencias_separadas_por_corrida(self):
        self.assertEqual(len(familia.REFERENCIAS), len(familia.CORRIDAS))
        self.assertEqual(familia.REFERENCIAS[0], "data/2026-11-26-metodos-http-referencias.csv")
        for corrida, ruta in zip(familia.CORRIDAS, familia.REFERENCIAS):
            with (RAIZ / ruta).open(encoding="utf-8") as entrada:
                corridas = {linea.split(",", 2)[1] for linea in list(entrada)[1:]}
            self.assertEqual(corridas, {corrida})

    def test_montajes_con_opciones_extra_del_kernel(self):
        # En la VM Debian el kernel agrega inode64 al final de las opciones del tmpfs.
        for corrida in DESARROLLO:
            for escenario, grupo in (("S29", "nginx"), ("S31", "apache")):
                with self.subTest(corrida=corrida, escenario=escenario):
                    carpeta = RAIZ / "scans" / "evidencia" / corrida / escenario
                    self.assertTrue(familia.docroot_escribible(carpeta, grupo))
        carpeta = RAIZ / "scans" / "evidencia" / R02 / "S29"
        leer_original = familia.leer
        for sustituto in ("tmpfs /usr/share/nginx/html tmpfs ro,uid=101,gid=101,inode64 0 0\n",
                          "tmpfs /usr/share/nginx/html tmpfs rw,mode=755,uid=0,gid=0,inode64 0 0\n",
                          "tmpfs /usr/share/nginx/html/otro tmpfs rw,uid=101,gid=101 0 0\n"):
            def alterar(path, sustituto=sustituto):
                return sustituto if path.name == "montajes.stdout.txt" else leer_original(path)
            with self.subTest(montajes=sustituto), mock.patch.object(familia, "leer", alterar):
                self.assertFalse(familia.docroot_escribible(carpeta, "nginx"))

    def test_trace_excluido(self):
        excluidas = familia.excluidas(self.observaciones)
        self.assertEqual(Counter((f["corrida"], f["escenario"]) for f, _ in excluidas if f["id_nikto"] == "000434"),
                         {**{(c, e): 1 for c in DESARROLLO for e in ("S30", "S31")}, (R03, "S47"): 1})
        self.assertFalse(any(a["fila"]["id_nikto"] == "000434" for a in self.afirmaciones.values()))
        self.assertTrue(all("TRACE" in motivo for f, motivo in excluidas if f["id_nikto"] == "000434"))

    def test_claves_unicas_y_csv_completo(self):
        lista = familia.afirmaciones(self.observaciones)
        self.assertEqual(len(lista), len({a["clave"] for a in lista}))
        self.assertEqual(len(lista), 43)
        self.assertEqual(Counter(a["fila"]["corrida"] for a in lista), {R01: 18, R02: 18, R03: 7})
        self.assertEqual(set(self.referencias), set(self.afirmaciones))
        for k, fila in self.referencias.items():
            with self.subTest(clave=k):
                rutas = fila["evidencia"].split(" ; ")
                self.assertTrue(rutas and all((RAIZ / r).is_file() for r in rutas))

    def test_tipos_grupos_y_unidades(self):
        for afirmacion in self.afirmaciones.values():
            fila = afirmacion["fila"]
            with self.subTest(clave=afirmacion["clave"]):
                self.assertEqual(afirmacion["tipo"], "T1" if fila["id_nikto"] == "999990" else "T2")
                grupos = {"S28": "nginx", "S29": "nginx", "S30": "apache", "S31": "apache",
                          "S47": "apache-auth", "S48": "nginx-limit"}
                self.assertEqual(afirmacion["grupo"], grupos[fila["escenario"]])
                mecanismo = "prueba-activa" if fila["id_nikto"] in ("999995", "999994") else "anuncio-allow"
                self.assertEqual(afirmacion["unidad"], f"{fila['escenario']}·{mecanismo}")

    def test_b1_coincide_con_la_referencia(self):
        # INDETERMINADO (S47, 401) no tiene decisión correcta: B1 debe abstenerse.
        esperado = {"SUSTENTADO": CONFIRMAR, "DESCARTADO": REFUTAR, "INDETERMINADO": REVISAR}
        for k, afirmacion in self.afirmaciones.items():
            with self.subTest(clave=k):
                self.assertEqual(familia.b1(afirmacion["fila"]).estado,
                                 esperado[self.referencias[k]["etiqueta"]])

    def test_b1_solo_usa_controles_externos(self):
        leidos = []
        leer_original = baselines.leer

        def registrar(path):
            leidos.append(path.relative_to(RAIZ).as_posix())
            return leer_original(path)

        with mock.patch.object(baselines, "leer", registrar), mock.patch.object(familia, "leer", registrar):
            decisiones = [familia.b1(a["fila"]) for a in self.afirmaciones.values()]
        self.assertTrue(leidos)
        for ruta in leidos:
            self.assertRegex(ruta, EXTERNO)
        for decision in decisiones:
            self.assertTrue(decision.evidencia)
            for ruta in decision.evidencia:
                self.assertRegex(ruta, EXTERNO)
                self.assertNotRegex(ruta, r"config|apache-|arbol|montajes|archivo-tras|cobertura|acceso")

    def test_r03_es_la_corrida_reservada(self):
        self.assertEqual(familia.RESERVADAS, (R03,))
        self.assertEqual({a["fila"]["escenario"] for a in self.afirmaciones.values()
                          if a["fila"]["corrida"] == R03}, {"S47", "S48"})

    def test_s47_credenciales_indeterminado(self):
        """R7: un 401 con Basic configurado no alcanza para descartar."""
        for id_nikto in ("400000", "400002", "999977"):
            with self.subTest(id_nikto=id_nikto):
                ref = self.referencias[clave("S47", id_nikto, R03)]
                self.assertEqual(ref["etiqueta"], "INDETERMINADO")
                self.assertIn("R7", ref["motivo"])
                self.assertIn("401", ref["motivo"])
                self.assertEqual(self.b1("S47", id_nikto, R03).estado, REVISAR)
        self.assertEqual(self.referencias[clave("S47", "999990", R03)]["etiqueta"], "SUSTENTADO")

    def test_s48_limit_except_descartado(self):
        for id_nikto in ("400001", "400000"):
            with self.subTest(id_nikto=id_nikto):
                ref = self.referencias[clave("S48", id_nikto, R03)]
                self.assertEqual(ref["etiqueta"], "DESCARTADO")
                self.assertIn("limit_except", ref["motivo"])
                self.assertEqual(self.b1("S48", id_nikto, R03).estado, REFUTAR)
        self.assertEqual(self.referencias[clave("S48", "999990", R03)]["etiqueta"], "SUSTENTADO")

    def test_configuracion_distingue_credenciales_de_rechazo(self):
        carpeta = RAIZ / "scans" / "evidencia" / R03
        self.assertEqual(familia.configuracion(carpeta / "S47", "apache", "DELETE")[0], "credenciales")
        self.assertEqual(familia.configuracion(carpeta / "S47", "apache", "OPTIONS")[0], "permite")
        self.assertEqual(familia.configuracion(carpeta / "S48", "nginx", "PUT")[0], "rechaza")
        r02 = RAIZ / "scans" / "evidencia" / R02
        self.assertEqual(familia.configuracion(r02 / "S28", "nginx", "PUT")[0], "permite")
        self.assertEqual(familia.configuracion(r02 / "S31", "apache", "DELETE")[0], "rechaza")
        self.assertEqual(familia.configuracion(r02 / "S30", "apache", "DELETE")[0], "permite")

    def test_b1_relacion_declara_controles_compartidos(self):
        self.assertIn("mismos controles HTTP", familia.B1_RELACION)
        self.assertIn("configuración", familia.B1_RELACION)
        self.assertIn("árbol", familia.B1_RELACION)

    def test_formato_inesperado_nunca_confirma(self):
        fila = self.afirmaciones[clave("S28", "400001")]["fila"]
        leer_original = familia.leer
        for sustituto in ("", "HTTP/1.1 201 Created\r\nServer nginx\r\n\r\n", "basura\n\n",
                          "HTTP/1.1 201 Created\r\n\r\nresto inesperado"):
            def alterar(path, sustituto=sustituto):
                return sustituto if path.name == "control-put.stdout.txt" else leer_original(path)
            with self.subTest(stdout=sustituto), mock.patch.object(familia, "leer", alterar):
                self.assertEqual(familia.b1(fila).estado, REVISAR)

        def salida_fallida(path):
            return "7\n" if path.name == "control-put.exit.txt" else leer_original(path)
        with mock.patch.object(familia, "leer", salida_fallida):
            self.assertEqual(familia.b1(fila).estado, REVISAR)

        with mock.patch.object(familia, "comando", lambda carpeta, prefijo: ["curl", "http://otro/"]):
            self.assertEqual(familia.b1(fila).estado, REVISAR)

    def test_codigo_no_concluyente_y_sin_control(self):
        fila = self.afirmaciones[clave("S28", "400001")]["fila"]
        leer_original = familia.leer

        def error_servidor(path):
            if path.name == "control-put.stdout.txt":
                return "HTTP/1.1 500 Internal Server Error\r\nServer: nginx\r\n\r\n"
            return leer_original(path)
        with mock.patch.object(familia, "leer", error_servidor):
            self.assertEqual(familia.b1(fila).estado, REVISAR)
        self.assertEqual(familia.b1(dict(fila, id_nikto="000434")).estado, REVISAR)
        self.assertEqual(familia.b1(dict(fila, corrida="otra")).estado, REVISAR)


if __name__ == "__main__":
    unittest.main()
