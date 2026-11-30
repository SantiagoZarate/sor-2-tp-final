# 7. Resultados y análisis

Esta sección interpreta las métricas de 6.4.5. La pregunta que guía el análisis no es solo qué método acierta más, sino **dónde y por qué** se equivoca cada uno.

### El escáner se equivoca de forma sistemática, no al azar

En los primeros 27 escenarios (cabeceras, identificación detrás de un proxy, listados, recursos públicos y acceso), todos los hallazgos adjudicados resultaron `SUSTENTADO`. Los 10 hallazgos `DESCARTADO` de desarrollo aparecen todos en las cuatro familias que se diseñaron leyendo la heurística de cada aviso en el código de Nikto. Esto obliga a leer los números con cuidado. Los reportes sí contienen hallazgos que no corresponden al estado real, pero no se distribuyen al azar: se concentran donde la herramienta **infiere** un hecho a partir de una señal indirecta. Como se vio en 6.3, esas inferencias cruzan de capa:

- la cabecera `Allow` se toma como si el método funcionara;
- un ETag de tres campos se toma como si contuviera un inodo;
- el hash de una página se usa para decidir si un recurso existe;
- el banner o el número de puerto se toman como el software real.

Las afirmaciones T1 adjudicadas, que describen atributos de la respuesta, resultaron sustentadas.

La consecuencia práctica para un analista es priorizar la verificación de los avisos que **infieren** un hecho sobre el servicio. Para los que **describen** la respuesta, repetir una solicitud comparable permite comprobar la observación.

Con los CVE que acompañan a los avisos pasa lo mismo (Anexo D). El banner falso de S41 y S46 hereda el CVSS 9,8 de CVE-2021-41773, igual que el Apache real de S40, y los avisos falsos de soft-404 de S36 y S38 citan 21 CVE con puntajes de hasta 7,5. El CVSS mide qué tan grave es una vulnerabilidad si existe, pero no dice si existe en ese servidor.

### Qué corrige B1 y qué evidencia faltó en los errores residuales

**[Figura 4]** *Métricas de verificación de B0, B1 y M1 sobre las 25 unidades de la validación cruzada (`results/graficos/metricas-m1.svg`). Fuente: elaboración propia.*

B1 eliminó 7 de los 10 falsos positivos de B0 en las 30 unidades de desarrollo y confirmó las 20 unidades sustentadas. Ese *recall* de verificación (1,00) mide qué hizo B1 con los hallazgos ya reportados; la detección inicial se midió por separado, sobre condiciones sembradas. En los tres falsos positivos residuales, los controles de B1 no contradijeron el aviso:

- **S41 y S46:** los atributos externos medidos no distinguieron los banners falsos del Apache de S40. La referencia los refutó con el inventario interno de procesos y binarios.
- **S45:** el tamaño y la fecha del ETag concuerdan con las cabeceras de respuesta, pero esa coherencia no prueba que el primer campo sea un inodo. La referencia lo contrastó con el resultado de `stat`.

Los casos muestran un límite de los controles y atributos seleccionados. El experimento no permite descartar que otras fuentes o controles externos distingan esos casos.

Las abstenciones de B1 también son informativas. Todas cayeron sobre hallazgos `DESCARTADO` (las páginas de reserva con un valor por solicitud en S36 y S38, y el servicio mudo de S43), así que no costaron ningún hallazgo real. En esos casos, B1 no tenía evidencia suficiente para refutar y prefirió no decidir. Para un analista, «revisar esto a mano» es una salida más útil que una confirmación incorrecta.

### El clasificador no supera a la regla y, sobre todo, la copia

M1 obtuvo un F1 de 0,81, frente al 0,91 de B1, sobre las mismas 25 unidades. El detalle muestra que **cambia unos errores por otros**:

- donde B1 se abstenía, M1 decide, y acierta: gana 2 verdaderos negativos;
- pero rechaza 3 hallazgos sustentados que B1 confirmaba: los archivos reales de S38 y S39, y el banner de S42. Son falsos negativos de verificación, pues los avisos ya se habían producido;
- y repite los 3 falsos positivos de B1. Los banners de S41 y S46 tienen el mismo vector de atributos que el de S40; el ETag de S45, el mismo que el de S35. Con esa representación, M1 asigna la misma probabilidad a ambos lados de cada comparación.

