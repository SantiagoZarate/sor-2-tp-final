# Tanda de ampliación: listado de directorios

El piloto contrasta **listados HTTP generados por el servidor** con páginas o respuestas que no enumeran el directorio. Cada servidor aloja únicamente archivos públicos de ejemplo. Todas las variantes se publican en el loopback de la VM. Los escenarios son condiciones de laboratorio; solo un aviso nativo observado y adjudicado puede entrar como fila de verificación.

El candidato principal en Nikto 2.6.1 es `003012`, `Directory indexing found.`, asociado a `GET /docs/` en [`db_tests`](https://github.com/sullo/nikto/blob/2.6.1/program/databases/db_tests). Si el JSON también trae `750500` en el mismo método y ruta, conservar ambos avisos originales y tratar el par como una sola condición para contar casos independientes. `750500` usa una firma de contenido de [`db_content_search`](https://github.com/sullo/nikto/blob/2.6.1/program/databases/db_content_search); no verifica por sí mismo cómo se generó el cuerpo.

## Matriz del piloto

| Familia y origen | Afirmación y alcance | Grupo | Control independiente | Criterios de referencia | Evidencia de cada método |
| --- | --- | --- | --- | --- | --- |
| Nikto: aviso explícito de listado. Conservar `id`, `msg`, `method`, `url`, `references` y el selector en el JSON nativo. | El objetivo HTTP sirve un listado en respuesta al método y la ruta del aviso. Se evalúa la enumeración de entradas; el código HTTP por sí solo no demuestra un listado ni el aviso prueba acceso a datos privados. | **Nginx estático** (`S14`–`S15`). | Petición HTTP equivalente, sin seguir redirecciones automáticamente; cotejar cuerpo, archivos públicos e índice con `nginx -T` y el mapeo del puerto. | Aplicar los criterios de abajo a la ruta evaluada. | B0 acepta el aviso; B1 y M1 usan la comprobación externa; configuración y árbol quedan para adjudicar. |
| Misma familia de Nikto. | Misma afirmación, aplicada a la instancia Apache y a la ruta reportada. | **Apache estático** (`S16`–`S17`). | Petición equivalente; cotejar con configuración cargada, `Options`, módulos activos, árbol y mapeo del puerto. | Mismos criterios. | Mismo acceso externo para B1 y M1; configuración, módulos y árbol reservados. |
| Misma familia de Nikto. | Misma afirmación, aplicada a la instancia del servidor estático de Python y a la ruta reportada. | **Python estático** (`S18`–`S19`). | Petición equivalente; cotejar con versión, argumentos del proceso, árbol servido y mapeo del puerto. | Mismos criterios. | Mismo acceso externo para B1 y M1; proceso y árbol reservados. |

**Adjudicación.** Trabajar sobre el mismo esquema, host, puerto, método y ruta del aviso, preservando el contexto de redirección si lo hubo:

- `SUSTENTADO`: la respuesta muestra un listado de las entradas del directorio y el inventario del servicio corrobora qué lo generó.
- `DESCARTADO`: hay un aviso de listado, pero la respuesta comparable sirve una página fija o una denegación, y la configuración y los archivos correspondientes corroboran que esa ruta no lista el directorio. Si el texto literal del aviso tiene un alcance distinto, no se aplica esta regla.
- `INDETERMINADO`: hay un aviso, pero falta vincularlo con el directorio o la respuesta equivalente, cambió la configuración, o la evidencia no permite distinguir los casos. Un timeout no prueba ausencia.
- **Control de detección:** si no hay aviso, guardar aparte la condición observada y si la herramienta efectivamente evaluó esa ruta. Sin cobertura comprobada, registrar «no evaluada».

**B1 y M1.** B1 puede confirmar si el cuerpo externo es reconocible como listado, descartar si puede identificar una respuesta comparable que lo contradice y abstenerse en el resto. M1 puede usar el tipo de respuesta, la clase de contenido, la presencia de redirección y señales genéricas de enumeración visibles desde afuera. La adjudicación también usa la respuesta HTTP externa; declarar ese control compartido al interpretar el acuerdo de B1 o M1 con la referencia. Reservar la configuración, el árbol y los datos del proceso. Excluir como variables el ID de escenario, el puerto asignado, los nombres de archivos de muestra y la etiqueta.

## Escenarios

Las dos variantes de cada grupo comparten servidor y archivos de muestra. Los pares se mantienen juntos: cambiar la forma de servir una ruta agrega contraste, no otro grupo independiente.

| ID | Grupo | Puerto local | Variante en `/docs/` | Resultado esperado del control, no del escáner |
| --- | --- | ---: | --- | --- |
| `S14` | Nginx | 18094 | Índice automático habilitado donde se sirven los archivos de muestra. | El `GET` comparable devuelve un listado generado por Nginx. |
| `S15` | Nginx | 18095 | Mismo árbol, con índice automático deshabilitado. | El directorio sigue existiendo y el `GET` al directorio se deniega. |
| `S16` | Apache | 18096 | `mod_autoindex` habilitado en el directorio de muestra, sin página de índice. | El `GET` comparable devuelve un listado generado por Apache. |
| `S17` | Apache | 18097 | Mismo árbol, con índice automático deshabilitado. | El `GET` al directorio se deniega aunque los archivos individuales sigan siendo públicos. |
| `S18` | Python | 18098 | Servidor estático de Python, sin `index.html` en el directorio. | El `GET` comparable devuelve un listado generado por el servidor. |
| `S19` | Python | 18099 | Mismo árbol, con una página de bienvenida fija como `index.html`. | El `GET` devuelve esa página en lugar de una enumeración. Puede devolver `200` al igual que `S18`. |

El [proyecto Compose](../lab/listado-directorios/compose.yaml) monta los sitios en solo lectura. El [script de adquisición](../scans/adquirir-listado-directorios.sh) levanta los seis servicios, verifica `GET /docs/` en sus puertos locales, conserva la evidencia y baja los contenedores del piloto. Registra las imágenes efectivamente usadas, incluido el digest de Python (su etiqueta sigue la serie 3.13). El [reporte de la primera corrida válida](../results/2026-11-27-listado-directorios.md) contiene los resultados observados.

## Incorporación al dataset

1. Registrar versión y configuración de adquisición, imágenes e inventario general en la raíz de una corrida nueva, y comandos, stdout, stderr, códigos de retorno y reportes por escenario conforme a [la regla de evidencia](../README.md#evidencia). Para el control externo, conservar estados, cabeceras y cuerpo de la respuesta comparable. Antes de anotar «sin aviso», comprobar que la prueba nativa estuvo habilitada y que el registro de acceso muestra el `GET /docs/` de Nikto durante la adquisición.
2. Normalizar a partir del JSON real y conservar también los avisos ajenos a la familia en el reporte original. El [parser](../parser/README.md) clasifica el aviso `003012` y conserva su texto y procedencia. Registrar por separado las condiciones sin aviso.
3. Contar avisos adjudicados, controles sin aviso y grupos con cada etiqueta. Una repetición contra el mismo objetivo puede comprobar reproducibilidad, pero no añade otro grupo. Si no aparecen avisos refutables, pasar a la familia siguiente. Reservar grupos completos antes de ajustar M1 y usar los mismos casos de prueba para B0, B1 y M1; si faltan grupos con ambas clases, publicar la limitación.

## Alternativas para la tanda siguiente

| Familia | Escenarios candidatos | Afirmación y control |
| --- | --- | --- |
| Nikto: atributos de cookies | Dos aplicaciones con mecanismos distintos de emisión. Dentro de cada base, comparar una cookie de preferencia sin datos de sesión con y sin `HttpOnly`; probar después `Secure` solo en HTTPS comparable. | Avisos candidatos `000029` (`HttpOnly`) y `999961` (`Secure`). Cotejar el atributo de la cookie identificada, en el salto pertinente y sin guardar valores, con la configuración o código efectivo del emisor. Si no se puede identificar la emisión, `INDETERMINADO`. No inferir impacto de autenticación de una cookie de preferencia. |
| Nmap: identificación de servicio | SSH directo con OpenSSH y Dropbear en grupos separados; como alternativa, otro protocolo con servicio directo e inventario propio. | Adjudicar `service/@product` y `service/@version` del XML por separado. Vincular el puerto y transporte al proceso que atiende la conexión. La observación del protocolo o un saludo puede informar a B1 y M1; reservar ejecutable y versión instalada para referencia. Un atributo omitido es una identificación incompleta. |
