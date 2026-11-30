# Tanda de ETag que filtra inodos: S32–S35 y S45

Nikto 2.6.1 incluye la comprobación `999984` (referencia `CVE-2003-1418`) en `nikto_headers.plugin`. Corre en el hook `postfetch`, o sea, sobre **cada respuesta** que obtiene el motor, no sobre una ruta fija. Si la cabecera `ETag` contiene `-` y, después de quitar las comillas, se divide en exactamente tres campos, Nikto informa `<uri>: Server may leak inodes via ETags, header found with file <uri>, inode: X, size: Y, mtime: Z`. Si los tres campos son hexadecimales de hasta 14 caracteres, los decodifica como inodo, tamaño y mtime en microsegundos (toma los 10 primeros dígitos decimales como segundos y los muestra con `localtime` del escáner). Informa una sola vez por `host:puerto`: la primera respuesta con un ETag de tres campos. La heurística no comprueba que el primer campo sea un inodo; solo cuenta guiones. Los resultados observados están en los reportes de [`r01`](../results/2026-11-26-etag-inodos.md) (macOS) y [`r02`](../results/2026-11-27-etag-inodos-r02.md) (VM Debian).

## Matriz

| Origen | Afirmación y alcance | Grupo | Control independiente y referencia | Evidencia por método |
| --- | --- | --- | --- | --- |
| Nikto `999984`; conservar JSON, `id`, `msg`, `method`, `url` y la línea de `-Plugins`. | El ETag de `<url>` en la instancia HTTP concreta contiene el inodo del archivo servido (y su tamaño y mtime), con los valores literales del mensaje. | Apache: `S32`–`S33`. | `curl --head` de la misma ruta para fijar el ETag. Referencia: `stat` del archivo servido **dentro del contenedor** (inodo, tamaño, mtime), `FileETag` efectivo y registro con `%f` que vincula la petición de Nikto con el archivo. | B0 acepta el aviso. B1 y M1 ven solo HTTP: el ETag, `Content-Length`, `Last-Modified` y `Server`. La referencia agrega `stat`, configuración y registro. |
| Mismo aviso nativo y alcance para una aplicación propia. | Misma afirmación. | App Python stdlib: `S34`, `S35` y `S45` (solo `r02`). | Mismo control HTTP. Referencia: `stat` dentro del contenedor, variables `ETAG_ESQUEMA`/`APP_COMPILACION`, hash del código y registro de la app con el ETag emitido. | Mismas observaciones externas para B1 y M1. |

- `SUSTENTADO`: Nikto emite `999984`; el ETag observado por `curl` en la misma ruta es el del mensaje; el primer campo decodificado coincide con el inodo de `stat` del archivo que el registro vincula con la petición, y la configuración efectiva explica que el ETag incluya el inodo.
- `DESCARTADO`: Nikto emite `999984`; el ETag es el mismo, pero el primer campo no coincide con el inodo de `stat` y la configuración o el código muestran que el ETag se deriva de otra cosa (versión, hash). Una coincidencia parcial de otro campo (por ejemplo, el tamaño) no alcanza para sustentar la afirmación sobre el inodo.
- `INDETERMINADO`: hay aviso, pero no se puede vincular a un archivo concreto (ruta generada dinámicamente, ETag distinto entre el aviso y el control, `stat` no disponible) o el archivo cambió entre el aviso y el control (`stat-antes` ≠ `stat-despues`).
- **Sin aviso:** registrar la condición y la cobertura aparte (`S33`). No se genera una fila de verificación.

### Qué queda dentro y fuera de M1

Variables externas admisibles para M1 (todas visibles por HTTP): el texto del aviso, el ETag literal, la cantidad y forma de los campos (hexadecimal o no, longitud), la coherencia del segundo campo con `Content-Length` y del tercero con `Last-Modified`, la cabecera `Server` y si el ETag cambia entre rutas o peticiones. Estas variables permiten sospechar, no comprobar: un inodo no tiene contraparte externa.

Reservado para la adjudicación y **excluido de M1**: `stat` (inodo, tamaño, mtime), `FileETag` efectivo, variables y código de la app, registros con `%f`, identificador de escenario, puerto, nombres de servicio y la etiqueta. En particular, la coincidencia entre el primer campo y `stat -c %i` es el criterio de referencia; usarla como variable de M1 sería una fuga.

Advertencia de diseño: el mtime de `S34` decodificado por Nikto cae en 2077 y no coincide con `Last-Modified`; un M1 que use esa coherencia separará este par con facilidad. `S45` es el negativo difícil: su ETag de versión lleva el tamaño y el mtime reales, así que es indistinguible de `S35` desde afuera salvo por el valor del primer campo. Se espera que B1 confirme `S45` (error buscado) y que la referencia lo descarte.

## Escenarios de laboratorio

