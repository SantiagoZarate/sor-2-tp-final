# Cómo verificar un hallazgo

## Ejemplo: Nikto dice que falta `X-Content-Type-Options` en `/`

1. **Acotá la afirmación.** La alerta dice que la cabecera no se observó en una respuesta a `GET /`. No dice que el sitio entero carezca de ella ni que se haya demostrado un ataque.
2. **Obtené evidencia por separado.** Desde Debian, pedí la misma ruta al mismo servicio y revisá el estado HTTP y las cabeceras:

   ```bash
   curl -sS -D - -o /dev/null http://127.0.0.1:8080/
   ```

   Es una solicitud `GET`; `-D -` imprime las cabeceras y `-o /dev/null` descarta el cuerpo. No reemplaces la prueba con `curl -I`: eso manda `HEAD` y el servidor puede contestar distinto. Si las respuestas no coinciden, verificá que el esquema, el host virtual, la ruta y la configuración sean los mismos, y que cabeceras de solicitud como `User-Agent` no expliquen la diferencia.
3. **Razoná a partir de la evidencia.** Si la respuesta comparable no incluye la cabecera, el hallazgo de ausencia queda **SUSTENTADO**. Si la incluye, puede quedar **DESCARTADO** una vez comprobado que no cambió el contexto. Si no hay evidencia suficiente para decidir, queda **INDETERMINADO**. Las tres etiquetas vienen de la [consigna, Actividad 4](../consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf#page=3), no de Nikto.

Para repetir la prueba, guardá la línea original de Nikto, el comando de verificación, la respuesta obtenida y una frase que justifique la decisión. No confundas la ausencia de una alerta con un hallazgo **DESCARTADO**: para descartar tiene que haber una afirmación del escáner que la evidencia contradiga.

## Primera prueba en Debian

Nikto 2.6.1 reportó que faltaba `X-Content-Type-Options` en `/` (aviso `[013587]`, resumido acá). El `curl` del ejemplo se ejecutó desde la VM Debian y devolvió:

```http
HTTP/1.1 200 OK
Server: nginx/1.30.7
Date: Sat, 21 Nov 2026 02:20:21 GMT
Content-Type: text/html
Content-Length: 896
Last-Modified: Wed, 11 Nov 2026 20:39:38 GMT
Connection: keep-alive
ETag: "6af4d28a-380"
Accept-Ranges: bytes
```

La respuesta no trae `X-Content-Type-Options`; `Content-Type` es otra cabecera. El resultado respalda el aviso si se confirma que el puerto `8080` seguía apuntando a `nginx-prueba` con la misma configuración. El banner coincide, pero no identifica por sí solo al contenedor. Para cerrar el registro como **SUSTENTADO**, queda documentar esa comprobación y conservar la línea original de Nikto.

## Presencia y aplicabilidad son preguntas distintas

Una cabecera puede estar ausente y no ser pertinente para ese escenario. Por ejemplo, una respuesta HTTP de `127.0.0.1` puede carecer de HSTS, pero agregarla a esa respuesta no ofrecería protección: el navegador no la aplicaría. Registrá por separado **qué se observó** y **qué significa en ese contexto**.
