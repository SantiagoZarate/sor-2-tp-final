"""Arma el informe en Word a partir de los .md de esta carpeta y de la plantilla de la cátedra.

Uso (desde la raíz del repo):
    uv run python informe/armar_docx.py

Necesita pandoc. Genera informe/TPFinal_SOR2_2026_2s_ZarateSantiago.docx con:
- la portada de la plantilla, con los datos del trabajo;
- el índice ya completo (con links y números de página tomados de una exportación con Pages), dentro de
  un campo de Word que se puede actualizar;
- los títulos con los estilos «Título 1/2/3», las tablas con bordes y el código en monoespaciada;
- el encabezado y el pie de la plantilla.
Las imágenes salen de informe/img/.
Con --sin-paginas no se usa Pages y el índice queda sin números.
"""

import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
PLANTILLA = RAIZ / "docs" / "consignas" / "TPFinal_SOR2_S2_Plantilla.docx"
SALIDA = AQUI / "TPFinal_SOR2_2026_2s_ZarateSantiago.docx"
IMG = AQUI / "img"

SECCIONES = [
    "01-resumen.md", "02-planteamiento.md", "03-pregunta-objetivos.md", "04-marco-teorico.md",
    "05-metodologia.md", "06-1-diseno.md", "06-2-implementacion.md", "06-3-osi-so.md",
    "06-4-pruebas.md", "07-resultados.md", "08-conclusiones.md", "09-referencias.md", "10-anexos.md",
]

PORTADA = {
    "semestre": "Segundo Semestre 2026",
    "titulo": "Verificación de hallazgos de Nmap y Nikto mediante correlación de evidencias técnicas y un clasificador supervisado",
    "Alumno/a": "Santiago Zarate",
    "Legajo": "43869445",
    "Docente": "Benjamin Chuquimango",
    "Fecha de entrega": "28/11/2026",
    "pie": "TPFinal_SOR2_2026_2s_ZarateSantiago",
}

FIGURAS = {  # número → (imagen, ancho) ; None = captura que agrega el alumno
    "1": ("arquitectura.png", "13cm"),
    "2": [  # una captura por paso, todas a la misma escala
        ("figura-2a.jpg", "paso 1, lo que reporta el escáner: Nikto emite los mismos avisos en S28 y S29"),
        ("figura-2b.jpg", "paso 2, lo que se anuncia: OPTIONS devuelve la misma cabecera Allow en los dos"),
        ("figura-2c.jpg", "paso 3, lo que realmente pasa: el PUT devuelve 201 en S28 y 405 en S29"),
        ("figura-2d.jpg", "paso 4, lo que queda en el disco: el archivo subido existe solo en S28"),
    ],
    "3": ("figura-3.jpg", "12cm"),
    "4": ("metricas-m1.png", "15cm"),
    "5": ("probabilidades-m1.png", "15cm"),
}


ANCHO_FIGURA_CM = 15.0

# ---------- Markdown ----------

def figura(m):
    numero, epigrafe = m.group(1), m.group(2).strip()
    epigrafe = re.sub(r"\s*\(`results/graficos/[^`]+`\)", "", epigrafe)  # la ruta sobra si la imagen está
    epigrafe = epigrafe.replace("`", "")
    texto = f"Figura {numero}. {epigrafe}"
    if isinstance(FIGURAS.get(numero), list):
        from PIL import Image
        partes = FIGURAS[numero]
        anchos = {imagen: Image.open(IMG / imagen).size[0] for imagen, _ in partes}
        escala = ANCHO_FIGURA_CM / max(anchos.values())  # misma escala: misma letra en todas
        bloques = []
        for letra, (imagen, descripcion) in zip("abcdefgh", partes):
            subtitulo = f"Figura {numero}{letra}. Par S28/S29, {descripcion}. Fuente: elaboración propia."
            bloques.append(f"![{subtitulo}]({IMG / imagen}){{width={anchos[imagen] * escala:.2f}cm}}\n")
        return "\n".join(bloques)
    if FIGURAS.get(numero):
        imagen, ancho = FIGURAS[numero]
        return f"![{texto}]({IMG / imagen}){{width={ancho}}}\n"
    return (f'::: {{custom-style="Pendiente"}}\n[PEGAR AQUÍ LA CAPTURA DE LA FIGURA {numero}]\n:::\n\n'
            f'::: {{custom-style="Image Caption"}}\n{texto}\n:::\n')