La variante sin la decisión de B1 como rasgo pasa a 6 falsos positivos y F1 0,74. Los tres coeficientes de mayor magnitud del modelo congelado corresponden a la decisión de B1. Ambos resultados indican que M1 dependió en gran medida de la regla. La escasez de ejemplos de cada mecanismo en los pliegues de entrenamiento podría contribuir a los tres falsos negativos; el diseño no permite aislar su causa.

**[Figura 5]** *Probabilidad P(SUSTENTADO) que M1 asigna a cada unidad de prueba y a las dos unidades reservadas (`results/graficos/probabilidades-m1.svg`). Fuente: elaboración propia.*

La Figura 5 muestra el problema más serio: **la confianza de M1 no indica si acierta**.

- Los banners falsos de S41 y S46 reciben P = 0,91, más que muchos aciertos.
- Cinco unidades quedan a menos de 0,1 del umbral, donde la decisión depende de un margen mínimo.
- En S47, el escenario reservado con autenticación, M1 da P = 0,19 y refuta pese a que los controles disponibles dejaron la etiqueta indeterminada. El rasgo que indica ausencia de un control concluyente no apareció en el entrenamiento.

B1, en cambio, se abstuvo en S47, que es la respuesta correcta. Una probabilidad es una estimación aprendida de otros casos, no una confirmación.

En las 25 unidades de la validación cruzada, el clasificador resolvió dos abstenciones de B1 pero agregó tres falsos negativos y retuvo sus tres falsos positivos. Esa diferencia identifica límites concretos de ambos enfoques y da motivos para evaluar otros atributos y más grupos independientes en una segunda fase. Las dos unidades reservadas ilustran el comportamiento del modelo congelado por separado.

## 7.1 Comparación con los objetivos

| Objetivo específico | Resultado obtenido | Estado |
| --- | --- | --- |
| 1. Construir un laboratorio controlado con escenarios en pares y controles internos | 48 escenarios en 12 proyectos de Docker Compose, cuatro familias de pares refutables y controles internos archivados para cada uno. La réplica en otro sistema operativo dio las mismas etiquetas. | Cumplido |
| 2. Obtener y normalizar los reportes de Nmap y Nikto | Reportes nativos conservados con su comando, salidas y código de retorno; 3870 observaciones normalizadas con su procedencia (archivo y posición). | Cumplido |
| 3. Diseñar un procedimiento de verificación auditable | Regla de adjudicación escrita (R1–R8), B1 con evidencia externa y pruebas que auditan que B1 no lea evidencia interna. La referencia incorpora controles internos y comparte algunos controles externos con B1 en tres familias. | Cumplido |
| 4. Implementar un clasificador supervisado con validación por grupos | Regresión logística con 30 rasgos externos, validación dejando un grupo afuera por vez y modelo congelado antes de la corrida reservada. No supera a B1. | Cumplido |
| 5. Comparar las decisiones con el estado real del laboratorio | Métricas de verificación de B0 y B1 sobre 30 unidades y de los tres métodos sobre las mismas 25 unidades de validación cruzada. Las omisiones de detección, los tiempos por etapa y las dos unidades reservadas se informan por separado. | Cumplido |

El objetivo 4 se marca como cumplido porque consistía en **implementar y evaluar** el clasificador, no en que superara a la regla. La consigna pide explícitamente contrastar las hipótesis «sin presuponer que ML supera a las verificaciones deterministas».

## 7.2 Limitaciones identificadas

