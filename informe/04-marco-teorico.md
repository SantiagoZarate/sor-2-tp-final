# 4. Marco teórico

Este trabajo se apoya en cuatro líneas de investigación: la fiabilidad de los escáneres de vulnerabilidades, la identificación de servicios en la red, el uso de aprendizaje automático para depurar los hallazgos y los problemas metodológicos de evaluar ese aprendizaje en seguridad. Para cada una se discute qué aporta al problema y qué deja sin resolver. Al final se explica qué lugar ocupa este trabajo entre ellas.

## 4.1 Fiabilidad de los escáneres y costo de los falsos positivos

**Lavens, Philippaerts y Joosen (2022)** midieron el rendimiento de 24 escáneres de vulnerabilidades web, de análisis estático (SAST) y dinámico (DAST), sobre el *OWASP Benchmark*: una aplicación con más de 2700 casos de prueba de 11 clases de vulnerabilidad, en la que se sabe de antemano cuáles son vulnerables. Encontraron que los escáneres de código fuente detectan más, pero con una tasa de falsos positivos mucho mayor, porque buscan patrones peligrosos en el código, y que distinguir una coincidencia explotable de una que no lo es es difícil. También encontraron que todas las herramientas fallan en ciertas clases, como el cruce de límites de confianza y el *path traversal*.

- **Qué aporta:** la idea metodológica central de este trabajo. Para medir falsos positivos hace falta una **verdad conocida** de antemano, y un banco de pruebas construido a propósito la provee. También aporta el diagnóstico de que los falsos positivos nacen de inferir a partir de un patrón.
- **Limitación frente al problema:** evalúa vulnerabilidades de **código de aplicación** (inyecciones, XSS) en un único programa Java, no la configuración del servidor ni la identificación de servicios, que es lo que informan Nikto y Nmap. Además, mide cuánto acierta cada herramienta, pero no propone cómo verificar un hallazgo concreto una vez emitido.

**AlAhmadi, Axon y Martinovic (2022)** estudiaron los falsos positivos desde el lado de quien los recibe. Hicieron una encuesta a 20 profesionales de centros de operaciones de seguridad y entrevistas a 21. Los participantes confirmaron que la tasa de falsos positivos es alta y que obliga a validar cada alarma a mano, con el riesgo de agotamiento y desensibilización. El estudio encontró además que muchas alarmas «falsas» son en realidad *benign triggers*: el patrón que buscaba la herramienta ocurrió, pero por una causa legítima. Los autores proponen que una buena alarma sea confiable, explicable, analítica, contextual y transferible.

- **Qué aporta:** la justificación del problema desde la práctica, y una distinción que este trabajo también usa. Un aviso de Nikto puede describir correctamente la respuesta (la cabecera `Allow` sí incluye `PUT`) y aun así afirmar algo falso sobre el servicio (que `PUT` funciona). Por eso la regla de adjudicación evalúa el **hecho afirmado**, no el texto del aviso. Las cinco propiedades orientaron también el diseño del reporte, que acompaña cada decisión con la evidencia que la sostiene.
- **Limitación frente al problema:** es un estudio cualitativo sobre las alarmas que reciben los SOC, no sobre reportes de escáneres de vulnerabilidades. Describe el problema, pero no mide ni propone un procedimiento para resolverlo.

## 4.2 Identificación de servicios: puertos, banners e imitaciones

Nmap identifica un servicio por dos vías: por el número de puerto, con una tabla de servicios conocidos, y por sondas que comparan la respuesta con una base de firmas. Nikto, por su parte, toma la versión del servidor sobre todo del banner `Server`. Las dos vías tienen límites estudiados.

**Izhikevich, Teixeira y Durumeric (2021)** analizaron dónde corren realmente los servicios en Internet con LZR, un escáner que identifica el protocolo de aplicación en lugar de suponerlo por el puerto. Mostraron que una parte importante de los servicios corre en puertos no estándar, que esos servicios tienden a ser menos seguros y que los estudios que asumen el protocolo por el puerto subestiman mucho la exposición real. LZR identifica el 88 % de los servicios con un solo paquete.

- **Qué aporta:** el fundamento para no confiar en el número de puerto como prueba de identidad. Es el caso de los escenarios en los que Nmap nombra un servicio por su puerto, aunque lo que escucha no habla ese protocolo, o no responde. El control externo de B1 (una sonda que verifica qué protocolo responde) sigue la misma idea que LZR.
- **Limitación frente al problema:** trabaja a escala de Internet, sobre el protocolo, y no sobre el producto ni la versión. No aborda el caso en que el servicio habla el protocolo correcto pero miente sobre qué software es.

