# Tanda de ETag que filtra inodos: S32–S35

Nikto 2.6.1 incluye la comprobación `999984` (referencia `CVE-2003-1418`) en `nikto_headers.plugin`. Corre en el hook `postfetch`, o sea, sobre **cada respuesta** que obtiene el motor, no sobre una ruta fija. Si la cabecera `ETag` contiene `-` y, después de quitar las comillas, se divide en exactamente tres campos, Nikto informa `<uri>: Server may leak inodes via ETags, header found with file <uri>, inode: X, size: Y, mtime: Z`. Si los tres campos son hexadecimales de hasta 14 caracteres, los decodifica como inodo, tamaño y mtime en microsegundos (toma los 10 primeros dígitos decimales como segundos y los muestra con `localtime` del escáner). Informa una sola vez por `host:puerto`: la primera respuesta con un ETag de tres campos. La heurística no comprueba que el primer campo sea un inodo; solo cuenta guiones. Los resultados observados están en el [reporte de la corrida](../results/2026-11-26-etag-inodos.md).

## Matriz

| Origen | Afirmación y alcance | Grupo | Control independiente y referencia | Evidencia por método |
| --- | --- | --- | --- | --- |
| Nikto `999984`; conservar JSON, `id`, `msg`, `method`, `url` y la línea de `-Plugins`. | El ETag de `<url>` en la instancia HTTP concreta contiene el inodo del archivo servido (y su tamaño y mtime), con los valores literales del mensaje. | Apache: `S32`–`S33`. | `curl --head` de la misma ruta para fijar el ETag. Referencia: `stat` del archivo servido **dentro del contenedor** (inodo, tamaño, mtime), `FileETag` efectivo y registro con `%f` que vincula la petición de Nikto con el archivo. | B0 acepta el aviso. B1 y M1 ven solo HTTP: el ETag, `Content-Length`, `Last-Modified` y `Server`. La referencia agrega `stat`, configuración y registro. |
| Mismo aviso nativo y alcance para una aplicación propia. | Misma afirmación. | App Python stdlib: `S34`–`S35`. | Mismo control HTTP. Referencia: `stat` dentro del contenedor, variables `ETAG_ESQUEMA`/`APP_COMPILACION`, hash del código y registro de la app con el ETag emitido. | Mismas observaciones externas para B1 y M1. |

- `SUSTENTADO`: Nikto emite `999984`; el ETag observado por `curl` en la misma ruta es el del mensaje; el primer campo decodificado coincide con el inodo de `stat` del archivo que el registro vincula con la petición, y la configuración efectiva explica que el ETag incluya el inodo.
- `DESCARTADO`: Nikto emite `999984`; el ETag es el mismo, pero el primer campo no coincide con el inodo de `stat` y la configuración o el código muestran que el ETag se deriva de otra cosa (versión, hash). Una coincidencia parcial de otro campo (por ejemplo, el tamaño) no alcanza para sustentar la afirmación sobre el inodo.
- `INDETERMINADO`: hay aviso, pero no se puede vincular a un archivo concreto (ruta generada dinámicamente, ETag distinto entre el aviso y el control, `stat` no disponible) o el archivo cambió entre el aviso y el control (`stat-antes` ≠ `stat-despues`).
- **Sin aviso:** registrar la condición y la cobertura aparte (`S33`). No se genera una fila de verificación.

### Qué queda dentro y fuera de M1

Variables externas admisibles para M1 (todas visibles por HTTP): el texto del aviso, el ETag literal, la cantidad y forma de los campos (hexadecimal o no, longitud), la coherencia del segundo campo con `Content-Length` y del tercero con `Last-Modified`, la cabecera `Server` y si el ETag cambia entre rutas o peticiones. Estas variables permiten sospechar, no comprobar: un inodo no tiene contraparte externa.

Reservado para la adjudicación y **excluido de M1**: `stat` (inodo, tamaño, mtime), `FileETag` efectivo, variables y código de la app, registros con `%f`, identificador de escenario, puerto, nombres de servicio y la etiqueta. En particular, la coincidencia entre el primer campo y `stat -c %i` es el criterio de referencia; usarla como variable de M1 sería una fuga.

Advertencia de diseño: el mtime de `S34` decodificado por Nikto cae en 2077 y no coincide con `Last-Modified`; un M1 que use esa coherencia separará este par con facilidad. Un caso refutado más difícil sería un ETag de versión cuyos campos imiten un mtime plausible.

## Escenarios de laboratorio

| ID | Grupo | Puerto local | Configuración | ETag esperado para `/` | Etiqueta esperada |
| --- | --- | ---: | --- | --- | --- |
| `S32` | Apache | 18132 | `FileETag INode MTime Size` | `"inodo-tamaño-mtime"` (3 campos) | `SUSTENTADO` |
| `S33` | Apache | 18133 | `FileETag MTime Size` (predeterminado, explícito) | `"tamaño-mtime"` (2 campos) | Sin aviso |
| `S34` | App Python | 18134 | `ETAG_ESQUEMA=compilacion`, `APP_COMPILACION=2611` | `"2611-<longitud hex>-<crc32 hex>"` | `DESCARTADO` |
| `S35` | App Python | 18135 | `ETAG_ESQUEMA=inodo` | `"<inodo hex>-<tamaño hex>-<mtime µs hex>"` | `SUSTENTADO` |

Cada grupo sirve la misma portada en sus dos escenarios, montada de solo lectura desde [`lab/etag-inodos/`](../lab/etag-inodos/). Apache usa `httpd:2.4.71-alpine` sin `mod_deflate` (para que no se agregue `-gzip` al ETag). La app usa `python:3.14-alpine` y [`servidor.py`](../lab/etag-inodos/app/servidor.py), que solo atiende `/` y `/index.html`, envía `Last-Modified` y responde `404` sin ETag al resto. El ETag de `S34` imita el de una aplicación que versiona sus recursos con número de compilación, longitud y CRC32 del cuerpo.

Nikto se limita con `-Plugins 'headers;report_json'` (verificado con `-list-plugins`), sin `tests`. El [script de adquisición](../scans/adquirir-etag-inodos.sh) archiva, según [`AGENTS.md`](../AGENTS.md), versiones, `nikto.conf`, hashes de insumos, el fragmento literal de la regla, imágenes y digests en la raíz de la corrida, y por escenario la configuración efectiva, el montaje, `stat` antes y después de Nikto, `curl --head` de `/` y `/index.html`, el JSON nativo, el registro y las peticiones de Nikto que recibieron ETag.
