# Actividad 8: escenarios reservados y reportes técnicos

Qué se hizo para cumplir la Actividad 8 de la [consigna](consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf) (página 5), por qué se hizo así y qué mostró. Sirve como base para el informe y la oral.

## Qué pide la consigna

- Un generador de reportes con hallazgo, servicio, procedencia, comprobaciones, decisión, explicación técnica y acciones recomendadas.
- Distinguir la **confianza estimada** del modelo de una **confirmación empírica**.
- Al menos un reporte reproducible sobre un **escenario reservado**.

## Por qué hizo falta adquirir escenarios nuevos

Un escenario reservado tiene que ser uno que el modelo no vio. Ninguno de S28–S46 cumplía eso: todos se usaron para diseñar los rasgos de M1 y para entrenarlo o probarlo. Por eso se siguió este orden:

1. **Congelar M1** antes de crear nada nuevo.
2. **Diseñar y adquirir** S47 y S48 (corrida r03).
3. **Aplicar el modelo congelado** sin reentrenar.

El orden queda probado en el historial de git:

| Commit | Paso |
| --- | --- |
| `5b940fa` | M1 congelado en [`ml/modelo-m1.json`](../ml/modelo-m1.json) |
| `295fc96` | Laboratorio S47 y S48 |
| `ab00957` | Script de adquisición parametrizado |
| `7aef52a` | Evidencia de r03 |
| `260fc92` | Referencias, B1 y evaluación de M1 sobre r03 |
| `cb27c39` | Generador de reportes y reportes de S47 y S48 |

## Paso 1: M1 congelado

[`ml/congelado.py`](../ml/congelado.py) entrena la variante M1 con las 30 unidades de desarrollo y guarda en JSON el intercepto, los 30 coeficientes (en el orden de `ml.rasgos.COLUMNAS`), el umbral, los hiperparámetros y la lista de unidades de entrenamiento.