def ancho_texto(celda):
    """Largo visible de una celda; el código en línea es más ancho que el texto."""
    codigo = sum(len(c) for c in re.findall(r"`([^`]*)`", celda))
    plano = len(re.sub(r"[`*]", "", celda).strip())
    return plano + 0.3 * codigo


def ancho_palabra(celda):
    largo = 0
    for i, trozo in enumerate(re.split(r"`", celda)):
        factor = 1.3 if i % 2 else 1.0
        for palabra in re.sub(r"\*", "", trozo).split():
            mayusculas = sum(ch.isupper() for ch in palabra)
            largo = max(largo, (len(palabra) + 0.35 * mayusculas) * factor)
    return largo


def anchos_de_tablas(texto):
    """Reparte el ancho de cada tabla según el largo del contenido de cada columna (guiones del separador)."""
    lineas = texto.split("\n")
    salida, i = [], 0
    while i < len(lineas):
        if (i + 1 < len(lineas) and lineas[i].startswith("|")
                and re.fullmatch(r"\|(\s*:?-+:?\s*\|)+", lineas[i + 1].strip())):
            j = i + 2
            while j < len(lineas) and lineas[j].startswith("|"):
                j += 1
            filas = [re.split(r"(?<!\\)\|", l.strip())[1:-1] for l in [lineas[i]] + lineas[i + 2:j]]
            separador = re.split(r"\|", lineas[i + 1].strip())[1:-1]
            pesos = []
            for k in range(len(separador)):
                celdas_k = [f[k] if k < len(f) else "" for f in filas]
                largo = max(ancho_texto(c) for c in celdas_k)
                palabra = max((ancho_palabra(c) for c in celdas_k), default=0)
                pesos.append(round(max(min(max(largo, 6), 38), palabra * 1.25 + 4)))
            celdas = []
            for k, celda in enumerate(separador):
                c = celda.strip()
                izquierda, derecha = c.startswith(":"), c.endswith(":")
                guiones = "-" * pesos[k]
                celdas.append((":" if izquierda else "") + guiones + (":" if derecha else ""))
            salida += [lineas[i], "| " + " | ".join(celdas) + " |"] + lineas[i + 2:j]
            i = j
        else:
            salida.append(lineas[i])
            i += 1
    return "\n".join(salida)


def markdown():
    partes = []
    for nombre in SECCIONES:
        texto = (AQUI / nombre).read_text(encoding="utf-8")
        texto = re.sub(r"<!--.*?-->\n?", "", texto, flags=re.S)
        texto = re.sub(r"^\*\*\[Figura (\d+)\]\*\*\s*\*(.+?)\*\s*$", figura, texto, flags=re.M)
        if nombre == "09-referencias.md":  # sangría francesa (APA)
            titulo, _, resto = texto.partition("\n")
            texto = f'{titulo}\n\n::: {{custom-style="Bibliography"}}\n{resto.strip()}\n:::\n'
        partes.append(anchos_de_tablas(texto).strip())
    return "\n\n".join(partes) + "\n"


# ---------- Word ----------

