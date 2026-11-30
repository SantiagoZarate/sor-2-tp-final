## 6.4 Pruebas y verificación

Se probaron cuatro cosas:

1. que los escenarios tienen el estado que dicen tener;
2. que los resultados se repiten en otro entorno;
3. que el código hace lo que dice y no hace trampa;
4. que el clasificador funciona sobre casos que no vio.

Al final se presentan las métricas obtenidas. Su interpretación está en la sección 7.

### 6.4.1 Estado real de los escenarios

Cada escenario se comprobó con controles internos durante su adquisición. La Figura 2 muestra el caso del par S28/S29, repetido en vivo con el script `scans/capturar-par-metodos.sh`, que también guarda la evidencia de cada comando. La secuencia tiene cuatro pasos:

1. **Lo que reporta el escáner:** Nikto emite los mismos tres avisos en S28 y en S29, incluido «'PUT' method could allow clients to save files on the web server».
2. **Lo que se anuncia:** `OPTIONS /` devuelve la misma cabecera `Allow: GET, HEAD, OPTIONS, PUT, DELETE` en los dos.
3. **Lo que realmente pasa:** el `PUT` devuelve `201 Created` en S28 y `405 Not Allowed` en S29.
4. **Lo que queda en el disco:** dentro del contenedor, el archivo subido existe en S28 y no existe en S29.

**[Figura 2]** *Par S28/S29: mismo reporte de Nikto y mismo anuncio `Allow`, pero el `PUT` solo funciona en S28. Fuente: elaboración propia.*

El mismo esquema, con otros controles, se aplicó a cada familia:

| Familia | Control interno que fija la verdad | Ejemplo de resultado |
| --- | --- | --- |
| Métodos HTTP | Configuración efectiva, archivo centinela en el docroot, registro de acceso | S29: `PUT` → 405, archivo ausente, `dav_methods` no configurado. |
| ETag con inodo | `stat` del archivo servido dentro del contenedor | S34: Nikto lee el inodo 9745; `stat` da 1576996. |
| Soft-404 dinámico | Árbol de archivos con SHA-256, registro de acceso | S36: 919 rutas informadas como encontradas; ninguna existe. |
| Identificación | Procesos en `/proc` y binarios instalados | S41: el banner dice Apache 2.4.49; el proceso es `python3`. |

### 6.4.2 Réplica en otro entorno

Las cuatro familias refutables se adquirieron primero en macOS (`r01`, 26/11) y se repitieron en la VM Debian (`r02`, 27/11). Cambiaron el sistema operativo, la versión de Nmap (7.98 y 7.95) y la de curl, y se mantuvieron las imágenes de los contenedores y Nikto 2.6.1.

| Familia | Qué se comparó | Resultado |
| --- | --- | --- |
| Métodos HTTP | Avisos de Nikto, códigos de los controles y etiquetas | Los mismos 20 avisos (salvo el nombre aleatorio de un archivo de prueba de Nikto) y las mismas 18 etiquetas: 13 `SUSTENTADO` y 5 `DESCARTADO`. |
| ETag con inodo | Avisos, etiquetas y decisiones de B1 | Iguales en S32–S35. Solo cambia el número de inodo, que depende del sistema de archivos del host. |
| Soft-404 dinámico | Conjuntos de avisos `(id, url, msg)` | Idénticos: las mismas 919 rutas en S36 y S38. |
| Identificación | Etiquetas y decisiones de B1 | Iguales en S40–S44. |

`r02` agregó además dos escenarios nuevos, S45 y S46, que no estaban en `r01`. Una réplica **no suma casos**: en las métricas, S28 en `r01` y S28 en `r02` cuentan como una sola unidad.

### 6.4.3 Pruebas automatizadas

El repositorio tiene **101 pruebas** con `unittest`, distribuidas en cuatro suites. Todas pasan; la Figura 3 muestra la ejecución.

| Suite | Pruebas | Qué verifican |
| --- | ---: | --- |
| `parser` | 10 | Trazabilidad de cada observación a su reporte; que el parser no invente campos y que un reporte mal formado no se lea como «sin avisos». |
| `verification` | 70 | La etiqueta esperada en los escenarios clave (por ejemplo, S29 `DESCARTADO` y refutado por B1; S45 `DESCARTADO`, pero confirmado por B1); que B1 no lea controles internos; que las réplicas den las mismas etiquetas; que las afirmaciones ligadas no sumen unidades; que la matriz de errores coincida con las métricas; que las omisiones se cuenten. |
| `ml` | 14 | Que el dataset tenga 30 unidades sin repetir y 6 pliegues con las dos clases; que los rasgos no lean evidencia interna; que la corrida reservada no entre al entrenamiento; que el modelo congelado reproduzca las probabilidades de scikit-learn; que los gráficos versionados coincidan con una regeneración. |
| `reports` | 7 | Que el reporte cubra cada observación, que separe la confianza de M1 de la confirmación empírica, que todos los enlaces a la evidencia existan y que no incluya credenciales. |

**[Figura 3]** *Ejecución de las cuatro suites de pruebas: 101 pruebas, todas correctas. Fuente: elaboración propia.*