- **Por qué JSON y no `pickle`:** una regresión logística son 31 números. En JSON se pueden leer y revisar en git. Además, cargarlos no ejecuta código y no dependen de la versión de scikit-learn. Ver [conceptos básicos de ML](conceptos-basicos-ml.md#1-por-qué-el-modelo-se-guarda-en-json).
- **Cómo se aplica:** `probabilidad()` calcula σ(intercepto + Σ coeficiente × rasgo) sin scikit-learn.
- **Tests** ([`ml/test_congelado.py`](../ml/test_congelado.py)):
  - el JSON da las mismas probabilidades que `predict_proba`, hasta 12 decimales, en las 30 unidades y en 32 vectores sintéticos;
  - el archivo coincide con reentrenar sobre el dataset actual. Si alguien agregara r03 al entrenamiento, este test fallaría.

## Paso 2: diseño de S47 y S48

Los dos escenarios son de la familia [métodos HTTP](escenarios-metodos-http.md#escenarios-reservados-r03-s47-y-s48). Cada uno **anuncia lo mismo que un escenario ya conocido**, y solo el control activo los distingue.

| ID | Grupo | Parecido a | Qué cambia | Control sin credenciales | Etiqueta |
| --- | --- | --- | --- | --- | --- |
| S47 | `apache-auth` | S30 (WebDAV que funciona) | Los métodos de escritura piden usuario y contraseña (`AuthType Basic`, `Require valid-user`) | `401` | `INDETERMINADO` |
| S48 | `nginx-limit` | S28 (PUT y DELETE que funcionan) | `limit_except GET OPTIONS { deny all; }` bloquea la escritura | `403` | `DESCARTADO` |

- **S47 da el primer `INDETERMINADO` de la comparación.** Un `401` no alcanza para descartar (regla R7): con credenciales, el método podría funcionar. No hay forma de saberlo sin autenticarse, y los controles nunca se autentican.
- **Credenciales:** el `htpasswd` se genera al arrancar el contenedor con una contraseña aleatoria que entra por stdin y no se guarda en ningún lado.
- **S48 no es un mecanismo inédito:** repite en Nginx el rechazo por regla de acceso de S31 (Apache). Sí es un grupo independiente.
- **Hallazgo durante la prueba:** OPTIONS tiene que estar en `limit_except`. Si no, Nginx aplica la configuración del bloque, que no ejecuta el `if` que arma el `Allow`, y el anuncio también da `403`.

## Paso 3: adquisición r03

- **Dónde:** corrida [`2026-11-27-metodos-http-r03`](../scans/evidencia/2026-11-27-metodos-http-r03/), en la VM Debian, con el [script](../scans/adquirir-metodos-http.sh) invocado con la lista `S47 S48`. Sin lista, el script sigue corriendo S28–S31 como en r01 y r02.
- **Ejecución completa:** quedó en `adquisicion.*`, en la raíz de la corrida. Terminó con código 0, al igual que todos los comandos internos.
- **Nikto:** S47 dio los mismos 5 avisos que S31, y S48 los mismos 3 que S29.
- **Controles:** dieron `401` en S47 y `403` en S48. El centinela no apareció en ningún servidor y el árbol del docroot quedó igual.
- **Manifiesto:** se agregaron los dos reportes de Nikto a [`parser/reportes.csv`](../parser/reportes.csv). Hay 3870 observaciones, 8 de ellas de r03.

## Paso 4: integración

- **Referencia** ([`metodos_http.py`](../verification/familias/metodos_http.py)):
  - reconoce `limit_except … deny all` como rechazo que no depende de credenciales (→ `DESCARTADO`);
  - reconoce `<LimitExcept>` con `AuthType` y `Require valid-user` como rechazo que depende de credenciales (→ `INDETERMINADO`, con el motivo R7 explícito);
  - los CSV de r01 y r02 no cambiaron.
- **Corrida reservada:** `RESERVADAS` la marca. B0, B1 y la referencia la tratan igual que a las demás, pero:
  - [`comparar_familias`](../verification/comparar_familias.py) deja las métricas de desarrollo intactas (30 unidades) y muestra r03 en las secciones «Escenarios reservados» y «Afirmaciones INDETERMINADO»;
  - [`ml/dataset.py`](../ml/dataset.py) nunca la usa para entrenar ni validar (hay un test), y `construir(reservadas=True)` la devuelve solo para evaluar.

## Resultado

| Unidad | Referencia | B0 | B1 | M1 congelado |
| --- | --- | --- | --- | --- |
| S47·anuncio-allow | INDETERMINADO | CONFIRMAR | REVISAR | REFUTAR (P=0,19) |
| S48·anuncio-allow | DESCARTADO | CONFIRMAR ✗ | REFUTAR ✓ | REFUTAR ✓ (P=0,12) |

- **S48:** B0 se equivoca y B1 y M1 aciertan. M1 acierta con los mismos datos que B1 (`b1_refutar`, `metodos_control_rechaza`), así que no aporta nada que B1 no tenga. Coincide con la ablación `M1-sin-B1` de desarrollo: M1 aprende sobre todo a copiar la regla.
- **S47 muestra el límite de M1:**
  - el `401` no es ni aceptación ni rechazo, así que enciende `metodos_control_falta`;
  - ese rasgo nunca estuvo encendido en el entrenamiento, así que su coeficiente es 0 y no aporta nada;
  - M1 decide REFUTAR por el intercepto y por `b1_revisar`;
  - sale P=0,19, que parece seguro, sobre un caso cuya verdad no se conoce. Lo correcto era abstenerse, como hace B1, pero M1 no tiene esa opción.
- **Conclusión para la oral:** una probabilidad no es una confirmación. El modelo da confianza incluso en lo que no puede saber.

Detalle en [`comparacion-familias.md`](../results/comparacion-familias.md#escenarios-reservados) y [`comparacion-m1.md`](../results/comparacion-m1.md#escenarios-reservados-m1-congelado).

## Paso 5: generador de reportes

`uv run python -B -m reports.generar <corrida> <escenario>` escribe `reports/<corrida>-<escenario>.md`. También funciona con `python3`, porque M1 se aplica desde el JSON.

- **Ejemplos:** [S47](../reports/2026-11-27-metodos-http-r03-S47.md) y [S48](../reports/2026-11-27-metodos-http-r03-S48.md).
- **Resumen inicial:** una tabla con todas las observaciones y la decisión de cada método.
- **Por cada observación**, incluidas las no adjudicadas (el TRACE de S47 aparece con su motivo):
  - **Hallazgo:** texto literal, afirmación adjudicable, tipo, unidad y ligadura.
  - **Procedencia:** reporte nativo, ubicación, fecha y comando exacto.
  - **Comprobaciones:** los controles externos que usa B1 y la evidencia de la referencia, con enlaces.
  - **Confirmación empírica:** cada control y su resultado (p. ej. «`DELETE` → 401») y la etiqueta.
  - **Confianza estimada de M1:** «P(SUSTENTADO) = 0,19 → REFUTAR. Estimación estadística, no prueba».
  - **Decisión:** B0, B1, M1 congelado y la referencia, con su lectura.
  - **Explicación técnica** y **acciones recomendadas**, según familia × etiqueta. Los T1 tienen su propia regla, porque afirman el anuncio y no la operación.
- **Servicio:** el reporte también muestra el producto según Nmap `-sV`, marcado como dato del escáner, no verificado.
- **Escenario de desarrollo o reservado:** el reporte lo indica. En un escenario de desarrollo, M1 ya vio esas unidades al entrenar y su confianza no es una estimación fuera de muestra.
- **Determinista:** no escribe la hora de generación.
- **Tests** ([`reports/test_generar.py`](../reports/test_generar.py)): comprueban que el reporte cubre cada observación, que es determinista, que la confianza y la confirmación están separadas, que los enlaces apuntan a archivos existentes y que no hay credenciales.

## Limitaciones

- **Muy pocos casos:** dos unidades T2 reservadas (una adjudicada y una indeterminada). Ilustran el comportamiento de cada método, pero no alcanzan para estimar el rendimiento.
- **Una sola familia:** las dos son de métodos HTTP. Las otras familias no tienen escenarios reservados.
- **Confirmación empírica en otras familias:** la lista «control → resultado» se arma con un patrón de métodos HTTP. En las otras familias, el reporte remite a la explicación técnica.
- **Acciones recomendadas:** son genéricas por familia × etiqueta y no consideran el contexto de cada instancia.
