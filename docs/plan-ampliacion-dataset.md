# Ampliar el dataset antes de entrenar M1

## Decisión de alcance

Mantener el objetivo de la [consigna vigente, Actividades 3–7](consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf#page=3): verificar hallazgos de Nmap y Nikto y comparar B0, B1 y M1 en el mismo conjunto de prueba. Una primera tanda enfocada sirve para aprender qué datos se pueden obtener; **no recorta el entregable final**. Esta es una decisión de trabajo, no una indicación nueva del docente.

La [comparación archivada](../results/comparacion-b0-b1.md) contiene 15 avisos literales de Nikto y 3 afirmaciones literales de identificación de Nmap adjudicadas, todas sustentadas. Doce avisos de Nikto repiten dos ausencias de fondo. Las tres atribuciones del ejercicio de proxy, incluidos los descartes en S12 y S13, son **afirmaciones derivadas**: Nmap no dijo que Apache fuera el frontal. El ejercicio queda como análisis complementario; esos descartes no se usan como negativos de M1. La versión omitida de S08 y los controles sin aviso tampoco son negativos.

El problema no se resuelve cambiando de escáner, sumando filas repetidas o mezclando alcances. Hacen falta afirmaciones **literales** con referencias sustentadas y refutadas, de grupos de configuraciones que permitan evaluar sobre casos reservados.

## Primer entregable: matriz de la tanda piloto

Empezar por una familia de avisos web de **Nikto** que pueda verificarse con observaciones de solo lectura y configuración efectiva. No repetir la comprobación adaptada de cabeceras de `GET /` en contenedores casi iguales. Antes de crear escenarios o ejecutar adquisiciones, completar esta matriz:

| Columna | Qué registrar |
| --- | --- |
| Familia y origen | Herramienta, tipo de aviso candidato y cómo se identificará en el reporte nativo. |
| Afirmación y alcance | Qué dice literalmente el aviso; objetivo, servicio, y, si corresponde, esquema, método y ruta. No confundir condición observada con impacto. |
| Grupo | Configuraciones que comparten la misma base o solo cambian un detalle; mantener cada grupo entero en entrenamiento o en prueba. |
| Control independiente | Comprobación comparable o inventario/configuración efectiva; señalar qué hechos observar y qué vincula el control al mismo objetivo. |
| Criterios de referencia | Qué sería suficiente para `SUSTENTADO`, `DESCARTADO` o `INDETERMINADO`. Si no hay aviso, registrarlo aparte como control de detección. |
| Evidencia de cada método | Qué observará B1 y qué variables tendría M1 en una revisión real; qué dato se reserva para adjudicar. Si B1 comparte un control con la etiqueta, declararlo. |

La matriz está lista para revisar cuando cada fila candidata permite distinguir un aviso literal de una inferencia y especifica qué evidencia comparable podría confirmarlo o refutarlo. Los casos de la matriz son **propuestas**, no etiquetas ni resultados de adquisición.

La [matriz y el catálogo de la primera tanda](escenarios-ampliacion-dataset.md) aplican estos criterios al listado de directorios. También dejan definidas las alternativas de cookies e identificación de Nmap para una tanda posterior.

La [segunda tanda](escenarios-recursos-publicos.md) prueba identificación de recursos públicos: un README real frente a respuestas `200` genéricas y `404` en dos servidores.

La [tanda de acceso y HTTPS](escenarios-acceso-y-tls.md) prepara el mismo recurso con y sin autenticación y reutiliza los dos perfiles TLS ya controlados con OpenSSL.

## Qué hacer después del piloto

1. Con el diseño revisado, adquirir solo en el laboratorio autorizado y conservar comandos, reportes y controles según [la regla de evidencia](../README.md#evidencia). Registrar los avisos reales, no los esperados.
2. Revisar cobertura por etiqueta, familia y grupo. Si todos los avisos quedan sustentados, probar otra familia o documentar el límite; no convertir controles sin aviso, indeterminados ni fixtures sintéticos en negativos. Diversificar configuraciones ayuda solo si mejora la cobertura de evidencia y de grupos.
3. Entrenar M1 (Actividad 6) cuando haya suficientes grupos independientes para que entrenamiento y prueba tengan casos de ambas clases. Excluir variables que revelen la referencia o solo sean atajos del diseño, como el ID de escenario o un puerto asignado según la clase. Comparar B0, B1 y M1 sobre los mismos casos reservados (Actividad 7). Si no alcanza para una evaluación útil, explicar qué falta en lugar de presentar métricas concluyentes.
