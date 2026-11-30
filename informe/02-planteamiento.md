# 2. Planteamiento del problema

Las herramientas automáticas de reconocimiento y evaluación de vulnerabilidades, como Nmap y Nikto, son el primer paso de casi cualquier evaluación de seguridad. En minutos recorren puertos, identifican servicios y prueban miles de rutas y configuraciones conocidas de un servidor web. Esa velocidad tiene un costo: un aviso del escáner es una **hipótesis**, no una comprobación. Para producirlo, la herramienta suele aplicar una heurística sobre una señal indirecta, y no ejecuta la acción que el aviso afirma.

Tres ejemplos muestran cómo se pasa de la señal a la afirmación:

- **Métodos HTTP.** Si el servidor anuncia `PUT` en la cabecera `Allow`, el escáner informa que se pueden subir archivos. Pero la especificación de HTTP establece que esa cabecera solo *anuncia* los métodos de un recurso: el conjunto que se acepta en realidad lo decide el servidor en cada solicitud (Fielding et al., 2022). Un servidor puede anunciar `PUT` y rechazarlo.
- **ETag.** Si el ETag tiene tres campos, el escáner informa que filtra el número de inodo del archivo. Es una vulnerabilidad documentada desde 2003 en Apache (National Institute of Standards and Technology [NIST], 2003), pero el formato solo no prueba que el primer campo sea un inodo.
- **Identificación del servicio.** Si el banner dice «Apache/2.4.49», el escáner asocia al servicio las vulnerabilidades de esa versión. Pero el banner es un texto que el servidor elige enviar.

En los tres casos, la herramienta **infiere** un hecho sobre el sistema a partir de lo que ve en la red.

## Quién sufre el problema y qué consecuencias tiene

El problema recae, en primer lugar, sobre el **analista** que recibe el reporte: el *pentester*, el administrador o el equipo de seguridad que tiene que decidir qué avisos son reales. Puede cometer dos errores, y los dos tienen costo:

- **Aceptar todo** produce confirmaciones incorrectas. La organización gasta esfuerzo en corregir problemas que no existen, el informe pierde credibilidad y, sobre todo, el exceso de avisos falsos desgasta la atención del analista. En un estudio con profesionales de centros de operaciones de seguridad (SOC), AlAhmadi et al. (2022) encontraron que la validación manual de alarmas, en su mayoría falsos positivos, lleva al agotamiento y a la desensibilización: el analista termina ignorando alarmas.
- **Descartar sin comprobar** produce omisiones. Un aviso real que se ignora porque «el escáner suele equivocarse» deja abierta una vía de ataque.

La segunda consecuencia es grave porque la explotación de vulnerabilidades es una vía de entrada en crecimiento. El *Data Breach Investigations Report* de 2024 registró que la explotación de vulnerabilidades fue el paso de acceso inicial en el 14 % de las brechas analizadas, casi el triple que el año anterior (Verizon, 2024). Cuando un aviso se descarta sin mirarlo, ese riesgo queda sin tratar.

El problema no es solo de las herramientas de red. Lavens et al. (2022) evaluaron 24 escáneres de aplicaciones web sobre un mismo conjunto de casos de prueba. Encontraron que los escáneres de código fuente detectan más vulnerabilidades, pero con muchos más falsos positivos, porque trabajan por coincidencia de patrones, y que distinguir una coincidencia explotable de una que no lo es «es difícil». La dificultad es la misma que en los ejemplos de arriba: la herramienta ve un patrón, no el efecto.

## Por qué vale la pena resolverlo

La respuesta habitual al exceso de avisos es la revisión manual, que no escala, o la priorización automática, que ordena los avisos pero no dice cuáles son ciertos. Una tercera opción, cada vez más explorada, es entrenar un clasificador con las decisiones pasadas de los analistas (Millar et al., 2022). Esa opción tiene dos riesgos:

- **La verdad no se conoce.** Si las etiquetas son decisiones humanas, el modelo aprende a imitar al analista, no a reconocer el estado real del sistema.
- **La evaluación es frágil.** El aprendizaje automático aplicado a seguridad es propenso a errores de evaluación que inflan los resultados, como la fuga de información entre entrenamiento y prueba (Arp et al., 2022).

Falta entonces una forma de responder, con evidencia y frente a una verdad conocida, **qué hallazgos del escáner se sostienen**, cuándo conviene abstenerse y si un clasificador mejora esa decisión o solo la imita. Este trabajo aborda ese problema en un laboratorio controlado, donde el estado real de cada servicio se conoce por construcción. Allí compara tres decisiones: aceptar el reporte tal cual, verificarlo con controles externos complementarios y usar un clasificador supervisado.
