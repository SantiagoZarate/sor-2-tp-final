# 7. Resultados y análisis

Esta sección interpreta las métricas de 6.4.5. La pregunta que guía el análisis no es solo qué método acierta más, sino **dónde y por qué** se equivoca cada uno.

### El escáner se equivoca de forma sistemática, no al azar

En los primeros 27 escenarios (cabeceras, identificación detrás de un proxy, listados, recursos públicos y acceso), todos los hallazgos adjudicados resultaron `SUSTENTADO`. Los 10 hallazgos `DESCARTADO` de desarrollo aparecen todos en las cuatro familias que se diseñaron leyendo la heurística de cada aviso en el código de Nikto. Esto obliga a leer los números con cuidado. Los reportes sí contienen hallazgos que no corresponden al estado real, pero no se distribuyen al azar: se concentran donde la herramienta **infiere** un hecho a partir de una señal indirecta. Como se vio en 6.3, esas inferencias cruzan de capa:

- la cabecera `Allow` se toma como si el método funcionara;
- un ETag de tres campos se toma como si contuviera un inodo;
- el hash de una página se usa para decidir si un recurso existe;
- el banner o el número de puerto se toman como el software real.

Cuando el aviso solo describe la respuesta (afirmaciones T1, como una cabecera ausente), el escáner no se equivocó nunca.

La consecuencia práctica para un analista es que la desconfianza no debe repartirse por igual. Un aviso que **describe** la respuesta se puede aceptar casi sin más; uno que **infiere** algo sobre el servicio necesita un control.

Con los CVE que acompañan a los avisos pasa lo mismo (Anexo D). El banner falso de S41 y S46 hereda el CVSS 9,8 de CVE-2021-41773, igual que el Apache real de S40, y los avisos falsos de soft-404 de S36 y S38 citan 21 CVE con puntajes de hasta 7,5. El CVSS mide qué tan grave es una vulnerabilidad si existe, pero no dice si existe en ese servidor.

### La verificación externa corrige la mayoría de los errores, y los que quedan marcan su límite

**[Figura 4]** *Métricas de B0, B1 y M1 sobre las 25 unidades de prueba (`results/graficos/metricas-m1.svg`). Fuente: elaboración propia.*

B1 eliminó 7 de los 10 falsos positivos de B0 en desarrollo, sin perder ningún hallazgo real (recall 1,00). Los tres errores que quedan tienen algo en común: **la evidencia externa coincide con el escáner**.

- **S41 y S46:** un servidor Python y un OpenResty envían exactamente el banner y la forma de respuesta de un Apache 2.4.49. Desde la red no hay nada que los distinga de un Apache real (S40).
- **S45:** la aplicación arma un ETag cuyo tamaño y fecha son reales, pero cuyo primer campo es un número de compilación. Como el inodo no tiene contraparte externa, B1 solo puede refutar los ETag incoherentes.

No son fallas de la implementación de B1, sino el **límite de lo que se puede saber desde afuera**. Para refutar esos casos hace falta información del interior del sistema: qué proceso escucha y qué devuelve `stat`. La referencia la tiene; un analista externo, no.

Las abstenciones de B1 también son informativas. Todas cayeron sobre hallazgos `DESCARTADO` (las páginas de reserva con un valor por solicitud en S36 y S38, y el servicio mudo de S43), así que no costaron ningún hallazgo real. En esos casos, B1 no tenía evidencia suficiente para refutar y prefirió no decidir. Para un analista, «revisar esto a mano» es una salida más útil que una confirmación incorrecta.

### El clasificador no supera a la regla y, sobre todo, la copia

M1 obtuvo un F1 de 0,81, frente al 0,91 de B1, sobre las mismas 25 unidades. El detalle muestra que **cambia unos errores por otros**:

- donde B1 se abstenía, M1 decide, y acierta: gana 2 verdaderos negativos;
- pero rechaza 3 hallazgos reales que B1 confirmaba: los archivos reales de S38 y S39, y el banner de S42;
- y repite los 3 falsos positivos de B1, porque S41 y S46 tienen exactamente el mismo vector de rasgos que S40, y S45 que S35. Ningún modelo puede separar dos puntos idénticos.