**Srinivasa, Pedersen y Vasilomanolakis (2023)** abordaron justamente la imitación: los *honeypots* son sistemas que se hacen pasar por servicios reales, y su trabajo propone un marco de varias etapas para reconocerlos. No se basa solo en el banner, sino que combina varias técnicas de *fingerprinting* con un etiquetado estricto para reducir falsos positivos. Lo aplicaron en escaneos a escala de Internet.

- **Qué aporta:** la confirmación de que un servicio puede presentarse como otro, y de que para detectarlo hay que **cruzar varias señales**, no alcanza con leer el banner. Es el fenómeno que reproducen los escenarios con banner falso de este trabajo.
- **Limitación frente al problema:** su método aprovecha las imperfecciones de imitaciones conocidas. En este laboratorio, el servidor falso replica exactamente lo que ve el escáner (banner, página y forma de respuesta), así que ninguna combinación de señales externas lo distingue del real. Ese caso marca el límite de la verificación desde la red, que se discute en la sección 7.

Las otras dos heurísticas que estudia este trabajo tienen un fundamento normativo. La especificación de HTTP establece que la cabecera `Allow` solo **anuncia** los métodos de un recurso, y que el conjunto efectivamente permitido lo define el servidor en cada solicitud (Fielding et al., 2022). Por eso, un aviso basado en `Allow` no prueba que el método funcione. El aviso de inodo en el ETag, por su parte, nace de una vulnerabilidad de Apache 1.3 registrada en 2003, en la que el ETag revelaba el número de inodo del archivo (NIST, 2003). Nikto la sigue informando cuando el ETag tiene el formato de tres campos, aunque el primero no sea un inodo.

## 4.3 Aprendizaje automático para depurar hallazgos

**Millar et al. (2022)** propusieron un modelo de aprendizaje profundo «multivista» para decidir si un hallazgo de un escáner dinámico (DAST) es una vulnerabilidad verificada o un falso positivo. El modelo aprende varias representaciones del intercambio HTTP entre el escáner y la aplicación, con redes convolucionales y técnicas de procesamiento de lenguaje natural, y las combina para decidir. Con 91 324 hallazgos de 19 organizaciones, la combinación de vistas redujo la tasa de falsos positivos un 20 % y la de falsos negativos un 40 % frente a un modelo de una sola vista.

- **Qué aporta:** la evidencia de que el problema de este trabajo es real en la industria y de que un clasificador puede ayudar a resolverlo cuando hay **muchos** ejemplos etiquetados. También aporta la idea de usar como rasgos la evidencia del intercambio HTTP, que es lo que hace M1.
- **Limitación frente al problema:** las etiquetas son el resultado del triage de analistas, no un estado real verificado. El modelo aprende a reproducir esa decisión humana, con sus errores. Además, es una red profunda difícil de interpretar, entrenada con un volumen de datos que un laboratorio no puede igualar, y no informa qué hace cuando un caso es distinto de todo lo que vio.

**Kharkar et al. (2022)** aplicaron la misma idea al análisis estático de código. Entrenaron modelos de tipo *Transformer* para reconocer cuáles de los avisos de un detector de errores son falsos positivos, y mejoraron la precisión del analizador en un 17,5 %.

- **Qué aporta:** muestra que el filtrado aprendido de avisos es una línea consolidada, y que su beneficio se mide como mejora de la precisión **sobre la herramienta de base**, igual que aquí se mide M1 frente a B0.
- **Limitación frente al problema:** trabaja sobre código fuente, con un volumen de ejemplos de escala industrial y sin un estado de red que verificar. No compara el modelo con una regla de verificación explícita, que es la comparación que este trabajo considera decisiva.

## 4.4 Cómo evaluar el aprendizaje automático en seguridad

**Arp et al. (2022)** revisaron 30 artículos de las principales conferencias de seguridad de la década anterior y encontraron diez errores metodológicos frecuentes. Entre ellos están el sesgo de muestreo, las etiquetas inexactas, el *data snooping* (que información del conjunto de prueba influya en el entrenamiento), las correlaciones espurias, la elección de una línea base inadecuada y la evaluación solo en laboratorio. Mostraron con experimentos que cada uno puede inflar los resultados y llevar a conclusiones equivocadas, y propusieron recomendaciones para evitarlos.

