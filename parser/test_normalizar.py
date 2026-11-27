import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from parser.normalizar import RAIZ, normalizar, normalizar_nikto


class ReportesReales(unittest.TestCase):
    def test_s01_nikto(self):
        filas = normalizar(escenario="S01")
        self.assertEqual(len(filas), 3)
        self.assertEqual({fila["cabecera"] for fila in filas}, {
            "permissions-policy", "strict-transport-security", "x-content-type-options",
        })
        fila = next(fila for fila in filas if fila["cabecera"] == "x-content-type-options")
        self.assertEqual(fila["afirmacion"]["valor"], "Suggested security header missing: x-content-type-options.")
        self.assertEqual(fila["ubicacion"], "/0/vulnerabilities/2/msg")
        self.assertEqual(fila["puerto"], 18081)
        self.assertEqual(fila["servicio"], "http")
        self.assertEqual(fila["origen_servicio"], "manifiesto")
        self.assertEqual(fila["evidencia"]["aviso"]["id"], "013587")
        self.assertEqual(fila["evidencia"]["aviso"]["method"], "GET")
        self.assertEqual(fila["evidencia"]["aviso"]["url"], "/")
        self.assertNotIn("server_banner", fila["evidencia"])

    def test_s08_nmap_sin_version(self):
        fila, = normalizar(escenario="S08")
        self.assertEqual(fila["afirmacion"], {"campo": "service/@product", "valor": "nginx"})
        self.assertEqual(fila["ubicacion"], "/nmaprun/host[1]/ports/port[1]/service/@product")
        self.assertEqual(fila["activo"], "127.0.0.1")
        self.assertEqual(fila["puerto"], 18088)
        self.assertNotIn("version", fila["evidencia"]["service"])

    def test_s12_huella_no_es_atribucion(self):
        filas = normalizar(escenario="S12")
        self.assertEqual({f["tipo_observacion"] for f in filas}, {"producto_reportado", "version_reportada"})
        self.assertEqual({f["afirmacion"]["valor"] for f in filas}, {"Apache httpd", "2.4.71"})
        self.assertTrue(all("etiqueta" not in f for f in filas))

    def test_listado_de_directorios_y_controles_sin_aviso(self):
        for escenario in ("S14", "S16", "S18"):
            with self.subTest(escenario=escenario):
                fila, = normalizar(escenario=escenario)
                self.assertEqual(fila["tipo_observacion"], "listado_directorio")
                self.assertEqual(fila["afirmacion"]["valor"], "Directory indexing found.")
                self.assertEqual(fila["evidencia"]["aviso"]["url"], "/docs/")
        for escenario in ("S15", "S17", "S19"):
            with self.subTest(escenario=escenario):
                self.assertEqual(normalizar(escenario=escenario), [])

    def test_recursos_publicos_y_controles_sin_aviso(self):
        for escenario in ("S20", "S23"):
            with self.subTest(escenario=escenario):
                fila, = normalizar(escenario=escenario)
                self.assertEqual(fila["tipo_observacion"], "recurso_publico_reportado")
                self.assertEqual(fila["afirmacion"]["valor"], "Readme Found.")
                self.assertEqual(fila["evidencia"]["aviso"]["url"], "/README.md")
        for escenario in ("S21", "S22", "S24", "S25"):
            with self.subTest(escenario=escenario):
                self.assertEqual(normalizar(escenario=escenario), [])

    def test_avisos_nuevos_por_id(self):
        tipos = {f["id_nikto"]: f["tipo_observacion"] for f in normalizar(escenario="S31")}
        self.assertEqual(tipos["999977"], "webdav_anunciado")  # el JSON lo trae como número
        self.assertEqual(tipos["400000"], "metodo_anunciado")
        self.assertEqual(tipos["999990"], "metodos_anunciados")
        filas = [f for f in normalizar(escenario="S34") if f["tipo_observacion"] == "etag_inodo"]
        # Una fila por corrida (r01 en macOS, r02 en Debian); el número de compilación no cambia.
        self.assertEqual(sorted(f["corrida"] for f in filas),
                         ["2026-11-26-etag-inodos-r01", "2026-11-27-etag-inodos-r02"])
        for fila in filas:
            self.assertIn("inode: 9745", fila["afirmacion"]["valor"])
        filas = [f for f in normalizar(escenario="S41") if f["herramienta"] == "nikto"]
        self.assertEqual(len(filas), 2)  # r01 y r02
        self.assertEqual({f["tipo_observacion"] for f in filas}, {"version_obsoleta"})

    def test_nmap_nombre_por_tabla(self):
        filas = [f for f in normalizar(escenario="S43") if f["herramienta"] == "nmap"]
        self.assertEqual({f["tipo_observacion"] for f in filas}, {"servicio_reportado"})
        self.assertEqual({f["afirmacion"]["valor"] for f in filas}, {"mysql"})
        self.assertEqual({f["evidencia"]["service"]["method"] for f in filas}, {"table"})
        tipos = {f["tipo_observacion"] for f in normalizar(escenario="S44") if f["reporte"].endswith("nmap-sV.xml")}
        self.assertEqual(tipos, {"servicio_reportado", "producto_reportado", "version_reportada"})

    def test_manifiesto_trazabilidad(self):
        filas = normalizar()
        self.assertEqual(len(filas), 3862)
        self.assertEqual(len({(f["reporte"], f["ubicacion"]) for f in filas}), len(filas))
        for fila in filas:
            with self.subTest(escenario=fila["escenario"], ubicacion=fila["ubicacion"]):
                reporte = RAIZ / fila["reporte"]
                valor = fila["afirmacion"]["valor"]
                if fila["herramienta"] == "nikto":
                    _, objetivo, lista, aviso, campo = fila["ubicacion"].split("/")
                    self.assertEqual(json.loads(reporte.read_text())[int(objetivo)][lista][int(aviso)][campo], valor)
                else:
                    ruta, atributo = fila["ubicacion"].split("/@")
                    nodo = ET.parse(reporte).getroot().find(ruta.removeprefix("/nmaprun/"))
                    self.assertEqual(nodo.get(atributo), valor)


class Formato(unittest.TestCase):
    def test_nikto_no_inventa_campos_ni_clasificacion(self):
        with TemporaryDirectory() as directorio:
            archivo = Path(directorio) / "nikto.json"
            archivo.write_text(json.dumps([{"vulnerabilities": [{"msg": "Otro aviso."}]}]), encoding="utf-8")
            fila, = normalizar_nikto(archivo, {})
        for campo in ("activo", "servicio", "puerto", "fecha_utc", "cabecera"):
            self.assertNotIn(campo, fila)
        self.assertEqual(fila["categoria"], "sin_clasificar")
        self.assertEqual(fila["afirmacion"]["valor"], "Otro aviso.")

    def test_nikto_formato_invalido_no_equivale_a_sin_avisos(self):
        with TemporaryDirectory() as directorio:
            archivo = Path(directorio) / "nikto.json"
            archivo.write_text("[{}]", encoding="utf-8")
            with self.assertRaises(ValueError):
                list(normalizar_nikto(archivo, {}))


if __name__ == "__main__":
    unittest.main()
