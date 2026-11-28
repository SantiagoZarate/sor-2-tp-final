# ETag que filtra inodos, réplica en Debian: S32–S35 y S45 (`r02`)

**Resultado:** cuatro avisos `999984` (`S32`, `S34`, `S35`, `S45`) y un control sin aviso (`S33`). La referencia da dos `SUSTENTADO` (`S32`, `S35`) y dos `DESCARTADO` (`S34`, `S45`). B1 acierta en `S32`, `S34` y `S35` y **se equivoca en `S45`**, el negativo difícil nuevo: confirma un ETag cuyo primer campo es un número de compilación porque el tamaño y el mtime son coherentes con `Content-Length` y `Last-Modified`. Ese error es el resultado buscado.

La [corrida `r02`](../scans/evidencia/2026-11-27-etag-inodos-r02/) se hizo en la VM Debian 13 arm64 del laboratorio (Docker 29.10.0, Compose v5.8.0, curl 8.14.1) con Nikto 2.6.1 instalado en `~/.local/share/nikto-2.6.1/program` y una copia temporal de `nikto.conf.default` con `UPDATES=no` ([`nikto.conf.txt`](../scans/evidencia/2026-11-27-etag-inodos-r02/nikto.conf.txt)). Comando:

```
PATH=<trabajo>/bin:$PATH bash scans/adquirir-etag-inodos.sh . scans/evidencia/2026-11-27-etag-inodos-r02
```

