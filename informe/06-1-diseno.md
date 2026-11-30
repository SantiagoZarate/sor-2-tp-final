# 6. Implementación y desarrollo

## 6.1 Diseño de la solución

### Arquitectura general

La solución es una cadena de procesamiento en cinco etapas, que se muestra en la Figura 1:

1. **Laboratorio.** Cada escenario (S01–S48) es un contenedor Docker con una configuración conocida. Todos corren en una máquina virtual Debian aislada y publican sus puertos solo en `127.0.0.1`.
2. **Adquisición.** Un script por familia de escenarios levanta los contenedores y ejecuta tres tipos de herramientas:
   - los escáneres (Nmap y Nikto);
   - los controles externos (curl, OpenSSL y sondas TCP), que ven el servicio igual que un atacante;
   - los controles internos, ejecutados dentro del contenedor (configuración efectiva, `stat`, `/proc`, árbol de archivos y registros), que el escáner no puede ver.

   Todo se guarda como evidencia cruda: para cada comando, el comando mismo, su salida estándar, su salida de errores y su código de retorno.
3. **Normalización.** Un parser convierte los reportes nativos (XML de Nmap y JSON de Nikto) en una estructura común de 3870 observaciones, sin perder de qué reporte y de qué posición sale cada una.
4. **Adjudicación y decisión.** Cada familia selecciona las observaciones que se pueden verificar y las convierte en **afirmaciones**. A partir de ahí hay dos caminos con distintos permisos de acceso a la evidencia:
   - la **referencia** etiqueta cada afirmación con toda la evidencia, interna y externa, y define la verdad;
   - los **decisores** (B0, B1 y M1) deciden con lo que se ve desde afuera.
5. **Comparación.** Las decisiones se cruzan con la referencia para calcular las métricas, la matriz de errores y las omisiones del escáner, y se generan los reportes y los gráficos.

**[Figura 1]** *Arquitectura del sistema de verificación de hallazgos: adquisición, normalización, referencia, decisores y comparación. Fuente: elaboración propia.*

### Decisiones de diseño

**1. Separar la referencia de los decisores según el tipo de evidencia.**
Es la decisión central del diseño. La referencia usa controles internos, que muestran el estado real del servicio; los decisores solo pueden usar evidencia externa, la misma que tendría un analista que audita un sistema desde la red.

- **Por qué:** si B1 o M1 leyeran la configuración o `stat`, acertarían copiando la respuesta, no verificando. En aprendizaje automático esto se llama **fuga de datos** (*data leakage*): el modelo accede a información que en la práctica no tendría.
- **Cómo se garantiza:** los tests auditan qué archivos abre cada decisor y fallan si alguno lee evidencia interna. Tampoco son rasgos de M1 el identificador del escenario, el puerto ni la cantidad de avisos.
- **Independencia parcial:** B1 y la referencia reutilizan controles externos de métodos HTTP, soft-404 e identificación (respectivamente, solicitudes HTTP, comparaciones de respuestas y sondas de protocolo). En esas familias, el acuerdo refleja en parte la evidencia compartida. La referencia agrega controles internos, como la configuración, el árbol de archivos o el inventario de procesos.

**2. Una regla de adjudicación explícita: se evalúa la afirmación, no el texto ni el impacto.**
Muchos avisos son literalmente ciertos, pero lo que implican es falso. «'PUT' method could allow clients to save files» es cierto como lectura de la cabecera `Allow`, pero falso si el `PUT` real devuelve 405. Por eso cada aviso se lee en tres niveles:

| Nivel | Ejemplo | ¿Se etiqueta? |
| --- | --- | --- |
| Texto literal | «'PUT' method could allow clients to save files on the web server.» | No; se conserva para la trazabilidad. |
| Afirmación sobre la instancia | «En esta instancia, un cliente sin credenciales puede guardar archivos con `PUT`.» | **Sí.** |
| Impacto | «Un atacante podría subir una *webshell*.» | No: un hallazgo de configuración no equivale a una vulnerabilidad explotable. |

La regla también distingue dos tipos de afirmación:

