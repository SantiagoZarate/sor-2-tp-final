# Primera corrida de verificación de cabeceras

**Resultado:** 3 hallazgos `SUSTENTADO`, 0 `DESCARTADO` y 0 `INDETERMINADO`. Los otros 3 escenarios fueron controles sin aviso. Los seis devolvieron `HTTP/1.1 200 OK` en `GET /`.

| ID | Puerto | Cabecera examinada | Aviso de la auditoría | Evidencia HTTP | Etiqueta |
| --- | ---: | --- | --- | --- | --- |
| `S01` | 18081 | `X-Content-Type-Options` | Ausente | [No se recibió](../scans/evidencia/2026-11-21-cabeceras/s01.http.txt) | `SUSTENTADO` |
| `S02` | 18082 | `X-Content-Type-Options` | Sin aviso | [`nosniff`](../scans/evidencia/2026-11-21-cabeceras/s02.http.txt) | — |
| `S03` | 18083 | `Referrer-Policy` | Ausente | [No se recibió](../scans/evidencia/2026-11-21-cabeceras/s03.http.txt) | `SUSTENTADO` |
| `S04` | 18084 | `Referrer-Policy` | Sin aviso | [`no-referrer`](../scans/evidencia/2026-11-21-cabeceras/s04.http.txt) | — |
| `S05` | 18085 | `Content-Security-Policy` | Ausente | [No se recibió](../scans/evidencia/2026-11-21-cabeceras/s05.http.txt) | `SUSTENTADO` |
| `S06` | 18086 | `Content-Security-Policy` | Sin aviso | [`default-src 'self'`](../scans/evidencia/2026-11-21-cabeceras/s06.http.txt) | — |

En `S01`, `S03` y `S05`, el aviso coincide con el `GET` independiente de `curl` y con la configuración de Nginx: la cabecera examinada no está entre las directivas `add_header` del escenario. En los controles, `curl` sí la recibió y no hubo un aviso que refutar. Confirmar la ausencia no demuestra una vulnerabilidad explotable.

## Procedimiento y evidencia

La corrida se hizo el 21 de noviembre de 2026 entre las 03:04 y las 03:06 UTC desde la VM Debian ARM64. Se usó `nginx:1.30.7-alpine` con [los seis servicios de Compose](../lab/nginx-escenarios/compose.yaml), publicados solo en el loopback de Debian.

1. `docker compose up -d` y `docker compose ps` desde el directorio del laboratorio.
2. Para cada escenario, `docker compose exec -T <servicio> nginx -T`, `docker compose port <servicio> 80` y `curl -sS --max-time 10 -D <archivo> -o /dev/null http://127.0.0.1:<puerto>/`. Cada salida se guardó en [`scans/evidencia/2026-11-21-cabeceras/`](../scans/evidencia/2026-11-21-cabeceras/).
3. `python3 scans/auditar-cabeceras.py` en Debian (se ejecutó una copia del archivo). Esta [auditoría HTTP](../scans/auditar-cabeceras.py) solo hace `GET /` en los seis puertos y emite un aviso por cada cabecera examinada que no aparece. Se conservó el [JSON original](../scans/evidencia/2026-11-21-cabeceras/avisos-auditoria.json).

**Alcance:** los avisos de esta corrida son reales, pero provienen de la auditoría HTTP propia, no de Nikto ni de Nmap. No cuentan como adquisición de esas herramientas para la consigna, ni como una evaluación de B0, B1 o M1. No se incluyeron ejemplos sintéticos para completar clases.
