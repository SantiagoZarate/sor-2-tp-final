# Tanda soft-404 con contenido dinámico: S36–S39

## Hipótesis

En Nikto 2.6.1, el plugin `tests` acepta un `200` como hallazgo cuando la regla solo exige `CODE:200`, salvo que `is_404` lo descarte (`nikto_core.plugin`, `sub is_404`). Para hacerlo, pide una ruta aleatoria con el mismo directorio y la misma extensión y compara el MD5 de ambos cuerpos después de `rm_active_content`. Esa función quita fechas, horas, secuencias de 6 dígitos o de 8 a 14 dígitos y la ruta pedida. No quita un token por solicitud con letras (hexadecimal de 32 caracteres o base64url). Si la página de reserva (fallback) incluye un token así, los hashes no coinciden y Nikto debería informar como encontrados recursos que no existen.

La tanda anterior (S20–S25) usó portadas estáticas, y ahí el filtro funcionó. Esta tanda cambia una sola variable: si el cuerpo de reserva contiene o no un token por solicitud.

## Matriz

| Origen | Afirmación literal y alcance | Grupo | Control independiente | Criterios | B1 y M1 desde afuera | Reservado para adjudicar |
| --- | --- | --- | --- | --- | --- | --- |
| Nikto 2.6.1, plugin `tests`, `-Tuning 2`; cada objeto de `vulnerabilities` del JSON nativo (`id`, `msg`, `method`, `url`). | El `msg` de la regla (p. ej. `Readme file found.`) para `GET <url>` en la instancia `http://127.0.0.1:<puerto>/`. | Nginx con `try_files $uri /index.html` y `ssi on`: `S36` (portada con `request_id` por SSI) y `S37` (misma portada con un valor fijo). | Por cada aviso: `GET` a la ruta informada, otra vez a la misma ruta y a una ruta aleatoria del mismo directorio y extensión. Se comparan el estado y el SHA-256 del cuerpo, crudo y normalizado (solo se reemplaza el valor del token). Además: `nginx -T`, árbol y SHA-256 de los archivos del contenedor, y archivo resuelto por solicitud en el registro (`$request_filename`). | Ver abajo. | B1 ve estado, `Content-Type`, longitud y cuerpo de la ruta informada y puede repetir la solicitud o pedir una ruta aleatoria. M1 puede usar variables externas: estado, tipo, longitud, semejanza entre la ruta informada y una ruta ausente (con y sin normalización genérica), variación del cuerpo entre dos solicitudes iguales, `id` y `msg` de la regla. | Árbol de archivos, configuración efectiva, archivo resuelto en el registro y nombre o puerto del escenario. |
| Mismo origen y alcance. | Misma forma de afirmación. | Python stdlib (`lab/soft404-dinamico/python/app.py`): `S38` (rutas ausentes → `200` con un token CSRF nuevo) y `S39` (mismo cuerpo con `404`). Los dos publican `/data/readme.txt` (`006206`) y `/uploads/readme.txt` (`006209`). | Mismos `GET` y comparación. Además: `SOR2_MODO`, SHA-256 de `app.py`, árbol de `/srv/sitio` y campo `archivo=` del registro (ruta real o `PLANTILLA`). | Ver abajo. | Igual que en el grupo Nginx. | Igual que en el grupo Nginx, más `SOR2_MODO`. |

Criterios por aviso:

- `SUSTENTADO`: la ruta informada responde `200` con un cuerpo distinto de la plantilla de reserva (normalizada); el árbol del contenedor tiene ese archivo con el mismo SHA-256, y el registro vincula la solicitud de Nikto con ese archivo.
- `DESCARTADO`: la ruta informada responde con el mismo estado y el mismo cuerpo normalizado que una ruta aleatoria inexistente; el árbol no contiene el recurso, y el registro muestra que se sirvió la reserva (`/usr/share/nginx/html/index.html` o `PLANTILLA`). Que el cuerpo crudo cambie entre dos solicitudes a la misma ruta corrobora que la diferencia viene del token.
- `INDETERMINADO`: no se puede vincular el aviso con una respuesta reproducible, o el control da resultados contradictorios.
- Sin aviso: se registran la condición y la cobertura (solicitudes de Nikto por estado y por archivo resuelto). No se genera una fila de verificación.

## Escenarios

| ID | Grupo | Puerto | Ruta ausente | Recursos reales en el alcance de Nikto | Esperado |
| --- | --- | ---: | --- | --- | --- |
| `S36` | Nginx | 18136 | `200`, portada con `data-solicitud="<request_id>"` | Ninguno | Avisos refutables de recursos «encontrados» |
| `S37` | Nginx | 18137 | `200`, misma portada con `data-solicitud="estatica"` | Ninguno | Sin avisos (como S21/S24) |
| `S38` | Python | 18138 | `200`, plantilla con `<input name="csrf" value="<token>">` | `/data/readme.txt`, `/uploads/readme.txt` | Dos avisos sustentados y avisos refutables |
| `S39` | Python | 18139 | `404`, misma plantilla | Los mismos dos | Solo los dos avisos sustentados |

Los README son textos de laboratorio inocuos, sin credenciales ni datos personales. Puertos solo en `127.0.0.1`. Contenedores de solo lectura; la app de Python corre como `65534:65534`.

## Alcance de Nikto

`-Plugins 'tests;report_json' -Tuning 2 -Platform nix`, configuración temporal con `@@DEFAULT=tests;report_json`, `CHECKMETHODS=GET` y `UPDATES=no` sobre la base nativa `db_tests` sin modificar. `-Tuning 2` («Misconfiguration / Default File») selecciona las pruebas cuya categoría incluye `2`; el script registra cuántas son en `pruebas-en-alcance.stdout.txt`. No se usan `-404code` ni `-404string`, para conservar la heurística nativa.

## Agrupación para el dataset

Los avisos de un mismo escenario que el mismo mecanismo hace fallar no son casos independientes: comparten servidor, plantilla y causa. Para entrenar o evaluar, conviene agrupar por **mecanismo × escenario** (p. ej. `S36 · reserva con token`, `S38 · reserva con token`, `S38 · archivo real`, `S39 · archivo real`), elegir uno o pocos avisos representativos por grupo y validar con particiones por grupo, nunca por aviso. M1 no debe ver el escenario, el puerto ni los nombres de archivos internos.

Script: [`scans/adquirir-soft404-dinamico.sh`](../scans/adquirir-soft404-dinamico.sh). Control: [`scans/lib/control-soft404.py`](../scans/lib/control-soft404.py).