1. **Muestra chica.** De las 30 unidades de desarrollo, solo 25 se evalúan fuera de muestra en la validación cruzada. Con B1 confirmando 19 de esas unidades, un solo error cambia su precisión en unos 5 puntos. Las 5 unidades restantes pertenecen a tres grupos de una sola clase (ETag en Apache, soft-404 en Nginx y MariaDB) y se usan solo para entrenar en la validación. Las réplicas no agregan casos independientes. La comparación con M1 describe las 25 unidades evaluadas.
2. **Validez externa acotada por el diseño.** Los escenarios se construyeron a partir de las heurísticas conocidas del escáner, y cada problema se sembró donde Nikto lo busca. Por eso, la proporción de avisos falsos (6 de 20) y el recall de detección de 1,00 describen este laboratorio, no lo que pasaría en un sistema real. El trabajo mide si la verificación corrige los errores del escáner, no con qué frecuencia el escáner los comete en general.
3. **Independencia parcial de B1 y la referencia.** En métodos HTTP, soft-404 e identificación comparten controles externos. El acuerdo refleja en parte esa evidencia compartida; los controles internos exclusivos de la referencia no eliminan esa dependencia.
4. **Cobertura de los controles externos.** Las señales observadas para los dos banners falsos y el ETag coherente fueron compatibles con los avisos. Los resultados se limitan a los controles y atributos que se utilizaron.
5. **La regla de adjudicación es una decisión propia.** El caso del banner falso se adjudicó según el software que atiende el puerto. Con una lectura textual del aviso («el banner anuncia esa versión»), S41 y S46 serían `SUSTENTADO`, y B1 no tendría errores en la familia de identificación. Las conclusiones sobre B1 dependen, en parte, de esa elección.
6. **M1 sin abstención y evaluado sobre pocos casos nuevos.** M1 siempre decide, aun cuando su probabilidad está cerca del umbral. Los escenarios reservados son solo 2 unidades de una sola familia: ilustran el comportamiento del modelo congelado, pero no permiten estimar su rendimiento.
7. **Cobertura parcial de la comparación.** TLS (S09, S10) se verificó solo con OpenSSL, sin escáneres. Los escenarios S01–S27 tienen su propia comparación entre B0 y B1, pero no entran al dataset de M1.

## 7.3 Propuestas de mejora y trabajo futuro

**Mejora principal: evaluar evidencia autenticada cuando los controles externos actuales no son concluyentes.**
En los tres errores residuales de B1, la referencia sustenta su decisión con evidencia del sistema operativo: el inventario de procesos o los metadatos del archivo. Una segunda fase podría evaluar un **nivel de verificación autenticado** de solo lectura:

- B1 decide como hoy con la evidencia externa;
- cuando el aviso es de identificación o de ETag y los controles externos disponibles no son concluyentes, la decisión pasa al nivel autenticado;
- si no hay credenciales, B1 se abstiene en vez de confirmar.

La evidencia interna archivada permite formular la hipótesis de que esta verificación corregiría los tres falsos positivos residuales. Para medir su aporte habría que evaluar la regla con casos nuevos y una referencia que no reutilice los mismos controles. El costo operativo es conseguir acceso de solo lectura al sistema auditado.

**Otras mejoras:**

- **Zona de abstención para M1.** Si M1 mandara a revisión las unidades con P entre 0,4 y 0,6, se abstendría en casos como S38, S39 y S42 (P ≈ 0,44–0,47), que hoy son falsos negativos. Esa zona debe fijarse **sin mirar** los escenarios reservados ya usados, y evaluarse con una corrida reservada nueva. No resolvería los errores con P = 0,91, que requieren rasgos nuevos.
- **Más grupos independientes por mecanismo.** S41 y S46 están en el mismo pliegue, así que cuando se prueba ese pliegue, M1 nunca vio un banner falso. Un tercer grupo con otro servidor permitiría saber si un rasgo nuevo, por ejemplo la comparación del banner con la huella de la respuesta, generaliza o solo memoriza.
- **Cobertura de detección más amplia.** Incorporar condiciones fuera de las comprobadas en el inventario actual para evaluar omisiones en un universo más representativo.
- **Más fuentes y más cobertura.** Agregar OpenVAS como tercera fuente y el script `ssl-enum-ciphers` de Nmap, para incorporar TLS a la comparación.
- **Compromiso verificable del modelo congelado.** Antes de adquirir una corrida reservada, publicar el hash del archivo del modelo ante un tercero (por ejemplo, enviarlo al docente). Así, la prueba de que no se modificó después no dependería solo del historial del propio repositorio.
