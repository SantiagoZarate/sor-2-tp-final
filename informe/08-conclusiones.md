# 8. Conclusiones y trabajo futuro

## 8.1 Respuesta a la pregunta de investigación

La pregunta planteada en 3.1 era en qué medida la evidencia técnica complementaria y un clasificador supervisado permiten distinguir hallazgos sustentados de hallazgos incorrectos o inciertos, frente a aceptar directamente lo que reportan las herramientas. La respuesta de este trabajo tiene tres partes.

**Aceptar el reporte tal cual dejó 10 falsos positivos en las 30 unidades de desarrollo.** Los errores se concentraron en las cuatro familias diseñadas para observar inferencias incorrectas: métodos HTTP, ETag, existencia de recursos e identificación del software. Los avisos adjudicados que solo describían la respuesta HTTP resultaron sustentados en el laboratorio.

**B1 redujo de 10 a 3 los falsos positivos y confirmó las 20 unidades sustentadas** del conjunto de desarrollo. Su *recall* de verificación de 1,00 se refiere a hallazgos reportados. El *recall* de detección también fue de 1,00, pero sobre las 14 condiciones presentes del inventario evaluable. Son métricas de etapas y unidades distintas. Los controles externos utilizados no refutaron los dos banners falsos ni el ETag coherente; la referencia los adjudicó con evidencia interna. Esto delimita lo que se pudo establecer con esos controles, sin demostrar que otras comprobaciones externas sean insuficientes.

**M1 obtuvo un F1 de 0,81 frente a 0,91 de B1 en las mismas 25 unidades de validación cruzada.** M1 resolvió dos abstenciones de la regla, pero mantuvo sus tres falsos positivos y agregó tres falsos negativos de verificación. Al quitar la decisión de B1 de los atributos, el F1 de M1 bajó a 0,74, lo que indica que dependía en gran medida de la regla. Las dos unidades reservadas ilustran por separado el comportamiento del modelo congelado: en S47 refutó pese a que la evidencia disponible dejó el caso indeterminado.

**Alcance de la comparación.** El laboratorio tiene 48 escenarios; el conjunto de desarrollo, 30 unidades; y la comparación con M1, 25 unidades evaluadas fuera de muestra. Dentro de ese conjunto, la comparación permite identificar qué corrige cada enfoque y dónde agrega errores. El rendimiento observado no se extrapola a los 48 escenarios ni a otras configuraciones.

**Independencia parcial.** B1 y el procedimiento de adjudicación de referencia comparten algunos controles externos en métodos HTTP, soft-404 e identificación de servicios. La referencia agrega evidencia interna que B1 no consulta, pero el acuerdo entre ambos refleja en parte los controles compartidos. La lectura del banner como afirmación sobre el software instalado también condiciona la interpretación de los errores (sección 7.2).

## 8.2 Aportes del trabajo

1. **Un criterio práctico para el analista.** No todos los avisos merecen la misma desconfianza. Los que describen la respuesta se pueden aceptar; los que infieren un hecho de otra capa (métodos, inodos, existencia de recursos, identidad del software) necesitan un control. El análisis por capas de 6.3 explica por qué.
2. **Un laboratorio de pares refutables con verdad conocida.** 48 escenarios en Docker Compose, organizados en pares que el escáner ve igual pero cuyo estado real difiere, cada uno con sus controles internos archivados. Se diseñaron leyendo la heurística de cada aviso en el código de la herramienta, y se replicaron en otro sistema operativo con las mismas etiquetas.
3. **Un procedimiento de verificación auditable.** Una regla de adjudicación escrita, controles externos compartidos documentados y pruebas de que B1 y los rasgos de M1 no leen evidencia interna. Toda la evidencia, con su comando, salida y código de retorno, queda conservada y enlazada desde los reportes.
4. **Una evaluación honesta del clasificador.** Validación por grupos para que un mismo escenario no esté en entrenamiento y prueba, un modelo congelado antes de adquirir los escenarios reservados y una variante sin los rasgos de B1 que muestra qué aprendió en realidad. El valor de M1 en este trabajo está en haber medido sus límites, no en su rendimiento.
5. **Un sistema reproducible.** Desde el laboratorio hasta los gráficos, cada resultado publicado se regenera desde el código y se compara con la versión guardada mediante 101 pruebas automáticas.

## 8.3 Trabajo futuro

Para una segunda fase opcional, se propone **evaluar la verificación autenticada de solo lectura** cuando los controles externos utilizados no sean concluyentes. También se puede evaluar la abstención de M1, sumar grupos independientes y ampliar la cobertura de detección. Estas propuestas se detallan en 7.3.
