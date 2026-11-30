# Segunda tanda Nginx: identificación del servicio y TLS

El [primer etiquetado](primer-etiquetado.md) queda como piloto: B0 habría acertado los 15 avisos de esa corrida porque los 15 estaban sustentados. La segunda tanda cambia **qué observamos**, no solo la cabecera. La tabla muestra lo **esperado**; las observaciones y etiquetas se publican aparte en el [reporte de la corrida en Debian](../results/2026-11-21-nginx-tanda2.md).

| ID | Servicio de Compose | Puerto local | Qué cambia | Resultado esperado del control |
| --- | --- | ---: | --- | --- |
| `S07` | `s07-banner-completo` | 18087 | Nginx anuncia su versión | `Server` incluye producto y versión. |
| `S08` | `s08-banner-sin-version` | 18088 | Nginx omite su versión del banner | `Server` incluye el producto; el inventario sigue mostrando la misma versión que `S07`. |
| `S09` | `s09-tls12-y-13` | 18089 | El servidor acepta TLS 1.2 y 1.3 | Ambos protocolos negocian por separado. |
| `S10` | `s10-tls13` | 18090 | El servidor acepta solo TLS 1.3 | TLS 1.3 negocia; TLS 1.2 no. |

Son dos proyectos Compose separados ([identificación](../lab/nginx-identificacion/compose.yaml) y [TLS](../lab/nginx-tls/compose.yaml)), publicados solo en `127.0.0.1`. No reemplazan ni modifican `S01`–`S06`. Dentro de cada par se mantiene la misma imagen y página; en el par TLS también se mantiene el mismo certificado de laboratorio.

## Cómo levantarlos en Debian

Desde la raíz del repositorio, primero podés levantar el par de identificación:

```bash
docker compose -f lab/nginx-identificacion/compose.yaml up -d
```

Para el segundo par, generá primero el [certificado de laboratorio](../lab/nginx-tls/README.md):

```bash
bash lab/nginx-tls/generar-certificado.sh
docker compose -f lab/nginx-tls/compose.yaml up -d
```

El certificado público queda en `lab/nginx-tls/certs/localhost.crt`; confiá en él explícitamente para cada prueba TLS. No lo agregues al almacén del sistema. La clave privada queda fuera de Git.

## S07–S08: anuncio frente a inventario

La primera pregunta es si la identificación externa acierta el **producto**; la segunda, si afirma una **versión** y esta coincide con la instalada. Son dos afirmaciones distintas.

- `curl` a `GET /` sirve para registrar lo que el servidor anuncia en `Server`.
- `nginx -v` desde el contenedor identifica la versión instalada. `nginx -T` permite revisar el valor de `server_tokens`; `docker compose port` vincula el contenedor con el puerto publicado.
- Al adquirir con Nmap, guardar el XML original, separar `name`, `product` y `version`, y contrastar los valores que realmente se reporten con el inventario. No inferir un CVE de una versión ni atribuir al escáner una afirmación que no hizo.

Si en `S08` el escáner identifica Nginx pero no da una versión, eso no es un falso positivo ni un `INDETERMINADO` para una afirmación de versión: **no afirmó ninguna**. Si sí afirma una versión y el inventario comparable muestra otra, hay un candidato a `DESCARTADO`. Que el banner no muestre la versión no impide que una herramienta intente inferirla por otros medios.

## S09–S10: política TLS frente a negociación

Fijar la versión en cada comprobación: una conexión HTTPS sin fijarla puede negociar TLS 1.3 en ambos escenarios y no distinguirlos. Comparar las pruebas de TLS 1.2 y 1.3 con la directiva `ssl_protocols` que muestra `nginx -T`. Usar el certificado público de laboratorio para validar confianza y nombre (`localhost`); no omitir la validación.

Una negociación correcta demuestra que esa versión fue aceptada en la sesión. Para interpretar un fallo, corroborar que el **mismo cliente** logra negociar ese protocolo en el control y que el endpoint está activo; un fallo de certificado o de conexión no demuestra que el servidor rechace la versión. Aceptar TLS 1.2 por sí solo no es una vulnerabilidad: `S09` no cumple **una política de laboratorio que exige solo TLS 1.3**, no una regla universal.

## Qué registrar antes de modelar

Separar dos tablas y relacionarlas por corrida, escenario y condición:

| Tabla | Qué representa cada fila | Campos mínimos propuestos |
| --- | --- | --- |
| **Condiciones verificadas** | Una condición del escenario evaluada aunque no haya aviso. | Corrida, escenario, servicio/puerto, condición (por ejemplo, «acepta TLS 1.2»), estado observado (`sí`, `no`, `sin determinar`), evidencia independiente y detección por herramienta (`sí`, `no`, `no evaluada`). |
| **Avisos adjudicados** | Una afirmación concreta que emitió una herramienta. | Corrida, escenario, condición, herramienta, afirmación original, enlace al reporte y al resultado concreto, enlace a evidencia independiente, etiqueta y razón. |

En este esquema se registra `no` en detección solo si una herramienta efectivamente evaluó la condición y no la reportó; si no se hizo una adquisición para esa condición, corresponde `no evaluada`. No convertir ninguna de las dos en `DESCARTADO`. Un desacuerdo confirmado puede aportar esa etiqueta; falta de evidencia comparable puede justificar `INDETERMINADO`. No producir desacuerdos cambiando el detector o la configuración a mitad de la corrida.

Ejemplo esperado, no un resultado: si en `S08` el inventario confirma que corre Nginx y el escáner reporta el producto sin versión, se puede evaluar la afirmación sobre el producto. La identificación de la versión se registra aparte como incompleta en la tabla de condiciones, no como alerta refutada.

Cada comando de prueba debe dejar su salida en `scans/evidencia/<corrida>/<escenario>/`, según [la regla de evidencia](../README.md#evidencia). La [evidencia de `r02`](../scans/evidencia/2026-11-21-nginx-tanda2-r02/) ya incluye los XML de Nmap en `S07` y `S08`. El parser común queda pendiente.

Para evaluar, implementar B0 y B1 primero y reservar configuraciones completas. No repartir filas repetidas de un escenario ni variantes casi idénticas de un mismo par entre entrenamiento y prueba. Si el inventario se usa para determinar la etiqueta de referencia, no darle al modelo esa respuesta como atajo cuando no estaría disponible en una evaluación equivalente. Documentar qué evidencia usa cada método. Cuatro escenarios nuevos no garantizan casos `DESCARTADO` ni datos suficientes para M1.