ESTILOS = {
    "Heading1": '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="BodyText"/><w:uiPriority w:val="9"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:pageBreakBefore/><w:spacing w:before="0" w:after="240"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:b/><w:color w:val="1F3864"/><w:sz w:val="32"/><w:szCs w:val="32"/></w:rPr></w:style>',
    "Heading2": '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="BodyText"/><w:uiPriority w:val="9"/><w:unhideWhenUsed/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="360" w:after="120"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:b/><w:color w:val="1F3864"/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr></w:style>',
    "Heading3": '<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="BodyText"/><w:uiPriority w:val="9"/><w:unhideWhenUsed/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="240" w:after="80"/><w:outlineLvl w:val="2"/></w:pPr><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:b/><w:color w:val="000000"/><w:sz w:val="23"/><w:szCs w:val="23"/></w:rPr></w:style>',
    "BodyText": '<w:style w:type="paragraph" w:styleId="BodyText"><w:name w:val="Body Text"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="0" w:after="120" w:line="264" w:lineRule="auto"/></w:pPr><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr></w:style>',
    "FirstParagraph": '<w:style w:type="paragraph" w:styleId="FirstParagraph"><w:name w:val="First Paragraph"/><w:basedOn w:val="BodyText"/><w:next w:val="BodyText"/><w:qFormat/></w:style>',
    "Compact": '<w:style w:type="paragraph" w:styleId="Compact"><w:name w:val="Compact"/><w:basedOn w:val="BodyText"/><w:qFormat/><w:pPr><w:spacing w:before="20" w:after="40"/></w:pPr></w:style>',
    "SourceCode": '<w:style w:type="paragraph" w:styleId="SourceCode"><w:name w:val="Source Code"/><w:basedOn w:val="Normal"/><w:link w:val="VerbatimChar"/><w:pPr><w:shd w:val="clear" w:color="auto" w:fill="F3F3F3"/><w:wordWrap w:val="off"/><w:spacing w:before="60" w:after="160" w:line="240" w:lineRule="auto"/><w:ind w:left="113" w:right="113"/></w:pPr><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/><w:sz w:val="14"/><w:szCs w:val="14"/></w:rPr></w:style>',
    "VerbatimChar": '<w:style w:type="character" w:customStyle="1" w:styleId="VerbatimChar"><w:name w:val="Verbatim Char"/><w:basedOn w:val="DefaultParagraphFont"/><w:link w:val="SourceCode"/><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/><w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr></w:style>',
    "ImageCaption": '<w:style w:type="paragraph" w:styleId="ImageCaption"><w:name w:val="Image Caption"/><w:basedOn w:val="BodyText"/><w:pPr><w:spacing w:before="60" w:after="240"/><w:jc w:val="center"/></w:pPr><w:rPr><w:i/><w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr></w:style>',
    "CaptionedFigure": '<w:style w:type="paragraph" w:styleId="CaptionedFigure"><w:name w:val="Captioned Figure"/><w:basedOn w:val="BodyText"/><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="0"/><w:jc w:val="center"/></w:pPr></w:style>',
    "Figure": '<w:style w:type="paragraph" w:styleId="Figure"><w:name w:val="Figure"/><w:basedOn w:val="BodyText"/><w:pPr><w:keepNext/><w:jc w:val="center"/></w:pPr></w:style>',
    "Pendiente": '<w:style w:type="paragraph" w:customStyle="1" w:styleId="Pendiente"><w:name w:val="Pendiente"/><w:basedOn w:val="BodyText"/><w:pPr><w:keepNext/><w:pBdr><w:top w:val="dashed" w:sz="8" w:space="8" w:color="C00000"/><w:left w:val="dashed" w:sz="8" w:space="8" w:color="C00000"/><w:bottom w:val="dashed" w:sz="8" w:space="8" w:color="C00000"/><w:right w:val="dashed" w:sz="8" w:space="8" w:color="C00000"/></w:pBdr><w:spacing w:before="240" w:after="60" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr><w:rPr><w:b/><w:color w:val="C00000"/></w:rPr></w:style>',
    "Bibliography": '<w:style w:type="paragraph" w:styleId="Bibliography"><w:name w:val="Bibliography"/><w:basedOn w:val="BodyText"/><w:pPr><w:ind w:left="567" w:hanging="567"/></w:pPr></w:style>',
    "TOCHeading": '<w:style w:type="paragraph" w:styleId="TOCHeading"><w:name w:val="TOC Heading"/><w:basedOn w:val="Heading1"/><w:next w:val="BodyText"/><w:uiPriority w:val="39"/><w:unhideWhenUsed/><w:qFormat/><w:pPr><w:pageBreakBefore w:val="0"/><w:outlineLvl w:val="9"/></w:pPr></w:style>',
    "TOC1": '<w:style w:type="paragraph" w:styleId="TOC1"><w:name w:val="toc 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="39"/><w:unhideWhenUsed/><w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="8494"/></w:tabs><w:spacing w:before="120" w:after="40"/></w:pPr><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:b/><w:sz w:val="22"/></w:rPr></w:style>',
    "TOC2": '<w:style w:type="paragraph" w:styleId="TOC2"><w:name w:val="toc 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="39"/><w:unhideWhenUsed/><w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="8494"/></w:tabs><w:spacing w:before="0" w:after="40"/><w:ind w:left="284"/></w:pPr><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:sz w:val="21"/></w:rPr></w:style>',
    "CodigoBloque": '<w:style w:type="character" w:customStyle="1" w:styleId="CodigoBloque"><w:name w:val="Codigo Bloque"/><w:basedOn w:val="DefaultParagraphFont"/><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/><w:sz w:val="14"/><w:szCs w:val="14"/></w:rPr></w:style>',
    "TablaTexto": '<w:style w:type="paragraph" w:customStyle="1" w:styleId="TablaTexto"><w:name w:val="Tabla Texto"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/></w:pPr><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr></w:style>',
    "TablaAncha": '<w:style w:type="paragraph" w:customStyle="1" w:styleId="TablaAncha"><w:name w:val="Tabla Ancha"/><w:basedOn w:val="TablaTexto"/><w:qFormat/><w:rPr><w:sz w:val="15"/><w:szCs w:val="15"/></w:rPr></w:style>',
    "Hyperlink": '<w:style w:type="character" w:styleId="Hyperlink"><w:name w:val="Hyperlink"/><w:basedOn w:val="DefaultParagraphFont"/><w:uiPriority w:val="99"/><w:unhideWhenUsed/><w:rPr><w:color w:val="0563C1"/><w:u w:val="single"/></w:rPr></w:style>',
    "Table": '<w:style w:type="table" w:styleId="Table"><w:name w:val="Table"/><w:basedOn w:val="TableNormal"/><w:uiPriority w:val="59"/><w:pPr><w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/></w:pPr><w:rPr><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr><w:tblPr><w:tblBorders><w:top w:val="single" w:sz="4" w:space="0" w:color="8C8C8C"/><w:left w:val="single" w:sz="4" w:space="0" w:color="8C8C8C"/><w:bottom w:val="single" w:sz="4" w:space="0" w:color="8C8C8C"/><w:right w:val="single" w:sz="4" w:space="0" w:color="8C8C8C"/><w:insideH w:val="single" w:sz="4" w:space="0" w:color="8C8C8C"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="8C8C8C"/></w:tblBorders><w:tblCellMar><w:top w:w="40" w:type="dxa"/><w:left w:w="80" w:type="dxa"/><w:bottom w:w="40" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblStylePr w:type="firstRow"><w:rPr><w:b/></w:rPr><w:tblPr/><w:trPr><w:tblHeader/></w:trPr><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="DCE6F2"/></w:tcPr></w:tblStylePr></w:style>',
}


