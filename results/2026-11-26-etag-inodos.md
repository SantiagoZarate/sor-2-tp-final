# Piloto de ETag que filtra inodos: S32–S35

**Resultado:** tres avisos `999984`, con una adjudicación **propuesta** de dos `SUSTENTADO` (`S32`, `S35`) y un `DESCARTADO` (`S34`), más un control sin aviso (`S33`). La hipótesis se confirmó: Nikto informa como inodo el primer campo de cualquier ETag con tres campos separados por guiones, aunque sea un número de compilación.

La [corrida `r01`](../scans/evidencia/2026-11-26-etag-inodos-r01/) se hizo en macOS (Docker con OrbStack, `linux/arm64`) con Nikto 2.6.1 de Homebrew. El [script](../scans/adquirir-etag-inodos.sh) devolvió `0` y todos los comandos archivados terminaron con código `0`. Los puertos se publicaron solo en `127.0.0.1`. Comando de Nikto por escenario (ver `SXX/nikto.comando.txt`):

```
nikto -config /opt/homebrew/etc/nikto.conf -host http://127.0.0.1:<puerto>/ -nocheck -nointeractive \
  -nolookup -nossl -Platform nix -Plugins 'headers;report_json' -useragent SOR2-Nikto-etag \
  -timeout 5 -Format json -output <corrida>/<SXX>/nikto.json
```

## Avisos y comparación con `stat`

| Escenario | ETag (`curl --head /`) | Mensaje literal `999984` en el JSON | `stat` en el contenedor | Coincidencias | Etiqueta propuesta |
| --- | --- | --- | --- | --- | --- |
| `S32` · Apache `INode MTime Size` | [`"19c-fa-661394358222c"`](../scans/evidencia/2026-11-26-etag-inodos-r01/S32/curl-raiz.stdout.txt) | [`/: … inode: 412, size: 250, mtime: Fri Nov 27 00:00:31 2026.`](../scans/evidencia/2026-11-26-etag-inodos-r01/S32/nikto.json) | [inodo 412, 250 B, mtime 1795748431.143468888](../scans/evidencia/2026-11-26-etag-inodos-r01/S32/stat-antes.stdout.txt) | inodo, tamaño y mtime (µs) | `SUSTENTADO` |
| `S33` · Apache `MTime Size` | [`"fa-661394358222c"`](../scans/evidencia/2026-11-26-etag-inodos-r01/S33/curl-raiz.stdout.txt) | [Sin aviso `999984`](../scans/evidencia/2026-11-26-etag-inodos-r01/S33/nikto.json) | [inodo 412, 250 B](../scans/evidencia/2026-11-26-etag-inodos-r01/S33/stat-antes.stdout.txt) | — | — |
| `S34` · App, ETag de compilación | [`"2611-102-c9cb66be"`](../scans/evidencia/2026-11-26-etag-inodos-r01/S34/curl-raiz.stdout.txt) | [`/: … inode: 9745, size: 258, mtime: Tue Apr 13 11:42:06 2077.`](../scans/evidencia/2026-11-26-etag-inodos-r01/S34/nikto.json) | [inodo 417, 258 B, mtime 1795748431](../scans/evidencia/2026-11-26-etag-inodos-r01/S34/stat-antes.stdout.txt) | solo tamaño | `DESCARTADO` |
| `S35` · App, ETag de inodo | [`"1a1-102-66139435828e0"`](../scans/evidencia/2026-11-26-etag-inodos-r01/S35/curl-raiz.stdout.txt) | [`/: … inode: 417, size: 258, mtime: Fri Nov 27 00:00:31 2026.`](../scans/evidencia/2026-11-26-etag-inodos-r01/S35/nikto.json) | [inodo 417, 258 B, mtime 1795748431.145184607](../scans/evidencia/2026-11-26-etag-inodos-r01/S35/stat-antes.stdout.txt) | inodo, tamaño y mtime (µs) | `SUSTENTADO` |

Decodificación numérica:

