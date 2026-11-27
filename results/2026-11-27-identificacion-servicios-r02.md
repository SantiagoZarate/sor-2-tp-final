# Identificación de servicios, r02 en Debian (S40–S44 y S46)

**Réplica de r01:** la corrida [`2026-11-27-identificacion-servicios-r02`](../scans/evidencia/2026-11-27-identificacion-servicios-r02/) repite la de [r01](2026-11-26-identificacion-servicios.md) (S40–S44) en la VM Debian del laboratorio y agrega `S46`. Las etiquetas salen de [`identificacion_servicios.py`](../verification/familias/identificacion_servicios.py) con las [reglas de adjudicación](../verification/reglas-adjudicacion.md) y están en [`data/2026-11-27-identificacion-servicios-r02-referencias.csv`](../data/2026-11-27-identificacion-servicios-r02-referencias.csv). La comparación B0/B1 está en [`comparacion-familias.md`](comparacion-familias.md).

## Entorno

- Debian 13 arm64, Docker 29.10.0 y Compose v5.8.0.
- **Nmap 7.95**, el paquete de Debian, local. En r01 se usó 7.98 en contenedor. Nmap escanea la IP del contenedor en la red bridge de Compose, con el puerto interno 80 o 3306. Por ejemplo, `S46` → `172.23.0.2:80`.
- Nikto 2.6.1 desde el tarball, con el plugin `outdated`.
- Todos los códigos de retorno de la corrida son `0`. Los detalles de entorno están en [`entorno.txt`](../scans/evidencia/2026-11-27-identificacion-servicios-r02/entorno.txt).

## Escenario nuevo: S46

`S46` es el banner falso **difícil**. `S41` se distinguía desde afuera porque respondía HTTP/1.0 sin `ETag`. En cambio, `S46` es OpenResty con `server_tokens off` y `more_set_headers "Server: Apache/2.4.49 (Unix)"` ([configuración](../lab/identificacion-servicios/openresty/nginx.conf)). Responde HTTP/1.1 con `ETag`, `Accept-Ranges: bytes`, `Last-Modified` y `Content-Length`, y sirve la misma página que `S40`.

Nmap `-sV` lo identificó como `Apache httpd` `2.4.49`, con `method="probed"` y `conf="10"`. Nikto emitió `600050` («Apache/2.4.49 appears to be outdated»). Por lo tanto, el sondeo de Nmap tampoco distingue el banner cuidado.

## Resultado

| Escenario | Afirmaciones | Referencia | B1 |
| --- | --- | --- | --- |
| S40 (httpd 2.4.49 real) | Nombre (tabla y sondeo), producto, versión, `600050` | `SUSTENTADO` | Confirma (acierto) |
| S41 (Python con banner falso) | Nombre (tabla y sondeo) | `SUSTENTADO` | Confirma (acierto) |
| S41 | Producto, versión, `600050` | `DESCARTADO` | Confirma (**error**, igual que en r01) |
| S42 (Python en 3306) | `mysql` por tabla | `DESCARTADO` | Refuta (acierto) |
| S42 | Nombre por sondeo, producto, versión | `SUSTENTADO` | Confirma (acierto) |
| S43 (servicio mudo en 3306) | `mysql` por tabla (dos XML) | `DESCARTADO` | Revisar (abstención) |
| S44 (MariaDB 11.4.13) | Nombre (tabla y sondeo), producto, versión | `SUSTENTADO` | Confirma (acierto) |
| S46 (OpenResty con banner Apache) | Nombre (tabla y sondeo) | `SUSTENTADO` | Confirma (acierto) |
| S46 | Producto, versión, `600050` | `DESCARTADO` | Confirma (**error buscado**) |

En S40–S44, r02 reproduce las etiquetas y las decisiones de B1 de r01. La única diferencia es la versión de Nmap. `S46` agrega tres unidades: nombre por tabla, sondeo y banner.

## Advertencias

- **Copia a la VM:** al copiar `lab/` a la VM viajaron archivos AppleDouble de macOS (`._*`). Las configuraciones se incluyen por nombre explícito, sin comodines, así que no se cargó ninguno. En esta familia solo quedó `sitio/._index.html` en el directorio servido: no lo pide ninguna sonda y no aparece en ningún aviso. Ya se borraron del directorio de trabajo de la VM. Las próximas copias tienen que hacerse con `COPYFILE_DISABLE=1 tar --no-xattrs`.
- **Agrupación:** las afirmaciones de banner de S41 y S46 están ligadas (R4), y cada escenario aporta una sola unidad de banner. Como r02 es una réplica, no suma grupos independientes.
- **Interrupción:** el subagente de esta tanda se detuvo después de traer la evidencia y generar la referencia. Este reporte y la revisión de la adjudicación se completaron aparte, sobre la misma evidencia.