def reemplazar_estilos(xml):
    for ident, definicion in ESTILOS.items():
        patron = re.compile(r'<w:style\b[^>]*w:styleId="%s"[^>]*>.*?</w:style>' % ident, re.S)
        if patron.search(xml):
            xml = patron.sub(lambda _: definicion, xml, count=1)
        else:
            xml = xml.replace("</w:styles>", definicion + "</w:styles>")
    return xml


def preparar_referencia(tmp):
    """La plantilla como reference-doc (márgenes, encabezado y pie), con el pie del alumno."""
    ref = tmp / "referencia.docx"
    with zipfile.ZipFile(PLANTILLA) as origen, zipfile.ZipFile(ref, "w", zipfile.ZIP_DEFLATED) as destino:
        for item in origen.infolist():
            datos = origen.read(item.filename)
            if item.filename == "word/footer1.xml":
                datos = datos.decode().replace("TPFinal_SOR2_2026_1s_ApellidoNombre", PORTADA["pie"]).encode()
            destino.writestr(item, datos)
    return ref


def elementos(cuerpo):
    """Elementos de primer nivel del <w:body> de la plantilla (párrafos y tablas), en orden."""
    salida, i = [], 0
    while True:
        m = re.compile(r"<w:(p|tbl)\b").search(cuerpo, i)
        if not m:
            return salida
        etiqueta, inicio, profundidad, j = m.group(1), m.start(), 0, m.start()
        patron = re.compile(r"<w:%s\b[^>]*?(/?)>|</w:%s>" % (etiqueta, etiqueta))
        while True:
            t = patron.search(cuerpo, j)
            if t.group(0).startswith("</"):
                profundidad -= 1
            elif not t.group(1):
                profundidad += 1
            j = t.end()
            if profundidad == 0:
                break
        salida.append(cuerpo[inicio:j])
        i = j