La prueba más importante para la validez del trabajo es la que audita la **fuga de datos**. Reemplaza temporalmente las funciones de apertura de archivos de Python por una versión «espía», que registra cada archivo que se abre. Después calcula los rasgos de M1 para todas las unidades y falla si alguno de los archivos leídos es evidencia interna.

*Fragmento 13. Prueba de fuga de los rasgos de M1 (`ml/test_m1.py`, extracto).*

```python
INTERNOS = re.compile(r"(^|/)data/|stat|inventario|binarios|version\.|escenario\.txt|puerto\.|proc|"
                      r"config|registro|arbol|docroot|/lab/")

def test_rasgos_no_leen_controles_internos(self):
    leidos = []
    …  # se reemplazan open(), Path.read_text() y Path.read_bytes() por espías que anotan la ruta
    with mock.patch.multiple(pathlib.Path, **{n: espia(n) for n in originales}), \
            mock.patch("builtins.open", abrir_espia):
        for f in self.filas:
            rasgos(f["familia"], f["evaluada"], f["evaluada"]["b1"])
    relativas = {p.resolve().relative_to(RAIZ).as_posix() for p in leidos}
    self.assertTrue(all(r.startswith("scans/evidencia/") for r in relativas))
    self.assertFalse([r for r in relativas if INTERNOS.search(r)])
```

Cada familia tiene una prueba equivalente para B1.

### 6.4.4 Evaluación sobre escenarios reservados

Para probar M1 sobre casos realmente nuevos, se siguió este orden, que queda registrado en el historial de Git:

1. **Congelamiento:** M1 se guardó en `ml/modelo-m1.json` (commit `5b940fa`, 27/11, 18:45). El archivo no se modificó después.
2. **Creación de los escenarios:** S47 y S48 se agregaron al laboratorio en un commit posterior (`295fc96`, 27/11, 20:04). Los dos anuncian lo mismo que escenarios ya vistos:
   - S47 es un Apache con autenticación Basic, que pide credenciales para el `PUT`;
   - S48 es un Nginx con `limit_except … deny all`, que lo prohíbe.
3. **Adquisición:** la corrida `r03` se hizo en la VM con el mismo script que las demás.
4. **Evaluación:** se aplicó el modelo congelado sin reentrenar.

| Unidad | Referencia | B0 | B1 | M1 congelado |
| --- | --- | --- | --- | --- |
| S47 · anuncio en `Allow` | `INDETERMINADO` (el `PUT` devuelve 401) | CONFIRMAR | REVISAR | REFUTAR (P = 0,19) |
| S48 · anuncio en `Allow` | `DESCARTADO` (el `PUT` devuelve 403) | CONFIRMAR ✗ | REFUTAR ✓ | REFUTAR ✓ (P = 0,12) |

Las métricas de desarrollo no cambiaron al integrar `r03`: una prueba verifica que la corrida reservada queda fuera del entrenamiento y de las métricas de desarrollo.

### 6.4.5 Métricas obtenidas

Las métricas se calculan **por unidad** (mecanismo × escenario) y solo sobre afirmaciones T2, que son las que el escáner infiere. Se considera positiva la clase `SUSTENTADO`:

- un **falso positivo (FP)** es confirmar un hallazgo que la referencia descarta;
- un **falso negativo (FN)** es refutar, o dejar sin confirmar, un hallazgo sustentado.

La abstención de B1 (`REVISAR`) se cuenta como no confirmada.

**Desarrollo: B0 y B1 sobre las 30 unidades (20 `SUSTENTADO`, 10 `DESCARTADO`).**

| Método | Precisión | Recall | F1 | FP | FN | Abstención |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | 0,67 | 1,00 | 0,80 | 10 | 0 | 0 % |
| B1 | 0,87 | 1,00 | 0,93 | 3 | 0 | 10 % |

**Validación de M1: las 25 unidades de los 6 grupos que tienen las dos clases, dejando cada grupo afuera por vez.** B0 y B1 se calculan sobre las mismas 25 unidades para poder compararlos.

| Método | Precisión | Recall | F1 | FP | FN | Abstención |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | 0,64 | 1,00 | 0,78 | 9 | 0 | 0 % |
| B1 | 0,84 | 1,00 | 0,91 | 3 | 0 | 8 % |
| M1 | 0,81 | 0,81 | 0,81 | 3 | 3 | 0 % |
| M1 sin B1 | 0,68 | 0,81 | 0,74 | 6 | 3 | 0 % |

**Detección del escáner frente a las condiciones sembradas (32 escenarios × condición, seis tandas).**

| Presente y reportado | Presente sin aviso (omisión) | Ausente y reportado | Ausente sin aviso | Recall de detección | Precisión de detección |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 14 | 0 | 6 | 12 | 1,00 | 0,70 |

**Tiempos.** Todo el procesamiento es del orden de los milisegundos. B1 tarda entre 6 y 224 ms por familia; el máximo corresponde a soft-404, que procesa los controles de las 919 rutas informadas. Calcular los rasgos de las 30 unidades lleva 3,7 ms, y entrenar M1 en cada pliegue, alrededor de 1 ms. El tiempo dominante del proceso es la adquisición: cada escaneo de Nikto o de Nmap con `-sV` tarda entre unos segundos y algunas decenas de segundos.