- **T1:** describe un atributo de la respuesta, como una cabecera ausente. Se verifica repitiendo la solicitud.
- **T2:** infiere algo que la respuesta no muestra, como que un recurso existe, que un método funciona o qué software atiende el puerto. Se verifica con un control distinto.

Las métricas de T1 y T2 se informan por separado, porque todos los errores del escáner que se encontraron son T2.

El caso más discutible es un banner `Server: Apache/2.4.49` en un servidor que no es Apache. Se decidió adjudicar **qué software atiende el puerto**, no qué dice el banner, así que el aviso de Nikto «Apache/2.4.49 appears to be outdated» queda `DESCARTADO`. Con la lectura textual («el banner anuncia 2.4.49») quedaría `SUSTENTADO`. Se eligió la primera lectura porque es la que importa para decidir si el hallazgo requiere acción: actualizar un Apache que no existe no corrige nada. La regla completa, con sus ocho criterios y los casos límite, está en el Anexo A.

**3. Tres etiquetas y la posibilidad de abstenerse.**
La referencia usa `SUSTENTADO`, `DESCARTADO` e `INDETERMINADO`. Este último se usa cuando el control no se puede ejecutar, da resultados contradictorios o el rechazo depende de credenciales: un `401` no alcanza para descartar que el método funcione con un usuario válido.

- B1 puede **abstenerse** (`REVISAR`) en lugar de forzar una decisión. La abstención se mide aparte y, si el aviso era sustentado, cuenta como un falso negativo.
- Los casos `INDETERMINADO` nunca se usan para entrenar a M1, porque no tienen una verdad conocida.

**4. La unidad de análisis es el mecanismo × escenario.**
Un mismo mecanismo puede producir cientos de avisos casi idénticos. Si se contaran uno por uno, un solo escenario dominaría las métricas y el entrenamiento. Por eso:

- los avisos de un mismo mecanismo en un escenario forman una sola unidad;
- las afirmaciones que solo pueden ser falsas porque otra lo es se **ligan** a la principal y no suman;
- las réplicas en otra corrida tampoco suman.

**5. Familias diseñadas a partir de la heurística del escáner.**
Entre los hallazgos adjudicados de los primeros 27 escenarios no hubo descartados. Para obtener hallazgos refutables, se revisó qué señal usa cada aviso de Nikto 2.6.1 y se construyeron pares en los que la señal admite interpretaciones distintas:

| Familia | Señal del escáner | Cómo se la engaña |
| --- | --- | --- |
| Métodos HTTP | Solo la cabecera `Allow` | Se anuncia `PUT`, pero el servidor lo rechaza. |
| ETag con inodo | Cualquier ETag de tres campos | El primer campo no es un inodo. |
| Soft-404 dinámico | El hash de la respuesta frente al de una ruta aleatoria | Una página de reserva con un valor distinto en cada respuesta. |
| Identificación de servicios | La tabla de puertos y el banner `Server` | Un puerto «de MySQL» sin MySQL; un banner Apache falso. |

Cada familia es un módulo con la misma interfaz: qué se adjudica, cómo lo etiqueta la referencia y cómo decide B1. Así, agregar una familia no obliga a cambiar el parser ni el comparador.

**6. Evidencia cruda y corridas que no se sobrescriben.**
Cada adquisición va a un directorio nuevo (`r01`, `r02`, `r03`), con el comando, su salida estándar, su salida de errores y su código de retorno. De este modo:

- cualquier etiqueta se puede rastrear hasta el comando que la sustenta;
- si cambia la regla de adjudicación, se recalculan las etiquetas sin repetir los escaneos;
- una réplica en otro entorno se compara aviso por aviso con la original.

**7. Decidir antes de mirar la verdad y congelar el modelo.**
El comparador calcula las decisiones de B0 y B1 antes de leer la referencia. M1 se guardó en un archivo JSON con sus coeficientes **antes** de crear los escenarios reservados S47 y S48. Ese archivo se aplica sin scikit-learn, y un test verifica que da las mismas probabilidades que el modelo original.