La variante sin la decisión de B1 como rasgo empeora a 6 falsos positivos y F1 0,74. Los coeficientes del modelo congelado lo confirman: los tres de mayor peso son los de la decisión de B1. Lo que M1 aprendió es, sobre todo, a reproducir la regla. Los 3 falsos negativos que agrega se explican por la escasez de ejemplos: cada familia tiene pocos grupos, y al dejar uno afuera, el entrenamiento queda con muy pocos casos de ese mecanismo.

**[Figura 5]** *Probabilidad P(SUSTENTADO) que M1 asigna a cada unidad de prueba y a las dos unidades reservadas (`results/graficos/probabilidades-m1.svg`). Fuente: elaboración propia.*

La Figura 5 muestra el problema más serio: **la confianza de M1 no indica si acierta**.

- Los banners falsos de S41 y S46 reciben P = 0,91, más que muchos aciertos.
- Cinco unidades quedan a menos de 0,1 del umbral, donde la decisión depende de un margen mínimo.
- En S47, el escenario reservado con autenticación, M1 da P = 0,19, una refutación aparentemente segura sobre un caso que **nadie** puede resolver sin credenciales. El rasgo que distingue ese caso (no hay ningún control concluyente) nunca apareció en el entrenamiento, así que el modelo extrapola sin advertirlo.

B1, en cambio, se abstuvo en S47, que es la respuesta correcta. Una probabilidad es una estimación aprendida de otros casos, no una confirmación.

Este resultado no demuestra que el aprendizaje automático sea inútil para el problema. Muestra que, con 30 unidades y rasgos que ya resume una regla explícita, el modelo no tiene información nueva que aprender. Para que un clasificador aporte algo, necesitaría rasgos que la regla no use, o muchos más grupos independientes por mecanismo.

## 7.1 Comparación con los objetivos

| Objetivo específico | Resultado obtenido | Estado |
| --- | --- | --- |
| 1. Construir un laboratorio controlado con escenarios en pares y controles internos | 48 escenarios en 12 proyectos de Docker Compose, cuatro familias de pares refutables y controles internos archivados para cada uno. La réplica en otro sistema operativo dio las mismas etiquetas. | Cumplido |
| 2. Obtener y normalizar los reportes de Nmap y Nikto | Reportes nativos conservados con su comando, salidas y código de retorno; 3870 observaciones normalizadas con su procedencia (archivo y posición). | Cumplido |
| 3. Diseñar un procedimiento de verificación independiente | Regla de adjudicación escrita (R1–R8), referencia con controles internos y B1 con evidencia externa, con pruebas que auditan la separación. B1 redujo los falsos positivos de 10 a 3 sin perder recall. En tres familias, B1 comparte algún control externo con la referencia, y eso está declarado. | Cumplido |
| 4. Implementar un clasificador supervisado con validación por grupos | Regresión logística con 30 rasgos externos, validación dejando un grupo afuera por vez y modelo congelado antes de la corrida reservada. No supera a B1. | Cumplido |
| 5. Comparar las decisiones con el estado real del laboratorio | B0, B1 y M1 comparados sobre las mismas unidades con precisión, recall, F1, FP, FN, abstención, matriz de errores, omisiones y tiempos, más la evaluación de los escenarios reservados. La muestra es chica: 25 unidades de prueba y 2 reservadas. | Cumplido |

El objetivo 4 se marca como cumplido porque consistía en **implementar y evaluar** el clasificador, no en que superara a la regla. La consigna pide explícitamente contrastar las hipótesis «sin presuponer que ML supera a las verificaciones deterministas».

## 7.2 Limitaciones identificadas

