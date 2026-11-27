# Escenarios de acceso a recursos y políticas HTTPS

Esta tanda cubre dos contrastes de la [Actividad 1](consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf#page=3). Los resultados esperados de los controles describen el estado del laboratorio. Una fila de verificación requiere además una afirmación explícita en un reporte del escáner.

## Acceso a un recurso existente: S26–S27

El [proyecto Compose](../lab/acceso-recursos/compose.yaml) monta **el mismo README** en las dos instancias de Nginx. El único cambio de política en `/README.md` es la exigencia de autenticación HTTP Basic. Los puertos se publican solo en loopback.

| ID | Endpoint | Variante | Resultado esperado sin credenciales |
| --- | --- | --- | --- |
| `S26` | `http://127.0.0.1:18106/README.md` | Lectura pública. | `200` con el documento. |
| `S27` | `http://127.0.0.1:18107/README.md` | Lectura protegida. | `401` con un desafío `WWW-Authenticate: Basic`. Una petición con la credencial de prueba debe devolver el mismo documento que `S26`. |

El [control reproducible](../scans/controlar-acceso-recursos.sh) conserva configuración efectiva, mapeo de puertos, respuestas y huellas del documento. Genera una credencial efímera y suministra la clave a curl por entrada estándar. El registro de evidencia contiene cabeceras y cuerpos de respuesta; no contiene credenciales ni cabeceras de la petición autenticada.

Desde la raíz del repositorio en Debian, el último argumento incluye la comprobación nativa de Nmap. Se puede omitir para ejecutar solo los controles.

```sh
bash scans/controlar-acceso-recursos.sh . scans/evidencia/mi-corrida-acceso --con-nmap
```

| Elemento de la matriz | Criterio |
| --- | --- |
| Origen del reporte | [`http-auth` de Nmap 7.95](https://svn.nmap.org/nmap-releases/nmap-7.95/scripts/http-auth.nse) hace un `GET` sin credenciales a la ruta indicada y solo reporta desafíos cuando recibe `401`. Conservar los datos bajo `port/script[@id='http-auth']` en el XML y el método y la ruta declarados en el comando y el registro de acceso. |
| Afirmación y alcance | Separar «el archivo existe», «un `GET` sin credenciales pudo leerlo» y «ese `GET` recibió un desafío Basic». Cada una requiere su propia evidencia. |
| Grupo | `S26` y `S27` son variantes del mismo grupo. Si entran al dataset, se mantienen juntas al dividir entrenamiento y prueba. |
| Control independiente | Registrar `GET /README.md` sin credenciales ni redirecciones, cotejar el encabezado del desafío y comparar el cuerpo público y el autenticado con la huella del archivo servido. Verificar la política con `nginx -T`. |
| Referencia | Un aviso explícito de lectura anónima se confirma con `200` **y** el documento; se refuta si el `GET` equivalente recibe `401` y la configuración exige autenticación. Un aviso de desafío Basic se adjudica contra la respuesta sin credenciales. Un aviso de mera existencia no se refuta por el `401`. |
| B1 y M1 | Pueden usar estado, tipo de desafío y señales del cuerpo de la respuesta sin credenciales. La configuración, la huella del archivo desplegado y el control autenticado quedan reservados para la referencia. Declarar que el control HTTP sin credenciales se comparte. |

El aviso `007302` de Nikto dice `Readme Found.`, no «accesible sin autenticación». Por eso no se usa como candidato a refutar en este par. El `200` sin salida de `http-auth` se registra aparte cuando el log acredita la consulta. El [resultado en Debian](../results/2026-11-27-acceso-recursos.md) deja el desafío confirmado como una protección observada, fuera del dataset actual de avisos a verificar.

## Políticas de negociación: S09–S10

Se reutiliza el [proyecto HTTPS existente](../lab/nginx-tls/compose.yaml). Ambos servicios publican el mismo sitio con el mismo certificado. La política de laboratorio permite TLS 1.2 y 1.3 en `S09`, y solo TLS 1.3 en `S10`. Aceptar TLS 1.2 por sí solo no prueba una vulnerabilidad.

| ID | Endpoint | TLS 1.2 esperado | TLS 1.3 esperado |
| --- | --- | --- | --- |
| `S09` | `https://localhost:18089` | Negocia. | Negocia. |
| `S10` | `https://localhost:18090` | El servidor rechaza la versión. | Negocia. |

| Elemento de la matriz | Criterio |
| --- | --- |
| Origen de la evidencia | OpenSSL y configuración efectiva. Nikto no expone una versión negociada de forma explícita. Nmap 7.95 puede listar suites aceptadas por versión con `ssl-enum-ciphers`, pero realiza una enumeración más amplia y una versión omitida no prueba rechazo. No se incorpora esa enumeración a esta tanda. |
| Afirmación y alcance | Una versión concreta es aceptada en ese puerto con el nombre TLS `localhost`. Un reporte de certificado o información genérica de HTTPS no afirma soporte de versiones concretas. |
| Grupo | `S09` y `S10` comparten su base y se mantienen juntos en cualquier partición. |
| Control independiente | Fijar una versión por conexión con OpenSSL, validar el nombre y el certificado de laboratorio, registrar el resultado y cotejarlo con `ssl_protocols` en `nginx -T`. El [control archivado](../results/2026-11-21-nginx-tanda2.md#s09s10-negociación-tls) ya distingue éxito, alerta explícita de versión y otros fallos. |
| Referencia | Confirmar un reporte explícito de soporte con una negociación comparable. Refutarlo con rechazo explícito de esa versión, corroborado por la política efectiva y un cliente capaz de negociarla en el contraste. Timeout, fallo de confianza o una versión ausente del reporte no prueban que el servidor la rechace. |
| B1 y M1 | Pueden usar observaciones externas de negociación, con el mismo alcance que el aviso. Reservar la configuración efectiva para adjudicar y declarar los controles compartidos. |

Consultar la [corrida TLS de referencia](../results/2026-11-21-nginx-tanda2.md#s09s10-negociación-tls) para reproducir los cuatro handshakes con OpenSSL. Los resultados existentes quedan como controles del laboratorio y `deteccion_nmap=no_evaluada`. No se generan etiquetas ni filas nuevas para M1 a partir de ellos.
