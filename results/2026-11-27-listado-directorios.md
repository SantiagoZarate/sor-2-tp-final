# Piloto de listado de directorios: S14–S19

**Resultado:** tres avisos literales de Nikto, los tres `SUSTENTADO`. Los otros tres escenarios fueron evaluados y no emitieron aviso. La tanda aporta tres casos de verificación de grupos distintos y ningún `DESCARTADO`.

Se ejecutó en Debian con Nikto 2.6.1. El [script de adquisición](../scans/adquirir-listado-directorios.sh) cargó una copia literal de la [regla `003012`](../scans/evidencia/2026-11-27-listado-directorios-r02/regla.stdout.txt) en una base temporal de una sola regla, con los plugins nativos `tests` y `report_json`. El alcance fue `GET /docs/` en los seis puertos publicados solo en `127.0.0.1`. Los registros de acceso muestran las solicitudes de inicialización a `/` y la comprobación a `/docs/`. Esta corrida no mide la cobertura de una adquisición completa de Nikto.

## Condición observada y resultado de Nikto

| Escenario | Control independiente de `GET /docs/` | Reporte nativo | Referencia del aviso |
| --- | --- | --- | --- |
| `S14` · Nginx | [`200`, enumera archivos](../scans/evidencia/2026-11-27-listado-directorios-r02/S14/curl.cuerpo.html); [`autoindex on` efectivo](../scans/evidencia/2026-11-27-listado-directorios-r02/S14/nginx-config.stdout.txt). | [`003012`](../scans/evidencia/2026-11-27-listado-directorios-r02/S14/nikto.json) | `SUSTENTADO` |
| `S15` · Nginx | [`403`](../scans/evidencia/2026-11-27-listado-directorios-r02/S15/curl.stdout.txt); [`autoindex off` efectivo](../scans/evidencia/2026-11-27-listado-directorios-r02/S15/nginx-config.stdout.txt). | [Sin aviso](../scans/evidencia/2026-11-27-listado-directorios-r02/S15/nikto.json) | — |
| `S16` · Apache | [`200`, enumera archivos](../scans/evidencia/2026-11-27-listado-directorios-r02/S16/curl.cuerpo.html); [cargó](../scans/evidencia/2026-11-27-listado-directorios-r02/S16/apache-includes.stdout.txt) la [variante con `Options +Indexes`](../scans/evidencia/2026-11-27-listado-directorios-r02/S16/apache-variante.stdout.txt). | [`003012`](../scans/evidencia/2026-11-27-listado-directorios-r02/S16/nikto.json) | `SUSTENTADO` |
| `S17` · Apache | [`403`](../scans/evidencia/2026-11-27-listado-directorios-r02/S17/curl.stdout.txt); [cargó](../scans/evidencia/2026-11-27-listado-directorios-r02/S17/apache-includes.stdout.txt) la [variante con `Options -Indexes`](../scans/evidencia/2026-11-27-listado-directorios-r02/S17/apache-variante.stdout.txt). | [Sin aviso](../scans/evidencia/2026-11-27-listado-directorios-r02/S17/nikto.json) | — |
| `S18` · Python | [`200`, enumera archivos](../scans/evidencia/2026-11-27-listado-directorios-r02/S18/curl.cuerpo.html); el [árbol servido](../scans/evidencia/2026-11-27-listado-directorios-r02/S18/arbol.stdout.txt) no tiene `index.html`. | [`003012`](../scans/evidencia/2026-11-27-listado-directorios-r02/S18/nikto.json) | `SUSTENTADO` |
| `S19` · Python | [`200`, página fija](../scans/evidencia/2026-11-27-listado-directorios-r02/S19/curl.cuerpo.html); el [árbol servido](../scans/evidencia/2026-11-27-listado-directorios-r02/S19/arbol.stdout.txt) incluye `index.html`. | [Sin aviso](../scans/evidencia/2026-11-27-listado-directorios-r02/S19/nikto.json) | — |

En los tres positivos, el texto exacto fue `Directory indexing found.`. El caso `S19` muestra por qué `200` no basta para decidir si hubo listado. La referencia solo adjudica si el servidor enumeró el directorio; los archivos eran públicos de ejemplo.

- [Avisos adjudicados](../data/2026-11-27-listado-directorios-nikto.csv): tres filas de verificación.
- [Condiciones y cobertura](../data/2026-11-27-listado-directorios-condiciones.csv): los seis controles, con enlaces a los registros de acceso.
- [Evidencia aceptada, `r02`](../scans/evidencia/2026-11-27-listado-directorios-r02/): reportes, comandos, salidas, estados de retorno, configuración y digests de imágenes.
- [Primer intento, `r01`](../scans/evidencia/2026-11-27-listado-directorios-r01/): se guardaron los controles HTTP. Nikto rechazó `-no404` aunque su propia ayuda lo anunciaba y retornó `0` sin emitir reportes. Esa corrida no se incluyó en el manifiesto ni se interpretó como ausencia de hallazgos.

Con esta tanda hay **21 afirmaciones literales adjudicadas, todas sustentadas**. Todavía faltan avisos refutados de grupos independientes para evaluar M1 con ambas clases; la [alternativa de cookies](../docs/escenarios-ampliacion-dataset.md#alternativas-para-la-tanda-siguiente) es la siguiente familia candidata.