def portada():
    xml = zipfile.ZipFile(PLANTILLA).read("word/document.xml").decode()
    cuerpo = xml[xml.index("<w:body>") + 8:]
    partes = []
    for el in elementos(cuerpo):
        texto = "".join(re.findall(r"<w:t[^>]*>([^<]*)", el))
        if texto.startswith("NOTA PARA EL ALUMNO"):
            break
        if texto.startswith("[Instrucción"):
            continue
        partes.append(el)
    # el último elemento es el salto de página antes de la nota: se conserva
    x = "".join(partes)
    x = x.replace("Primer Semestre 2026", PORTADA["semestre"])
    x = x.replace("[TÍTULO COMPLETO Y ESPECÍFICO DEL TRABAJO]", PORTADA["titulo"])
    for campo in ("Alumno/a", "Legajo", "Docente", "Fecha de entrega"):
        etiqueta = x.index(">%s</w:t>" % campo)
        celda = x.index("</w:tc>", etiqueta)
        cierre = x.index("</w:r>", x.index("<w:tc>", celda))
        x = x[:cierre] + '<w:t xml:space="preserve">%s</w:t>' % PORTADA[campo] + x[cierre:]
    x = re.sub(r'\s(?:w14:\w+|w:rsid\w*)="[^"]*"', "", x)
    return x


ANCHO_TEXTO = 11906 - 2 * 1701 - 10  # A4 menos los márgenes de la plantilla, en dxa


def escalar_tabla(m):
    """Pandoc calcula las columnas para 13,97 cm; se llevan al ancho de texto de la plantilla."""
    tabla = m.group(0)
    if 'w:tblStyle w:val="Table"' not in tabla:
        return tabla
    columnas = [float(x) for x in re.findall(r'<w:gridCol w:w="([\d.]+)"', tabla)]
    if not columnas:
        return tabla
    factor = ANCHO_TEXTO / sum(columnas)
    estilo = "TablaAncha" if len(columnas) >= 6 else "TablaTexto"
    tabla = re.sub(r'<w:pStyle w:val="Compact"\s*/>', '<w:pStyle w:val="%s" />' % estilo, tabla)
    escalar = lambda v: str(round(float(v.group(2)) * factor))
    tabla = re.sub(r'(<w:gridCol w:w=")([\d.]+)', lambda v: v.group(1) + escalar(v), tabla)
    tabla = re.sub(r'(<w:tcW w:type="dxa" w:w=")([\d.]+)', lambda v: v.group(1) + escalar(v), tabla)
    return tabla


def titulos(documento):
    """(nivel, marcador, texto) de cada Título 1 y 2, en orden."""
    salida = []
    for p in re.finditer(r"<w:p>(?:(?!</w:p>).)*?</w:p>", documento, re.S):
        x = p.group(0)
        nivel = re.search(r'<w:pStyle w:val="Heading([12])"\s*/>', x)
        marca = re.search(r'<w:bookmarkStart w:id="\d+" w:name="([^"]+)"', x)
        if nivel and marca:
            texto = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", x))
            salida.append((int(nivel.group(1)), marca.group(1), texto))
    return salida


