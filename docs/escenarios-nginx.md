# Primer catálogo de escenarios Nginx

El laboratorio tiene seis configuraciones HTTP controladas, organizadas en tres pares. Hay un contenedor por escenario: todos usan la misma imagen de Nginx, una configuración base compartida y la misma página estática, pero cada uno carga un archivo de configuración propio. No hace falta TLS ni un segundo servidor web. Los servicios se publican solo en `127.0.0.1` de la VM y no ocupan el puerto `8080` de `nginx-prueba`.

## Qué esperamos verificar

| ID para el reporte | Servicio de Compose | Puerto | Cabecera examinada | Estado esperado en `GET /` |
| --- | --- | ---: | --- | --- |
| `S01` | `s01-xcto-ausente` | 18081 | `X-Content-Type-Options` | Ausente |
| `S02` | `s02-xcto-presente` | 18082 | `X-Content-Type-Options` | `nosniff` |
| `S03` | `s03-referrer-ausente` | 18083 | `Referrer-Policy` | Ausente |
| `S04` | `s04-referrer-presente` | 18084 | `Referrer-Policy` | `no-referrer` |
| `S05` | `s05-csp-ausente` | 18085 | `Content-Security-Policy` | Ausente |
| `S06` | `s06-csp-presente` | 18086 | `Content-Security-Policy` | `default-src 'self'` |

Con el nombre predeterminado del proyecto (`sor2`), Docker muestra nombres como `sor2-s01-xcto-ausente-1`. El `-1` es el número de instancia del servicio, no el ID del escenario. Para el dataset y el informe, usá el ID corto (`S01`, `S02`, etc.) aunque el contenedor se vuelva a crear.

Dentro de cada par, solo cambia la cabecera examinada en la respuesta. Las otras dos quedan fijas: el par XCTO usa `Referrer-Policy: no-referrer` y `Content-Security-Policy: default-src 'self'`; el par Referrer usa `X-Content-Type-Options: nosniff` y `Content-Security-Policy: default-src 'none'`; el par CSP usa `X-Content-Type-Options: nosniff` y `Referrer-Policy: same-origin`. Así los seis conjuntos de cabeceras son distintos sin introducir otra variable dentro de un par.

La tabla describe la **configuración esperada**, no lo que efectivamente reporten Nikto o Nmap. No cuenta como dataset ni como resultado experimental.

Los resultados observados en la VM quedaron en la [primera auditoría HTTP](../results/2026-11-21-cabeceras.md) y en la [corrida de Nikto limitada a `GET /`](../results/2026-11-21-nikto-cabeceras.md). La [documentación del primer etiquetado](primer-etiquetado.md) explica cómo se usó esa evidencia para asignar las etiquetas.

La [segunda tanda](escenarios-nginx-segunda-tanda.md) mantiene estos escenarios como piloto y agrega dos pares de identificación de servicio y TLS.

## Comprobar el primer par en la VM

Los comandos se ejecutan desde la raíz del repositorio **dentro de Debian**, una vez que estén disponibles los archivos del laboratorio:

```bash
docker compose -f lab/nginx-escenarios/compose.yaml config --quiet
docker compose -f lab/nginx-escenarios/compose.yaml up -d s01-xcto-ausente s02-xcto-presente
docker compose -f lab/nginx-escenarios/compose.yaml ps
```

Primero inspeccioná la configuración efectiva de cada servicio y después comprobá qué devuelve:

```bash
docker compose -f lab/nginx-escenarios/compose.yaml exec -T s01-xcto-ausente nginx -T
docker compose -f lab/nginx-escenarios/compose.yaml exec -T s02-xcto-presente nginx -T
curl -sS -D - -o /dev/null http://127.0.0.1:18081/
curl -sS -D - -o /dev/null http://127.0.0.1:18082/
```

Ambas respuestas deberían devolver `200 OK`; la segunda debería traer `X-Content-Type-Options: nosniff`, y la primera no. Si no coincide, resolvé primero la diferencia entre la configuración esperada y el servicio efectivo. No saques conclusiones sobre el escáner a partir de un escenario que todavía no validaste. Los otros pares se comprueban de la misma manera con sus servicios y puertos.

Si necesitás distinguir qué método o ruta recibió el servidor, consultá el registro de acceso con `docker compose -f lab/nginx-escenarios/compose.yaml logs --tail 30 s01-xcto-ausente s02-xcto-presente`. El banner HTTP no muestra la versión exacta: para el inventario guardá la versión de la imagen o la salida de `nginx -v` en el contenedor.

## Cuándo sale cada etiqueta

Para cada aviso real guardá la línea original y su reporte, el escenario, la fecha, la configuración efectiva y la evidencia HTTP. Compará el mismo servicio, esquema, método, host y ruta. Anotá la razón de la etiqueta, no solo el nombre.

| Lo que pasa con el aviso real | Etiqueta de referencia |
| --- | --- |
| Una comprobación independiente y comparable respalda lo que afirma. | `SUSTENTADO` |
| Una comprobación independiente y comparable contradice lo que afirma. | `DESCARTADO` |
| La evidencia disponible no permite respaldarlo ni refutarlo; por ejemplo, no se puede establecer que el control alcanzó el mismo servicio y no hay otra evidencia suficiente. | `INDETERMINADO` |
| No hay aviso, aunque el escenario de control esté verificado. | Sin etiqueta de hallazgo. Registrá por separado el estado del escenario y si hubo detección. |

Estos escenarios no fuerzan desacuerdos con Nikto. Si no aparecen casos reales `DESCARTADO` o `INDETERMINADO`, registrá esa limitación en vez de inventarlos. Para ensayar las tres ramas del procedimiento hay [casos sintéticos separados](../verification/fixtures/), que **no** entran al dataset real ni a sus métricas.

En la VM, vale la pena revisar primero si algún escenario **con** la cabecera genera igualmente un aviso de ausencia. Si aparece, verificá el método y la ruta del aviso, y reproducí las condiciones de la solicitud antes de descartarlo. No cambies la configuración entre el aviso y la comprobación para producir un desacuerdo. Tampoco reclasifiques como `DESCARTADO` un aviso de HSTS ausente en HTTP solo porque HSTS no aplica ahí: la ausencia observada y la aplicabilidad son afirmaciones distintas.
