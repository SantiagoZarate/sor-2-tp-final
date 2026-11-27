# Reglas de adjudicación de afirmaciones

**Estado:** propuesta de trabajo, pendiente de [consulta al docente](../docs/consulta-profesor-m1.md). Si el docente pide otra lectura, se cambian estas reglas y se recalculan las etiquetas. No hace falta repetir adquisiciones.

Estas reglas fijan **qué se evalúa** de cada aviso de Nikto o afirmación de Nmap antes de etiquetarlo como `SUSTENTADO`, `DESCARTADO` o `INDETERMINADO` ([consigna, Actividad 4](../docs/consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf#page=3)). Valen para todas las familias, incluidas las 23 afirmaciones ya adjudicadas. Los criterios técnicos de cada control siguen en el documento de escenarios de cada familia, enlazado en la tabla.

## Tres niveles de un aviso

| Nivel | Qué es | Ejemplo (`400001`) | ¿Se adjudica? |
| --- | --- | --- | --- |
| **Texto literal** | El `msg` del JSON o el atributo del XML, tal cual. | «HTTP method ('Allow' Header): 'PUT' method could allow clients to save files on the web server.» | Se conserva sin cambios para la trazabilidad. |
| **Afirmación adjudicable** | Hecho sobre la instancia observada que el aviso afirma: objetivo, puerto, esquema, método y ruta en el momento de la corrida. | «En esta instancia, un cliente sin credenciales puede guardar archivos con `PUT`.» | **Sí.** Es lo único que recibe etiqueta. |
| **Impacto** | Riesgo, explotabilidad o severidad que el aviso sugiere. | «Un atacante podría subir una webshell.» | **No.** Un hallazgo de configuración no equivale a una vulnerabilidad explotable (consigna, control metodológico de la Actividad 1). |

## Reglas

**R1. Tipo de afirmación.** Cada aviso adjudicable se clasifica en uno de dos tipos:

- **T1, atributo de una respuesta:** el aviso describe una propiedad de la respuesta que recibió la herramienta. Por ejemplo, una cabecera ausente o la lista de `Allow`. Se adjudica repitiendo una solicitud comparable. Solo se refuta si el servidor responde de forma distinta a la misma solicitud, algo poco frecuente en un laboratorio estable.
- **T2, afirmación sobre el servicio:** el aviso infiere algo que la respuesta no muestra directamente. Por ejemplo, que un recurso existe, que un método funciona, que un campo es un inodo, o el producto y la versión. Se adjudica con un control distinto de la observación del escáner.

Las métricas se informan **por separado para T1 y T2**. Las 15 afirmaciones de cabeceras son T1. Los `DESCARTADO` obtenidos hasta ahora son todos T2.

**R2. Verbos modales.** «could allow», «may allow», «may leak» o «appears to be» no vuelven inadjudicable un aviso. Se adjudica la **capacidad o el hecho** que el aviso atribuye a la instancia, nunca el impacto. Ejemplos: `PUT` funciona; el primer campo del ETag es el inodo; corre esa versión de ese producto.

**R3. Producto y versión.** Cuando un aviso identifica software, como Nmap `product`/`version` o Nikto `600050`, se adjudica **el software que atiende el puerto**, no el texto del banner. Que el banner diga «Apache/2.4.49» es un hecho T1 y queda como variable, no como etiqueta. La comparación con «current is at least …» depende de la base de Nikto y no se adjudica.

**R4. Afirmaciones ligadas.** Si una afirmación solo puede ser falsa porque otra lo es, se marca como **ligada** a la principal. Ejemplos: la versión de un producto ausente, o el `999977` que acompaña a un `400000` en la misma respuesta. Una afirmación ligada conserva su etiqueta, pero cuenta como **una unidad** junto con la principal.

**R5. Unidad de conteo.** Para métricas y particiones, la unidad es **mecanismo × escenario**. Ejemplos: «soft-404 con token en S36» o «nombre por tabla 3306 en S43». Los avisos repetidos de esa unidad se conservan, pero se resumen en una fila representativa, por ejemplo con una muestra fija de rutas. Los grupos (pares de una misma base) se mantienen enteros en entrenamiento o en prueba ([consigna, Actividades 6 y 7](../docs/consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf#page=4)).

**R6. Alcance.** La afirmación se evalúa con el mismo objetivo, puerto, esquema, método y ruta del aviso. Si el aviso no permite fijar ese alcance, o el JSON registra mal el método o la ruta, se reconstruye desde el código del plugin y se documenta. Si no se puede reconstruir, queda `INDETERMINADO`. Ejemplo: `400000`–`400002` figuran como `GET /`, pero salen de `OPTIONS /`.

**R7. Etiquetas.**

- `SUSTENTADO`: el control independiente reproduce el hecho afirmado y el inventario o la configuración lo explica.
- `DESCARTADO`: el control independiente comparable contradice el hecho, y el inventario o la configuración explica por qué el escáner se equivocó.
- `INDETERMINADO`: no se puede vincular el aviso con la instancia, el control no se pudo ejecutar o da resultados contradictorios, o el rechazo depende de credenciales (un `401` no alcanza para descartar). **Nunca** se usa como negativo de entrenamiento.
- **Sin aviso:** no genera fila de verificación. Se registra como control de detección, con su cobertura comprobada o como «no evaluada».

**R8. Fuga.** El control que define la etiqueta, como `stat`, la configuración, el árbol o `/proc`, no puede ser una variable de M1. Si B1 usa un control externo que la referencia también usa, por ejemplo el mismo `curl`, hay que declararlo al interpretar el acuerdo. Tampoco son variables el ID de escenario, el puerto asignado, los nombres internos ni la cantidad de avisos por host.

## Aplicación por familia

| Familia | Aviso | Tipo | Afirmación adjudicable | Criterios |
| --- | --- | :-: | --- | --- |
| Cabeceras | Nikto `013587` y similares, «… header missing/not present» | T1 | La respuesta comparable a `GET /` no trae esa cabecera. | [Comparación B0/B1](../results/comparacion-b0-b1.md) |
| Identificación | Nmap `service/@name` con `method="probed"` o `"table"` | T2 | El servicio que atiende el puerto habla ese protocolo. | [Identificación](../docs/escenarios-identificacion-servicios.md) |
| Identificación | Nmap `service/@product` y `@version` | T2 | El software que atiende el puerto es ese producto, en esa versión (versión ligada al producto, R4). | Ídem |
| Identificación | Nikto `600050` «X appears to be outdated» | T2 | El software que atiende el puerto es X en esa versión (R3). | Ídem |
| Listado | Nikto `003012` y `750500` | T2 | La ruta devuelve un listado generado por el servidor (un solo hecho si coinciden los dos). | [Listado](../docs/escenarios-ampliacion-dataset.md) |
| Recursos | Nikto `007302` y reglas `tests` con `CODE:200` («… found») | T2 | El recurso nombrado existe y se sirve en esa ruta. | [Recursos públicos](../docs/escenarios-recursos-publicos.md), [soft-404](../docs/escenarios-soft404-dinamico.md) |
| ETag | Nikto `999984` | T2 | El primer campo del ETag es el inodo del archivo servido (tamaño y mtime se registran aparte). | [ETag](../docs/escenarios-etag-inodos.md) |
| Métodos | Nikto `400000`–`400002` | T2 | Un cliente sin credenciales puede borrar, guardar o mover archivos con ese método (R2). | [Métodos](../docs/escenarios-metodos-http.md) |
| Métodos | Nikto `999977` «WebDAV enabled» | T2 | Un cliente sin credenciales puede usar métodos WebDAV (ligado a `400000`–`400002` de la misma respuesta, R4). | Ídem |
| Métodos | Nikto `999995`/`999994` (prueba activa) | T2 | `PUT`/`DELETE` funcionan. | Ídem |
| Métodos | Nikto `999990` y Nmap `http-methods` | T1 | `OPTIONS /` anuncia esa lista en `Allow`. | Ídem |
| Métodos | Nikto `000434` TRACE | T2 | `TRACE` devuelve la solicitud en eco. | Falta un control propio: queda pendiente, no `INDETERMINADO`. |

## Casos límite decididos

- **`600050` con banner falso (`S41`):** `DESCARTADO`, por R3. Con una lectura textual («el banner anuncia 2.4.49») sería `SUSTENTADO`, de tipo T1. Es la primera pregunta al docente.
- **`999977` con `mod_dav` cargado pero todo denegado (`S31`):** `DESCARTADO`, por R2, porque `PROPFIND`, `MOVE` y `DELETE` devuelven `403` sin credenciales y la configuración lo explica. Queda ligado a `400000` y `400002` (R4), así que no suma una unidad independiente.
- **`999990` y Nmap `http-methods`:** son T1. En los cuatro escenarios repiten el `Allow` y quedan `SUSTENTADO`. Que Nmap y Nikto coincidan no es evidencia independiente: ambos leen la misma cabecera.
- **Nombre por tabla correcto (`S44`, MariaDB en 3306):** `SUSTENTADO`. `method="table"` es una variable de M1, no una etiqueta.

## Efecto sobre lo ya adjudicado

Ninguna de las 23 afirmaciones previas cambia de etiqueta. Con R1 se reclasifican: 15 son T1 (cabeceras) y 8 son T2 (3 de Nmap, 3 de listado y 2 de README). La [comparación B0/B1](../results/comparacion-b0-b1.md) se regenera cuando el comparador incorpore el tipo.
