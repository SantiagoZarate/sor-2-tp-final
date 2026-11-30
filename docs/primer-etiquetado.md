# Del aviso de Nikto a la primera tabla de etiquetas

El 21 de noviembre de 2026 verificamos la primera tanda de avisos del laboratorio A6-B. **De 15 avisos de Nikto, los 15 quedaron `SUSTENTADO`**: tres correspondían a las cabeceras que variamos y doce repetían dos ausencias comunes. No hubo `DESCARTADO` ni `INDETERMINADO`. Esta corrida muestra cómo pasar de un aviso a una etiqueta con evidencia, no cómo entrenar un modelo con esos datos.

## 1. La pregunta y las etiquetas

La pregunta fue: **¿la respuesta a `GET /` omite la cabecera que el aviso indica?** No evaluamos todo el sitio, la severidad CVSS ni si alguien podía explotar la ausencia.

La [consigna, Actividad 4, página 3](consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf#page=3) pide etiquetar cada caso con evidencia independiente y documentar la razón. Nikto emite el aviso; nosotros asignamos la etiqueta:

| Etiqueta | Cuándo corresponde para un aviso de ausencia |
| --- | --- |
| `SUSTENTADO` | La respuesta comparable no trae la cabecera y la evidencia respalda el aviso. |
| `DESCARTADO` | Existe un aviso, pero evidencia comparable lo contradice; por ejemplo, la cabecera sí aparece bajo las mismas condiciones. |
| `INDETERMINADO` | La evidencia no alcanza para respaldar ni refutar el aviso; por ejemplo, no se puede vincular el control con la instancia o la configuración evaluada. |

**Sin aviso no es una cuarta etiqueta:** no hay un hallazgo que clasificar. Ese resultado se registra aparte como control de la detección.

## 2. Del ensayo manual a seis escenarios reproducibles

El punto de partida fue `nginx-prueba` en el puerto `8080`. Un [GET manual desde Debian](apuntes/04-verificar-un-hallazgo.md#primera-prueba-en-debian) devolvió `200 OK` sin `X-Content-Type-Options`. Sirvió para aprender a contrastar un aviso con HTTP, pero quedó fuera de la primera tabla: no se conservó la línea original de Nikto ni se documentó que la misma instancia y configuración seguían activas.

Después armamos [seis escenarios en Nginx con Docker Compose](escenarios-nginx.md). Los seis usan la misma imagen (`nginx:1.30.7-alpine`) y la misma página. Se ejecutaron en Debian y solo se publicaron en el loopback de la VM. Dentro de cada par se mantuvo todo igual salvo la cabecera examinada. HTTP alcanzaba para responder la pregunta; no se configuró TLS.

| Cabecera examinada | Escenario sin cabecera | Escenario con cabecera |
| --- | --- | --- |
| `X-Content-Type-Options` | `S01` · `18081` | `S02` · `18082` |
| `Referrer-Policy` | `S03` · `18083` | `S04` · `18084` |
| `Content-Security-Policy` | `S05` · `18085` | `S06` · `18086` |

## 3. Cómo se obtuvieron y verificaron los avisos

1. **Validación del laboratorio.** Comprobamos el puerto de cada servicio con `docker compose port`, inspeccionamos su configuración con `nginx -T` y pedimos `GET /` con `curl`. Los seis respondieron `200 OK` y las cabeceras coincidieron con el catálogo. Usamos `GET`, no `curl -I`, que envía `HEAD`.
2. **Primera auditoría HTTP.** La [herramienta propia](../scans/auditar-cabeceras.py) pidió `GET /` y evaluó solo las tres cabeceras del contraste. Dio tres avisos respaldados y tres controles sin aviso. Esta [corrida](../results/2026-11-21-cabeceras.md) se conservó separada: no es un reporte de Nikto ni de Nmap.
3. **Adquisición con Nikto.** Usamos Nikto 2.6.1 con una [adaptación de la comprobación `013587`](../scans/nikto_sor2_cabeceras.plugin), limitada a leer las cabeceras de `GET /`; no ejecutamos el plugin `headers` completo. Nikto informó tres solicitudes por escenario y cero errores en la [corrida válida `r03`](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/). Los intentos anteriores se conservaron para depuración y no aportan hallazgos.
4. **Adjudicación.** Para cada aviso de `r03` comparamos el mismo servicio, esquema, puerto, método y ruta, sin cambiar la configuración entre pruebas. El `GET` de `curl` fue una comprobación separada de Nikto; `nginx -T` aportó además el control de configuración. La tabla conserva la cabecera, la etiqueta y la razón. El ID `013587` identifica una comprobación de Nikto, no un CVE ni una fila única: se repite para distintas cabeceras.

### Ejemplo: `S01`

El [JSON de Nikto para `S01`](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S01/nikto.json) avisa `Suggested security header missing: x-content-type-options.` en `GET /` de `127.0.0.1:18081`. En el mismo escenario, [`curl`](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S01/curl.stdout.txt) recibió `200 OK` sin esa cabecera y la [configuración efectiva](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S01/nginx.stdout.txt) no la agrega. **Etiqueta: `SUSTENTADO`**, porque la evidencia respalda la ausencia en esa respuesta.

En `S02`, el control del mismo par, `curl` recibió `X-Content-Type-Options: nosniff` y Nikto no emitió un aviso para esa cabecera. Eso es un **control sin aviso para la cabecera examinada**, no un `DESCARTADO`.

## 4. Qué quedó en la tabla y qué falta

- **3 avisos del contraste:** `X-Content-Type-Options` en `S01`, `Referrer-Policy` en `S03` y `Content-Security-Policy` en `S05`. Los tres quedaron `SUSTENTADO`.
- **12 avisos de fondo:** Nikto reportó `Permissions-Policy` y `Strict-Transport-Security` (HSTS) ausentes en los seis escenarios. Se registraron porque fueron avisos reales, pero son dos condiciones repetidas, no doce casos independientes. HSTS quedó marcado como no aplicable al acceso por HTTP a una IP: el aviso de **ausencia** sigue siendo correcto.
- **3 controles para el contraste:** `S02`, `S04` y `S06` no generaron un aviso para la cabecera que variamos. Sí tuvieron los dos avisos de fondo.

Con una sola clase observada, todavía no se puede evaluar si un modelo distingue avisos respaldados de refutados. El siguiente paso es verificar observaciones en escenarios más variados. Si aparece una contradicción real, se registra como `DESCARTADO`; si falta evidencia para decidir, como `INDETERMINADO`. No se rellenan clases con controles, repeticiones ni [ejemplos sintéticos](../verification/fixtures/).

## Dónde quedó la evidencia

- [Reporte de la corrida de Nikto](../results/2026-11-21-nikto-cabeceras.md), con el comando para repetirla.
- [Tabla de etiquetas (`CSV`)](../data/2026-11-21-nikto-cabeceras.csv), una fila por aviso. `rol` distingue los avisos del contraste de los de fondo, y `aplicabilidad` se registra aparte de la etiqueta.
- [Evidencia original de `r03` por escenario](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/): comando exacto, stdout, stderr, código de retorno, `nikto.json`, verificación HTTP y configuración. Las próximas corridas siguen la [regla de trazabilidad](../README.md#evidencia) sin sobrescribir las anteriores.