- **Qué aporta:** una guía directa para el diseño experimental de este trabajo:
  - la validación por grupos y el congelamiento del modelo responden al *data snooping*;
  - la comparación con B0 y B1 responde a la línea base inadecuada: un clasificador solo vale si supera a la regla simple que ya existe;
  - la auditoría de los rasgos, que no pueden identificar el escenario, responde a las correlaciones espurias.
- **Limitación frente al problema:** es una guía general, no un método. Además, uno de sus errores, la **evaluación solo en laboratorio**, describe una limitación que este trabajo comparte y declara (sección 7.2). El laboratorio es la única forma de tener verdad conocida, pero sus tasas no se trasladan a sistemas reales.

**Kapoor y Narayanan (2023)** estudiaron la fuga de información entre entrenamiento y prueba (*leakage*) como causa de una crisis de reproducibilidad en la ciencia basada en aprendizaje automático. Encontraron que afecta al menos a 294 artículos de 17 disciplinas y propusieron una taxonomía de tipos de fuga y una ficha del modelo para documentarla. En un caso de estudio sobre predicción de guerras civiles, los modelos complejos que parecían superiores dejaron de superar a una regresión logística una vez corregida la fuga.

- **Qué aporta:** dos decisiones de este trabajo. La primera es separar por **grupos** las unidades relacionadas, porque dos escenarios del mismo par no son casos independientes. La segunda es preferir un modelo simple e interpretable, la regresión logística, como punto de partida: con pocos datos, un modelo complejo suele ganar por fuga, no por capacidad.
- **Limitación frente al problema:** no trata datos de seguridad ni escáneres. Tampoco resuelve qué hacer cuando, aun sin fuga, hay tan pocos grupos independientes que la estimación es inestable, que es la situación de este trabajo.

## 4.5 Abstenerse en lugar de decidir

**Barbero, Pendlebury, Pierazzi y Cavallaro (2022)** estudiaron clasificadores de *malware* que se degradan cuando aparecen muestras distintas de las de entrenamiento (*concept drift*). Revisaron Transcend, un marco de **clasificación con rechazo** basado en predicción conformal, que estima cuándo una predicción no es confiable y la retiene en lugar de emitirla. Formalizaron la teoría de la evaluación conformal, corrigieron sesgos experimentales de la evaluación original y presentaron una versión mejorada, TRANSCENDENT.

- **Qué aporta:** el fundamento de la **abstención** como resultado válido. B1 no solo confirma o refuta: cuando la evidencia no alcanza, devuelve `REVISAR`. Esa es la idea del rechazo, aplicada con una regla en vez de con un modelo. El trabajo también explica el fallo más serio de M1: un clasificador sin mecanismo de rechazo emite una probabilidad aparentemente segura sobre un caso que no se parece a nada de lo que vio, como S47.
- **Limitación frente al problema:** sus métodos necesitan un conjunto de calibración grande y separado del de entrenamiento, imposible de armar con 30 unidades. Por eso, en este trabajo la abstención se implementó en la regla determinista, y para M1 quedó como mejora propuesta (sección 7.3).

## 4.6 Síntesis y lugar de este trabajo

La literatura revisada coincide en tres puntos:

- los escáneres producen falsos positivos cuando infieren a partir de patrones;
- esos falsos positivos tienen un costo real para el analista;
- el aprendizaje automático puede filtrarlos, pero su evaluación es frágil.

Lo que no se encontró es un estudio que, para escáneres de **red y de configuración web** como Nmap y Nikto:

1. construya una verdad conocida por pares de escenarios que el escáner ve igual;
2. compare un clasificador no solo con aceptar el reporte, sino también con una **regla de verificación explícita** que use la misma evidencia;
3. trate la abstención como una salida legítima.

Los trabajos de triage aprendido (Millar et al., 2022; Kharkar et al., 2022) usan como etiqueta la decisión del analista y comparan contra la herramienta sola. Las guías metodológicas (Arp et al., 2022; Kapoor y Narayanan, 2023) indican cómo evaluar, pero no resuelven el problema de dominio. Este trabajo apunta a cubrir ese hueco, a escala de laboratorio. Su aporte no es un modelo mejor, sino una forma de medir **cuándo** la verificación y el aprendizaje automático agregan algo sobre lo que el escáner ya dice.
