# Apuntes del TP Final SOR2

Notas del aprendizaje práctico de la Fase 1. Los ejemplos usan servicios de laboratorio bajo nuestro control: Nginx y, para las pruebas de proxy, Apache. El [catálogo reproducible de escenarios](../escenarios-nginx.md) documenta la configuración esperada y cómo validarla en la VM.

## Orden de lectura

1. [Laboratorio local y Nmap](01-laboratorio-y-nmap.md): contenedor, puertos, loopback, túnel SSH y cómo Nmap interpreta las respuestas TCP.
2. [Cómo leer una salida de Nikto](02-leer-nikto.md): instalación, cabecera del escaneo, `Platform`, banner del servidor, hallazgos y resumen.
3. [HTTP, HTTPS y cabeceras de seguridad](03-http-y-cabeceras.md): qué envía el servidor, qué hace el navegador y cuándo aplica cada cabecera.
4. [Cómo verificar un hallazgo](04-verificar-un-hallazgo.md): comparar una alerta concreta con una respuesta HTTP obtenida por separado.
5. [Diseño de escenarios y evaluación](05-escenarios-y-evaluacion.md): por qué empezar con Nginx, qué pide la consigna y cómo se comparan B0, B1 y M1.
6. [Del aviso de Nikto a la primera tabla de etiquetas](../primer-etiquetado.md): cómo pasamos de la prueba preliminar a 15 avisos verificados y qué límites tiene esa primera tanda.
7. [Segunda tanda Nginx](../escenarios-nginx-segunda-tanda.md): identificación de servicio y TLS; cómo distinguir una condición verificada de un aviso adjudicado.
8. [HTTP directo y por proxy](../escenarios-http-con-proxy.md): por qué se agregó Apache y qué diferencia hay entre un virtual host y un proxy inverso.
9. [Revisión con evidencia limitada](../escenario-s13-evidencia-limitada.md): cuándo una atribución queda `INDETERMINADO` y cómo resolverla con inventario.

## Siguiente práctica

Revisar [`S01` como ejemplo de adjudicación](../primer-etiquetado.md#ejemplo-s01) y preparar la [matriz de la tanda piloto](../plan-ampliacion-dataset.md#primer-entregable-matriz-de-la-tanda-piloto) antes de ampliar el dataset o entrenar M1.
