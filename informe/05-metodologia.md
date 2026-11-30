# 5. Metodología

## 5.1 Enfoque metodológico

El trabajo sigue un **diseño experimental en laboratorio controlado**. La variable que se manipula es el método de decisión que se aplica a cada hallazgo:

- **B0:** aceptar el reporte del escáner tal cual;
- **B1:** verificar el hallazgo con reglas técnicas explícitas sobre evidencia externa;
- **M1:** un clasificador supervisado.

Las variables de verificación se miden sobre hallazgos ya reportados: precisión, *recall*, F1, falsos positivos, falsos negativos y fracción de abstención. La detección inicial se evalúa por separado: se mide si el escáner reportó cada condición sembrada dentro del universo evaluable (sección 6.4.5).

Se eligió este diseño porque la pregunta de investigación exige conocer el **estado real** de cada servicio para saber si un hallazgo es correcto. En un sistema de producción ese estado no se conoce con certeza: un hallazgo dudoso quedaría sin verdad contra la cual compararlo, y no se podrían contar los falsos positivos. En un laboratorio propio, en cambio, la verdad se conoce **por construcción**, porque cada escenario se configura a propósito. Además, se comprueba con **controles internos** que el escáner no puede ver: la configuración efectiva del servidor, `stat` sobre los archivos, el inventario de procesos en `/proc`, el árbol de archivos y los registros de acceso.

El diseño tiene cinco controles de validez:

1. **Escenarios en pares.** Cada familia de hallazgos se construye con pares de escenarios que el escáner observa igual (la misma cabecera `Allow`, el mismo formato de ETag, el mismo banner `Server`) pero cuyo estado real difiere. Así, la diferencia entre un hallazgo sustentado y uno incorrecto no depende de algo que el escáner vea, sino de lo que realmente ocurre en el servidor.
2. **Unidad de análisis.** Se cuenta cada combinación de **mecanismo × escenario**, no cada aviso. Un mismo mecanismo puede producir cientos de avisos: por ejemplo, una página de reserva que hace que Nikto informe 919 rutas inexistentes cuenta como una sola unidad. Las afirmaciones ligadas a otra y las réplicas en otra corrida tampoco suman unidades.
3. **Regla de adjudicación fija.** Antes de comparar, cada afirmación se etiqueta como `SUSTENTADO`, `DESCARTADO` o `INDETERMINADO` según una regla escrita. La regla evalúa el hecho que el aviso atribuye a la instancia (el método funciona, el recurso existe, ese software atiende el puerto). B1 y la referencia comparten controles externos en métodos HTTP, soft-404 e identificación de servicios. La referencia agrega controles internos que B1 no lee. Limitar el acceso a esos controles evita que B1 utilice la etiqueta o su evidencia interna, pero el uso de observaciones externas compartidas impide tratar ambos procedimientos como completamente independientes.
4. **Validación por grupos.** Para evaluar el clasificador se deja afuera un grupo de escenarios relacionados por vez. Así, el modelo nunca se prueba sobre un escenario cuyo par haya visto en el entrenamiento.
5. **Corrida reservada y réplica.**
   - El clasificador se **congeló** en un archivo versionado antes de crear y escanear dos escenarios reservados (S47 y S48). Lo prueba el orden del historial de Git: el commit del congelamiento es anterior al que agrega esos escenarios, y el archivo del modelo no cambió después.
   - Las adquisiciones se repitieron en un segundo entorno (una máquina virtual Debian) para comprobar que los resultados no dependen del equipo donde se tomaron.

El trabajo se limita a sistemas propios y aislados: todos los servicios del laboratorio se publican solo en la interfaz local (`127.0.0.1`) y no se escaneó ningún sistema de terceros.

## 5.2 Herramientas y justificación