| ID | Grupo | Puerto local | Configuración | ETag esperado para `/` | Etiqueta esperada |
| --- | --- | ---: | --- | --- | --- |
| `S32` | Apache | 18132 | `FileETag INode MTime Size` | `"inodo-tamaño-mtime"` (3 campos) | `SUSTENTADO` |
| `S33` | Apache | 18133 | `FileETag MTime Size` (predeterminado, explícito) | `"tamaño-mtime"` (2 campos) | Sin aviso |
| `S34` | App Python | 18134 | `ETAG_ESQUEMA=compilacion`, `APP_COMPILACION=2611` | `"2611-<longitud hex>-<crc32 hex>"` | `DESCARTADO` |
| `S35` | App Python | 18135 | `ETAG_ESQUEMA=inodo` | `"<inodo hex>-<tamaño hex>-<mtime µs hex>"` | `SUSTENTADO` |
| `S45` | App Python | 18145 | `ETAG_ESQUEMA=compilacion-stat`, `APP_COMPILACION=2645` | `"a55-<tamaño hex>-<mtime µs hex>"` (`0xa55` = 2645) | `DESCARTADO` (B1 confirma) |

Cada grupo sirve la misma portada en sus dos escenarios, montada de solo lectura desde [`lab/etag-inodos/`](../lab/etag-inodos/). Apache usa `httpd:2.4.71-alpine` sin `mod_deflate` (para que no se agregue `-gzip` al ETag). La app usa `python:3.14-alpine` y [`servidor.py`](../lab/etag-inodos/app/servidor.py), que solo atiende `/` y `/index.html`, envía `Last-Modified` y responde `404` sin ETag al resto. El ETag de `S34` imita el de una aplicación que versiona sus recursos con número de compilación, longitud y CRC32 del cuerpo. El de `S45` usa el número de compilación en hexadecimal como primer campo y el tamaño y el mtime reales de `os.fstat` (los mismos que `Content-Length` y `Last-Modified`); los esquemas de `S34` y `S35` no cambiaron. La referencia lo descarta si `APP_COMPILACION` en hexadecimal es el primer campo y no coincide con `stat %i`.

Nikto se limita con `-Plugins 'headers;report_json'` (verificado con `-list-plugins`), sin `tests`. El [script de adquisición](../scans/adquirir-etag-inodos.sh) archiva, según [la regla de evidencia](../README.md#evidencia), versiones, `nikto.conf`, hashes de insumos, el fragmento literal de la regla, imágenes y digests en la raíz de la corrida, y por escenario la configuración efectiva, el montaje, `stat` antes y después de Nikto, `curl --head` de `/` y `/index.html`, el JSON nativo, el registro y las peticiones de Nikto que recibieron ETag.

## Corrida `r02` en la VM Debian

`S45` se agregó en `r02`; `S32`–`S35` son réplicas de `r01` con la misma unidad (`<escenario>·etag-3-campos`), así que `r02` no agrega grupos ni unidades independientes para ellos.

| Aspecto | `r01` | `r02` |
| --- | --- | --- |
| Anfitrión | macOS, Docker de OrbStack (`linux/arm64`) | Debian 13 arm64 (VM), Docker 29.10.0, Compose v5.8.0, almacén de imágenes de containerd |
| Montaje de la portada | bind mount sobre `virtiofs` | bind mount sobre `ext4` (`/dev/vda3`) |
| Inodo anfitrión → contenedor | APFS 236354105/236354107 → 412/417 (no coinciden) | ext4 1576988/1576996 → 1576988/1576996 (coinciden, mismo `dispositivo=65027`) |
| Nikto | 2.6.1 de Homebrew, `/opt/homebrew/etc/nikto.conf` | 2.6.1 desde `~/.local/share/nikto-2.6.1/program`, copia temporal de `nikto.conf.default` con `UPDATES=no` y rutas explícitas (archivada como `nikto.conf.txt`) |
| Límite de tiempo, hash, `stat` del anfitrión | `perl alarm`, `sha256sum`, `stat -f` | `timeout`, `sha256sum`, `stat -c` |
| Zona horaria del escáner | `GMT-3` | `GMT-5` (cambia solo la hora que imprime Nikto) |
| Imágenes | `httpd@sha256:32bd06…`, `python@sha256:5862d9…` | mismos digests de repositorio |
| mtime de la portada | con fracción de segundo | segundos enteros (la copia con `tar` no conserva la fracción) |

**Decisión sobre el montaje.** Se mantuvo el bind mount de solo lectura en vez de copiar la portada dentro de la imagen (`overlayfs`). Lo que se compara no cambiaría (primer campo del ETag contra `stat %i` dentro del contenedor), pero con la copia en la imagen se pierden dos cosas: el inodo del anfitrión deja de ser comparable, porque el archivo vive en una instantánea de containerd (`/var/lib/containerd/...`) que el usuario del laboratorio no puede leer sin `sudo`, y `r02` deja de ser una réplica de `r01` (cambiarían a la vez el anfitrión y el origen del archivo). En Debian el bind mount ya no pasa por `virtiofs`, así que el inodo que filtra el ETag es el inodo real del disco del anfitrión; eso resuelve la advertencia de `r01`. `overlayfs` sigue sin probarse.

El [script](../scans/adquirir-etag-inodos.sh) es el mismo en ambos sistemas: detecta `timeout`/`perl alarm`, `sha256sum`/`shasum` y `stat -c`/`stat -f`, y toma Nikto de `NIKTO_BIN`, `NIKTO_CONF` y `NIKTO_DIR`. Los controles por escenario no cambiaron respecto de `r01`.