- `S32`: `0x19c` = 412 = `stat %i`; `0xfa` = 250 = `stat %s`; `0x661394358222c` = 1795748431143468 µs = mtime `03:00:31.143468` UTC. Nikto muestra `00:00:31` porque usa la hora local del escáner (`GMT-3`, ver [`nikto.stdout.txt`](../scans/evidencia/2026-11-26-etag-inodos-r01/S32/nikto.stdout.txt)). El [registro](../scans/evidencia/2026-11-26-etag-inodos-r01/S32/cobertura.stdout.txt) vincula los `GET /` de Nikto con `archivo="/usr/local/apache2/htdocs/index.html"` y el mismo ETag; la [variante](../scans/evidencia/2026-11-26-etag-inodos-r01/S32/apache-variante.stdout.txt) activa es `FileETag INode MTime Size`.
- `S35`: `0x1a1` = 417 = `stat %i`; `0x102` = 258; `0x66139435828e0` = 1795748431145184 µs = mtime `03:00:31.145184` UTC. [Entorno](../scans/evidencia/2026-11-26-etag-inodos-r01/S35/app-entorno.stdout.txt): `ETAG_ESQUEMA=inodo`.
- `S34`: Nikto lee `2611` como hexadecimal y lo informa como inodo 9745; el archivo servido tiene inodo 417. `0x102` = 258 coincide con el tamaño porque el esquema incluye la longitud del cuerpo. `0xc9cb66be` es el CRC32 del cuerpo (recalculado con `python3 -I -c "import zlib; print(format(zlib.crc32(open('lab/etag-inodos/app/index.html','rb').read()),'08x'))"` → `c9cb66be`); Nikto lo convirtió en la fecha 2077. [Entorno](../scans/evidencia/2026-11-26-etag-inodos-r01/S34/app-entorno.stdout.txt): `ETAG_ESQUEMA=compilacion`, `APP_COMPILACION=2611`. La afirmación sobre el inodo queda refutada; la coincidencia del tamaño no la sustenta.
- `S33`: el ETag de dos campos no dispara la regla; el resto del JSON solo contiene avisos `013587` (cabeceras de seguridad ausentes). La [cobertura](../scans/evidencia/2026-11-26-etag-inodos-r01/S33/cobertura.stdout.txt) muestra cuatro respuestas de Nikto con ETag, así que la ausencia de aviso no se debe a falta de peticiones.

En los cuatro escenarios `stat-antes` y `stat-despues` son idénticos, y el ETag de `curl` es el mismo que registró el servidor para las peticiones de Nikto. Los cuatro JSON contienen además cinco avisos `013587` cada uno; no se adjudican en esta tanda.

## Advertencias metodológicas

- **El inodo es el de la vista del contenedor, no el del disco del anfitrión.** Los archivos se montan con bind mount, que OrbStack expone como `virtiofs` ([`montaje`](../scans/evidencia/2026-11-26-etag-inodos-r01/S32/montaje.stdout.txt)). Dentro del contenedor el inodo es 412/417; en APFS son [236354105/236354107](../scans/evidencia/2026-11-26-etag-inodos-r01/stat-anfitrion.stdout.txt). El aviso es correcto respecto de lo que ve el servidor (`apr_stat`/`os.fstat`), que es lo que la regla afirma, pero el valor tiene poco significado para un atacante: no es el inodo del sistema de archivos real. No se probó con archivos dentro de la capa `overlayfs` de la imagen; allí también sería el inodo de la capa del contenedor.
- **`S34` es fácil de separar desde afuera.** Su «mtime» decodificado (2077) contradice `Last-Modified`, que B1 y M1 pueden ver. Sirve como primer negativo, pero no mide la capacidad de M1 en casos ambiguos.
- **Los dos grupos comparten archivo dentro de cada grupo** (`S32`/`S33` inodo 412, `S34`/`S35` inodo 417), porque montan la misma portada. No afecta la adjudicación, que es por instancia, pero ninguna variable de M1 debe usar el escenario hermano.
- **Una sola corrida y un solo anfitrión.** No se repitió en Debian como las tandas anteriores, y el formato horario del mensaje depende de la zona horaria del escáner.
- La etiqueta es una **propuesta**: falta incorporarla al manifiesto y a `data/` (no se tocaron `parser/`, `verification/` ni `data/`).

Con esta tanda, el primer `DESCARTADO` del proyecto proviene de un error de la heurística del escáner, emparejado con un acierto en la misma base (`S35`).