| Herramienta | Propósito en el trabajo | Por qué esta y no otra |
| --- | --- | --- |
| **Docker** con Docker Compose | Levantar cada escenario como un contenedor con una configuración conocida y versionada (`compose.yaml` y archivos de configuración). | Un contenedor por escenario se crea y se destruye en segundos y siempre parte del mismo estado, algo necesario para 48 escenarios. Una máquina virtual por escenario sería mucho más pesada. Además, Docker permite fijar cada imagen por su *digest*, lo que hace reproducible el laboratorio. |
| **Máquina virtual Debian 13** (arm64) | Entorno aislado donde corren Docker, Nmap y Nikto. Los 48 escenarios se adquirieron en la VM al menos una vez. | Aísla el laboratorio y las herramientas de pentesting del equipo personal: no hace falta instalar escáneres ni dependencias en el host. Las cuatro familias de hallazgos refutables (S28–S44) tienen además una primera corrida en el host macOS con OrbStack, el entorno Docker que se usaba habitualmente. Su réplica en la VM sirvió para comprobar que los resultados no dependen del sistema operativo. |
| **Nmap** 7.98 (`r01`) y 7.95 (`r02`) | Descubrir puertos, servicios y versiones (`-sV`) y los métodos HTTP anunciados (`http-methods`), con salida XML. | Lo exige la consigna. Además, es el estándar de facto para el reconocimiento de red, y su salida XML se procesa sin depender del formato de texto. |
| **Nikto** 2.6.1 | Detectar problemas de configuración web, con reporte JSON. | Lo exige la consigna. Su código es abierto: se pudo leer la heurística de cada aviso y diseñar escenarios donde esa heurística falla. |
| **curl** y **OpenSSL** | Controles activos externos: métodos HTTP reales (`OPTIONS`, `PUT`, `DELETE`), cabeceras, cuerpos de respuesta y versiones de TLS. | Son no invasivos, se pueden automatizar en scripts y dejan una salida de texto que se puede archivar como evidencia. Un proxy interactivo como Burp Suite no deja un registro reproducible comando por comando. |
| **Python** 3.12 con la biblioteca estándar (`json`, `csv`, `xml.etree`) | Parser de reportes, verificación B1 y armado de la referencia. | Con la biblioteca estándar alcanza para estos formatos, y el núcleo del trabajo corre con un `python3` sin dependencias. Por eso no se usaron pandas ni lxml, aunque la consigna los sugiere. |
| **scikit-learn** 1.9.1 | Clasificador M1: regresión logística. | Es la biblioteca de referencia para modelos supervisados clásicos. Se eligió un modelo lineal porque es interpretable (el modelo entero son 31 números: un peso por rasgo más el término independiente) y adecuado para 30 unidades. Un bosque aleatorio o una red neuronal tienden a memorizar con tan pocos casos y son más difíciles de explicar. |
| **matplotlib** | Gráficos de métricas, matriz de errores y probabilidades. | Genera SVG con leyendas de posición fija, sin fecha ni identificadores aleatorios. Las pruebas comparan los gráficos versionados con una regeneración en el entorno de dependencias fijadas. |
| **uv** | Entorno de Python reproducible (`pyproject.toml` y `uv.lock`). | Fija las versiones exactas de las dependencias en un archivo de bloqueo; `pip` solo no lo hace. |
| **NVD** (API 2.0) | Obtener el CVSS de los CVE asociados a los hallazgos, para revisar si aplican (Anexo D). | La consigna lo propone como información complementaria. Es la fuente oficial de las puntuaciones CVSS y tiene una API pública, así que la consulta se puede guardar y repetir. |
| **Git** y **GitHub** | Versionar el código, la configuración del laboratorio, los datos derivados y la evidencia. | Además de permitir reproducir el trabajo, el orden de los commits prueba que M1 se congeló antes de adquirir la corrida reservada. |

Greenbone/OpenVAS no se usó: la consigna lo plantea como una tercera fuente opcional. Tampoco se asignaron CVE automáticamente a las versiones detectadas por Nmap, como pide la consigna: una versión anunciada no prueba que la vulnerabilidad sea aplicable, y justamente eso es lo que muestran los escenarios de banner falso. Lo que sí se hizo es vincular cada hallazgo con los CVE que cita la herramienta y revisar si aplican (Anexo D).