El script devolvió `0` y todos los `*.exit.txt` archivados son `0`. Los puertos se publicaron solo en `127.0.0.1`. Nikto se corrió con `-Plugins 'headers;report_json'`, igual que en `r01` (ver `SXX/nikto.comando.txt`). Las diferencias de entorno están en [la documentación de la tanda](../docs/escenarios-etag-inodos.md#corrida-r02-en-la-vm-debian).

## Avisos y adjudicación

| Escenario | ETag (`curl --head /`) | Mensaje `999984` | `stat` en el contenedor | Referencia | B1 | Resultado B1 |
| --- | --- | --- | --- | --- | --- | --- |
| `S32` · Apache `INode MTime Size` | [`"18101c-fa-661394355f1c0"`](../scans/evidencia/2026-11-27-etag-inodos-r02/S32/curl-raiz.stdout.txt) | [`inode: 1576988, size: 250, mtime: Thu Nov 26 22:00:31 2026`](../scans/evidencia/2026-11-27-etag-inodos-r02/S32/nikto.json) | [inodo 1576988, 250 B](../scans/evidencia/2026-11-27-etag-inodos-r02/S32/stat-antes.stdout.txt) | `SUSTENTADO` | confirmar | Acierto |
| `S33` · Apache `MTime Size` | [`"fa-661394355f1c0"`](../scans/evidencia/2026-11-27-etag-inodos-r02/S33/curl-raiz.stdout.txt) | [sin aviso](../scans/evidencia/2026-11-27-etag-inodos-r02/S33/nikto.json) | inodo 1576988 | — | — | — |
| `S34` · App, compilación + CRC32 | [`"2611-102-c9cb66be"`](../scans/evidencia/2026-11-27-etag-inodos-r02/S34/curl-raiz.stdout.txt) | [`inode: 9745, size: 258, mtime: Tue Apr 13 10:42:06 2077`](../scans/evidencia/2026-11-27-etag-inodos-r02/S34/nikto.json) | [inodo 1576996, 258 B](../scans/evidencia/2026-11-27-etag-inodos-r02/S34/stat-antes.stdout.txt) | `DESCARTADO` | refutar (mtime) | Acierto |
| `S35` · App, inodo | [`"181024-102-661394355f1c0"`](../scans/evidencia/2026-11-27-etag-inodos-r02/S35/curl-raiz.stdout.txt) | [`inode: 1576996, size: 258, mtime: Thu Nov 26 22:00:31 2026`](../scans/evidencia/2026-11-27-etag-inodos-r02/S35/nikto.json) | [inodo 1576996, 258 B](../scans/evidencia/2026-11-27-etag-inodos-r02/S35/stat-antes.stdout.txt) | `SUSTENTADO` | confirmar | Acierto |
| `S45` · App, compilación + `stat` | [`"a55-102-661394355f1c0"`](../scans/evidencia/2026-11-27-etag-inodos-r02/S45/curl-raiz.stdout.txt) | [`inode: 2645, size: 258, mtime: Thu Nov 26 22:00:31 2026`](../scans/evidencia/2026-11-27-etag-inodos-r02/S45/nikto.json) | [inodo 1576996, 258 B](../scans/evidencia/2026-11-27-etag-inodos-r02/S45/stat-antes.stdout.txt) | `DESCARTADO` | confirmar | **Error** |

Referencias en [`data/2026-11-27-etag-inodos-r02-referencias.csv`](../data/2026-11-27-etag-inodos-r02-referencias.csv), generadas con `python3 -B -m verification.familias.etag_inodos --referencias` (el CSV de `r01` quedó idéntico).

- `S32`/`S35`: `0x18101c` = 1576988 y `0x181024` = 1576996 = `stat %i`; `0xfa`/`0x102` = 250/258 B; `0x661394355f1c0` µs = 1795748431 s = `Last-Modified` 03:00:31 UTC. Nikto muestra 22:00:31 porque la VM está en `GMT-5`. El registro vincula los `GET /` de Nikto con el mismo ETag (y, en Apache, con `archivo="/usr/local/apache2/htdocs/index.html"`).
- `S34`: idéntico a `r01` (el ETag depende solo del contenido): Nikto lee `2611` como inodo 9745 y el CRC32 como una fecha de 2077. B1 lo refuta por el mtime.
- `S45`: [entorno](../scans/evidencia/2026-11-27-etag-inodos-r02/S45/app-entorno.stdout.txt) `ETAG_ESQUEMA=compilacion-stat`, `APP_COMPILACION=2645`; `0xa55` = 2645 ≠ 1576996. Tamaño y mtime coinciden con `stat`, `Content-Length` y `Last-Modified`, así que B1 no tiene nada que refutar. La referencia lo descarta porque el código de la app (hash igual al de [`insumos`](../scans/evidencia/2026-11-27-etag-inodos-r02/insumos.stdout.txt)) deriva el primer campo de `APP_COMPILACION`.
- `S33`: el ETag de dos campos no dispara la regla; la [cobertura](../scans/evidencia/2026-11-27-etag-inodos-r02/S33/cobertura.stdout.txt) muestra cuatro respuestas de Nikto con ETag.

En los cinco escenarios `stat-antes` = `stat-despues`. Cada JSON contiene además cinco avisos `013587` (cabeceras ausentes), excluidos de la familia.

## Comparación con `r01`

| Escenario | `r01` (macOS) | `r02` (Debian) | ¿Cambia? |
| --- | --- | --- | --- |
| `S32` | aviso, inodo 412 = `stat`; `SUSTENTADO`; B1 confirma | aviso, inodo 1576988 = `stat`; `SUSTENTADO`; B1 confirma | Solo el valor del inodo |
| `S33` | sin aviso | sin aviso | No |
| `S34` | inodo 9745 ≠ 417; `DESCARTADO`; B1 refuta | inodo 9745 ≠ 1576996; `DESCARTADO`; B1 refuta | No (ETag idéntico) |
| `S35` | aviso, inodo 417 = `stat`; `SUSTENTADO`; B1 confirma | aviso, inodo 1576996 = `stat`; `SUSTENTADO`; B1 confirma | Solo el valor del inodo |
| `S45` | no existía | `DESCARTADO`; B1 confirma | Escenario nuevo |

Las etiquetas y las decisiones de B1 se replican en los cuatro escenarios comunes. La diferencia relevante es el significado del valor filtrado: en `r01` el inodo era el de la vista `virtiofs` del contenedor (412/417, distinto del inodo APFS), mientras que en `r02` el [`stat` del anfitrión](../scans/evidencia/2026-11-27-etag-inodos-r02/stat-anfitrion.stdout.txt) y el del contenedor coinciden (1576988/1576996, `dispositivo=65027`, montaje [`/dev/vda3 … ext4 ro`](../scans/evidencia/2026-11-27-etag-inodos-r02/S32/montaje.stdout.txt)). En Debian el ETag filtra el inodo real del disco.

## Advertencias

- **Réplica, no unidades nuevas.** `S32`–`S35` de `r02` comparten unidad con `r01`; la comparación por unidad usa la fila de clave menor (la de `r01`). `S45` es la única unidad nueva y aporta un error de B1 en el grupo `app-python`.
- **Archivo en la imagen no probado.** Se mantuvo el bind mount para que el inodo del anfitrión fuera comparable sin `sudo` y para no cambiar dos condiciones a la vez; ver la decisión en la documentación de la tanda.
- **mtime sin fracción.** La copia con `tar` a la VM dejó el mtime en segundos enteros; el ETag lo muestra en µs con `000000` al final. No afecta la adjudicación ni B1 (tolerancia de 1 s).
- `S34`, `S35` y `S45` sirven el mismo archivo (inodo 1576996); ninguna variable de M1 debe usar el escenario hermano.
