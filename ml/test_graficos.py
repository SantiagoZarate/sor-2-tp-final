import re
import tempfile
import unittest
from pathlib import Path

from matplotlib import rc_context

from ml.graficos import RAIZ, generar


class Graficos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.dirs = [Path(tmp.name) / variante / "graficos" for variante in ("predeterminada", "alternativa")]
        cls.textos = []
        for directorio, posicion in zip(cls.dirs, ("best", "upper left")):
            with rc_context({"legend.loc": posicion}):
                cls.textos.append("\n".join(generar(directorio)))

    def test_deterministas(self):
        self.assertEqual(self.textos[0], self.textos[1])
        nombres = sorted(p.name for p in self.dirs[0].glob("*.svg"))
        self.assertEqual(len(nombres), 5)
        for nombre in nombres:
            self.assertEqual((self.dirs[0] / nombre).read_bytes(), (self.dirs[1] / nombre).read_bytes(), nombre)

    def test_sin_fecha_en_los_svg(self):
        for svg in self.dirs[0].glob("*.svg"):
            self.assertNotIn("<dc:date>", svg.read_text(encoding="utf-8"), svg.name)

    def test_cada_imagen_existe(self):
        imagenes = re.findall(r"!\[[^\]]*\]\((graficos/[^)]+)\)", self.textos[0])
        self.assertEqual(len(imagenes), 5)
        for ruta in imagenes:
            self.assertTrue((self.dirs[0].parent / ruta).is_file(), ruta)

    def test_archivo_versionado_al_dia(self):
        """results/graficos.md y los SVG del repo coinciden con una regeneración."""
        self.assertEqual((RAIZ / "results" / "graficos.md").read_text(encoding="utf-8"), self.textos[0] + "\n")
        for svg in self.dirs[0].glob("*.svg"):
            self.assertEqual((RAIZ / "results" / "graficos" / svg.name).read_bytes(), svg.read_bytes(), svg.name)


if __name__ == "__main__":
    unittest.main()