def indice(entradas, paginas):
    """Contenido del campo TOC: una línea por título, con link al marcador y número de página."""
    if not entradas:
        return ""
    lineas = []
    for i, (nivel, marca, texto) in enumerate(entradas):
        pagina = paginas.get(texto, "")
        inicio = ('<w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r>'
                  '<w:r><w:instrText xml:space="preserve">TOC \\o &quot;1-2&quot; \\h \\z \\u</w:instrText></w:r>'
                  '<w:r><w:fldChar w:fldCharType="separate"/></w:r>') if i == 0 else ""
        fin = '<w:r><w:fldChar w:fldCharType="end"/></w:r>' if i == len(entradas) - 1 else ""
        lineas.append(
            f'<w:p><w:pPr><w:pStyle w:val="TOC{nivel}"/><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="8494"/></w:tabs></w:pPr>{inicio}'
            f'<w:hyperlink w:anchor="{marca}" w:history="1">'
            f'<w:r><w:t xml:space="preserve">{texto}</w:t></w:r></w:hyperlink>'
            f'<w:r><w:tab/></w:r><w:r><w:t>{pagina}</w:t></w:r>{fin}</w:p>')
    return "".join(lineas)


def completar_indice(documento, paginas):
    vacio = re.search(r'<w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true" />'
                      r'<w:instrText xml:space="preserve">TOC [^<]*</w:instrText>'
                      r'<w:fldChar w:fldCharType="separate" /><w:fldChar w:fldCharType="end" /></w:r></w:p>', documento)
    if not vacio:
        raise ValueError("no encontré el campo TOC vacío de pandoc")
    return documento[:vacio.start()] + indice(titulos(documento), paginas) + documento[vacio.end():]


def paginas_con_pages(tmp):
    """Exporta el .docx con Pages y busca en qué página empieza cada título."""
    pdf = tmp / "paginas.pdf"
    pdf.unlink(missing_ok=True)
    guion = (f'tell application "Pages"\nset d to open (POSIX file "{SALIDA}")\ndelay 8\n'
             f'export d to (POSIX file "{pdf}") as PDF\nclose d saving no\nend tell')
    for intento in range(3):
        if subprocess.run(["osascript", "-e", guion], capture_output=True).returncode == 0 and pdf.exists():
            break
        subprocess.run(["open", "-a", "Pages"])
        subprocess.run(["sleep", "8"])
    else:
        sys.exit("Pages no pudo exportar el documento; probá con --sin-paginas")
    texto = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    paginas_pdf = [re.sub(r"\s+", " ", p) for p in texto.split("\f")]
    with zipfile.ZipFile(SALIDA) as z:
        entradas = titulos(z.read("word/document.xml").decode())
    # el cuerpo empieza donde aparece el primer párrafo del resumen, después del índice
    inicio = next(i for i, p in enumerate(paginas_pdf) if "Los escáneres automáticos como Nmap" in p)
    resultado, actual = {}, inicio
    for _, _, titulo in entradas:
        for i in range(actual, len(paginas_pdf)):
            if titulo in paginas_pdf[i]:
                resultado[titulo] = str(i + 1)
                actual = i
                break
    return resultado