1. **Muestra chica.** Hay 30 unidades de desarrollo y 25 de prueba. Con B1 confirmando 19 unidades, un solo error cambia su precisión en unos 5 puntos. Tres grupos tienen una sola clase (ETag en Apache, soft-404 en Nginx y MariaDB): solo sirven para entrenar y no tienen métrica de prueba. Las réplicas en otro entorno prueban la reproducibilidad, pero no agregan casos independientes. Las diferencias entre B1 y M1 deben leerse como tendencias, no como estimaciones precisas.
2. **Validez externa acotada por el diseño.** Los escenarios se construyeron a partir de las heurísticas conocidas del escáner, y cada problema se sembró donde Nikto lo busca. Por eso, la proporción de avisos falsos (6 de 20) y el recall de detección de 1,00 describen este laboratorio, no lo que pasaría en un sistema real. El trabajo mide si la verificación corrige los errores del escáner, no con qué frecuencia el escáner los comete en general.
3. **B1 y la referencia no son completamente independientes.** En métodos HTTP, soft-404 e identificación comparten controles externos (por ejemplo, el mismo `PUT`). En esas familias, el acuerdo entre B1 y la referencia muestra que la regla interpreta bien el control, no que haya dos validaciones independientes. La referencia siempre agrega evidencia interna, pero lo ideal sería que no compartieran ningún control.
4. **La verificación externa tiene un límite que no se puede cruzar desde afuera.** Los tres errores residuales de B1 (banner falso y ETag coherente) no se pueden refutar con ningún control de red.
5. **La regla de adjudicación es una decisión propia.** El caso del banner falso se adjudicó según el software que atiende el puerto. Con una lectura textual del aviso («el banner anuncia esa versión»), S41 y S46 serían `SUSTENTADO`, y B1 no tendría errores en la familia de identificación. Las conclusiones sobre B1 dependen, en parte, de esa elección.
6. **M1 sin abstención y evaluado sobre pocos casos nuevos.** M1 siempre decide, aun cuando su probabilidad está cerca del umbral. Los escenarios reservados son solo 2 unidades de una sola familia: ilustran el comportamiento del modelo congelado, pero no permiten estimar su rendimiento.
7. **Cobertura parcial de la comparación.** TLS (S09, S10) se verificó solo con OpenSSL, sin escáneres. Los escenarios S01–S27 tienen su propia comparación entre B0 y B1, pero no entran al dataset de M1.

## 7.3 Propuestas de mejora y trabajo futuro

**Mejora principal: verificación con evidencia autenticada para los casos que la red no resuelve.**
Los tres errores de B1 tienen el mismo origen: el hecho afirmado está en el sistema operativo (el proceso que escucha, el inodo del archivo), y la red solo muestra lo que el servidor quiere mostrar. La mejora es agregar un **nivel de verificación autenticado**, similar al escaneo con credenciales que ofrecen herramientas como Greenbone/OpenVAS. Con acceso de solo lectura al host, consultaría el proceso que escucha en el puerto y el `stat` del archivo servido. Funcionaría así:

- B1 decide como hoy con la evidencia externa;
- cuando el aviso es de identificación o de ETag y la evidencia externa no puede refutarlo, la decisión pasa al nivel autenticado;
- si no hay credenciales, B1 se abstiene en vez de confirmar.

En este laboratorio, eso habría corregido los 3 falsos positivos residuales. El costo es operativo: hacen falta credenciales sobre el sistema auditado, que no siempre están disponibles. El diseño de la arquitectura ya lo permite, porque los controles internos existen y están archivados. Lo que falta es una regla que los use de forma explícita y separada de la referencia.

**Otras mejoras:**

- **Zona de abstención para M1.** Si M1 mandara a revisión las unidades con P entre 0,4 y 0,6, se abstendría en casos como S38, S39 y S42 (P ≈ 0,44–0,47), que hoy son falsos negativos. Esa zona debe fijarse **sin mirar** los escenarios reservados ya usados, y evaluarse con una corrida reservada nueva. No resolvería los errores con P = 0,91, que requieren rasgos nuevos.
- **Más grupos independientes por mecanismo.** S41 y S46 están en el mismo pliegue, así que cuando se prueba ese pliegue, M1 nunca vio un banner falso. Un tercer grupo con otro servidor permitiría saber si un rasgo nuevo, por ejemplo la comparación del banner con la huella de la respuesta, generaliza o solo memoriza.
- **Escenarios fuera de la cobertura del escáner.** Por ejemplo, escritura habilitada solo en un subdirectorio o un listado en una ruta que Nikto no prueba. Permitirían medir omisiones reales, que hoy son cero por diseño.
- **Más fuentes y más cobertura.** Agregar OpenVAS como tercera fuente y el script `ssl-enum-ciphers` de Nmap, para incorporar TLS a la comparación.
- **Compromiso verificable del modelo congelado.** Antes de adquirir una corrida reservada, publicar el hash del archivo del modelo ante un tercero (por ejemplo, enviarlo al docente). Así, la prueba de que no se modificó después no dependería solo del historial del propio repositorio.
