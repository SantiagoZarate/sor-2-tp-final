# HTTP, HTTPS y cabeceras de seguridad

HTTP define las solicitudes y respuestas: método y ruta del lado de la solicitud; código de estado, cabeceras y, cuando corresponde, cuerpo del lado de la respuesta. HTTPS transporta ese intercambio dentro de TLS.

## ¿Puede un proxy cambiar la respuesta?

- En **HTTP sin TLS**, un intermediario en el camino puede leer o modificar cabeceras como `Server`.
- En **HTTPS**, un intermediario que solo reenvía la conexión TLS no puede modificar la respuesta sin que el cliente detecte el fallo de integridad.
- Si un **proxy inverso termina TLS**, es el extremo HTTPS que ve el cliente. Puede modificar cabeceras antes de enviarlas por TLS. El certificado no demuestra qué software ni qué configuración hay detrás del proxy.

Un proxy también puede conservar una cabecera del backend. En [S11–S12](../escenarios-http-con-proxy.md), tanto el acceso directo como el acceso a través de Nginx devuelven el `Server` de Apache. El banner ayuda a reconocer quién generó la respuesta, pero no identifica por sí solo quién recibió la conexión del cliente.

## Las cinco sugerencias de Nikto

Nginx no agrega automáticamente estas cinco cabeceras en su configuración predeterminada. Las puede enviar el servidor, la aplicación o un proxy. El **navegador** es quien aplica la política que recibe; algunos comportamientos tienen un valor por defecto aunque la cabecera no esté presente.

| Cabecera | Qué hace | ¿Funciona por HTTP? |
| --- | --- | --- |
| `Strict-Transport-Security` (HSTS) | Indica al navegador que use HTTPS para futuras conexiones a ese hostname. | No. El navegador solo aprende HSTS desde una respuesta HTTPS válida y no registra IPs como `127.0.0.1` como hosts HSTS. |
| `Permissions-Policy` | Restringe funciones del navegador para una página y los marcos que incluye. Por ejemplo, `camera=(), microphone=()` las deshabilita. | La política no exige HTTPS por sí misma, pero funciones como la cámara ya requieren un contexto seguro. |
| `X-Content-Type-Options` | Con `nosniff`, hace respetar el tipo declarado; por ejemplo, impide ejecutar como script un recurso servido como `text/plain`. | Sí. |
| `Content-Security-Policy` (CSP) | Restringe qué puede cargar o ejecutar la página. Por ejemplo, `script-src 'self'` permite scripts del mismo origen y no permite scripts inline sin una autorización adicional. | Sí. |
| `Referrer-Policy` | Controla qué información de la URL de origen manda el navegador en el encabezado `Referer` de solicitudes posteriores. | Sí. Los navegadores modernos usan por defecto `strict-origin-when-cross-origin` si el sitio no especifica otra política. |

## `curl`, Nikto y navegador: tres observaciones distintas

Si el HTML incluye un script de otro origen y la respuesta trae `Content-Security-Policy: script-src 'self'`:

- `curl -i` muestra la cabecera y el HTML. No sigue la etiqueta `<script>` ni ejecuta la página.
- Nikto hace las solicitudes que definan sus comprobaciones. Puede observar la cabecera, pero en esta prueba no ejecuta la página como un navegador.
- El navegador interpreta el HTML, aplica la CSP y bloquea el script de otro origen. Se puede observar el bloqueo en DevTools.

Ver **que se envió la cabecera** no es lo mismo que comprobar **qué comportamiento se bloqueó**.

## ¿Cuándo hace falta TLS en el laboratorio?

Para comprobar si `X-Content-Type-Options` está presente en `GET /`, alcanza con HTTP. En el primer par de escenarios conviene mantener el protocolo y la ruta: cambiar solo la cabecera permite atribuir las diferencias a esa configuración.

TLS tiene sentido cuando la pregunta depende de HTTPS, por ejemplo, qué versiones de TLS admite el servidor o si el navegador aplica HSTS. Para probar HSTS en el navegador, usá un nombre de host de laboratorio y HTTPS con un certificado válido para ese nombre y confiable para el navegador. Un aviso de HSTS ausente en `http://127.0.0.1` puede describir correctamente la respuesta, pero agregar la cabecera ahí no haría que el navegador la aplique. La [consigna, Actividad 1](../consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf#page=3), propone escenarios HTTPS según disponibilidad; no son un requisito previo.