def armar_docx(md, tmp, paginas):
    fuente = tmp / "informe.md"
    fuente.write_text(md, encoding="utf-8")
    cuerpo = tmp / "cuerpo.docx"
    subprocess.run(["pandoc", str(fuente), "-f", "markdown-smart+autolink_bare_uris", "-o", str(cuerpo),
                    "--reference-doc", str(preparar_referencia(tmp)), "--toc", "--toc-depth=2",
                    "-M", "toc-title=Índice de contenidos", "--columns=10", "--syntax-highlighting=none",
                    "-M", "lang=es-AR"], check=True)

    with zipfile.ZipFile(cuerpo) as z:
        archivos = {n: z.read(n) for n in z.namelist()}
    plantilla = zipfile.ZipFile(PLANTILLA)

    # imágenes de la portada
    rels = archivos["word/_rels/document.xml.rels"].decode()
    cubierta = portada()
    for viejo in sorted(set(re.findall(r'r:embed="([^"]+)"', cubierta))):
        destino = re.search(r'Id="%s"[^>]*Target="([^"]+)"' % viejo,
                            plantilla.read("word/_rels/document.xml.rels").decode()).group(1)
        nuevo_nombre = "media/portada-" + Path(destino).name
        archivos["word/" + nuevo_nombre] = plantilla.read("word/" + destino)
        nuevo_id = "rIdPortada" + viejo
        rels = rels.replace("</Relationships>",
                            f'<Relationship Id="{nuevo_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{nuevo_nombre}"/></Relationships>')
        cubierta = cubierta.replace(f'r:embed="{viejo}"', f'r:embed="{nuevo_id}"')
    archivos["word/_rels/document.xml.rels"] = rels.encode()
    tipos = archivos["[Content_Types].xml"].decode()
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg"}
    for ext in sorted({Path(n).suffix[1:].lower() for n in archivos if n.startswith("word/media/")}):
        if ext in mime and f'Extension="{ext}"' not in tipos:
            tipos = tipos.replace("</Types>", f'<Default Extension="{ext}" ContentType="{mime[ext]}"/></Types>')
    archivos["[Content_Types].xml"] = tipos.encode()

    documento = archivos["word/document.xml"].decode()
    raiz = re.search(r"<w:document\b[^>]*>", documento).group(0)
    faltan = {
        "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
        "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
        "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
        "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    }
    for prefijo in sorted(set(re.findall(r"<(\w+):", cubierta)) - {"w"}):
        if f"xmlns:{prefijo}=" not in raiz:
            if prefijo not in faltan:
                raise ValueError(f"la portada usa el prefijo {prefijo}, que el documento no declara")
            raiz_nueva = raiz[:-1] + f' xmlns:{prefijo}="{faltan[prefijo]}">'
            documento = documento.replace(raiz, raiz_nueva)
            raiz = raiz_nueva
    documento = documento.replace("<w:body>", "<w:body>" + cubierta, 1)
    # Reservar página para el análisis OSI/SO y evitar que se corte la tabla de tiempos.
    documento = re.sub(
        r'(<w:p><w:pPr><w:pStyle w:val="Heading[23]"\s*/>)'
        r'(?=</w:pPr>(?:(?!</w:p>).)*?>(?:6\.3 Análisis|6\.4\.6 Tiempos) )',
        r"\1<w:pageBreakBefore/>",
        documento,
        flags=re.S,
    )
    documento = completar_indice(documento, paginas)
    documento = re.sub(r"<w:pgMar\b(?![^>]*w:gutter)", '<w:pgMar w:gutter="0"', documento)
    documento = re.sub(r"<w:tbl>.*?</w:tbl>", escalar_tabla, documento, flags=re.S)
    documento = re.sub(r'<w:p>(?:(?!</w:p>).)*?<w:pStyle w:val="SourceCode"\s*/>.*?</w:p>',
                       lambda m: m.group(0).replace('w:val="VerbatimChar"', 'w:val="CodigoBloque"'),
                       documento, flags=re.S)
    archivos["word/document.xml"] = documento.encode()

    archivos["word/styles.xml"] = reemplazar_estilos(archivos["word/styles.xml"].decode()).encode()
    ajustes = archivos["word/settings.xml"].decode()
    if "updateFields" not in ajustes:
        siguiente = re.search(r"<w:(hdrShapeDefaults|footnotePr|endnotePr|compat|docVars|rsids|m:mathPr|attachedSchema|themeFontLang|clrSchemeMapping)\b", ajustes)
        ajustes = ajustes[:siguiente.start()] + '<w:updateFields w:val="true"/>' + ajustes[siguiente.start():]
    archivos["word/settings.xml"] = ajustes.encode()

    with zipfile.ZipFile(SALIDA, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre in ["[Content_Types].xml"] + sorted(n for n in archivos if n != "[Content_Types].xml"):
            z.writestr(nombre, archivos[nombre])


def main():
    imagenes = [p[0] for f in FIGURAS.values() if f for p in (f if isinstance(f, list) else [f])]
    faltan = [i for i in imagenes if not (IMG / i).exists()]
    if faltan:
        sys.exit(f"Faltan imágenes en {IMG}: {faltan}")
    md = markdown()
    with tempfile.TemporaryDirectory() as tmp:
        armar_docx(md, Path(tmp), paginas={})
        if "--sin-paginas" not in sys.argv:
            # dos pasadas: el índice completo ocupa lugar y corre las páginas
            for _ in range(2):
                paginas = paginas_con_pages(Path(tmp))
                armar_docx(md, Path(tmp), paginas=paginas)
    print(SALIDA)


if __name__ == "__main__":
    main()
