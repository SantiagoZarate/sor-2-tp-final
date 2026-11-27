# Conceptos básicos de machine learning (referencia para la oral)

Preguntas y respuestas sobre M1, la regresión logística del TP. Los números salen de [`ml/modelo-m1.json`](../ml/modelo-m1.json), el modelo congelado en el commit `5b940fa` (2026-11-27) con las 30 unidades de S28–S46.

## 1. ¿Por qué el modelo se guarda en `.json`?

Una regresión logística entrenada son **31 números**: un intercepto y un coeficiente por cada uno de los 30 rasgos. Para usarla no hace falta nada más, así que se puede guardar en cualquier formato de texto. Elegimos JSON por cuatro razones:

- **Se puede leer:** cualquiera abre el archivo y ve qué peso tiene cada rasgo.
- **Git muestra los cambios línea por línea.** Además, la fecha del commit prueba que el modelo existía antes de adquirir r03, el escenario reservado que pide la Actividad 8.
- **Es seguro:** cargarlo no ejecuta código.
- **No depende de la versión:** [`ml/congelado.py`](../ml/congelado.py) calcula la probabilidad a mano, sin scikit-learn.

**Formatos habituales:**

| Formato | Uso | Ventaja / problema |
| --- | --- | --- |
| `pickle` / `joblib` | Lo que recomienda scikit-learn por defecto | Cómodo, pero **cargar un pickle ejecuta código** (riesgo si viene de otro) y suele romperse al cambiar de versión |
| `skops` | Alternativa segura a pickle para scikit-learn | Revisa qué tipos carga |
| ONNX | Modelos portables entre lenguajes y entornos | Estándar de la industria para producción |
| PMML | Estándar XML más antiguo | Se usa en entornos corporativos |
| JSON / texto propio | XGBoost (`save_model("x.json")`), LightGBM (texto) | Legible; viene incluido en esas librerías |
| `.pt`, `.safetensors`, `.h5` | Redes neuronales (deep learning) | Millones de parámetros: necesitan formato binario |

JSON es práctico para nosotros porque el modelo es lineal. Un random forest tiene miles de nodos: se podría pasar a JSON, pero sería incómodo de leer.

## 2. ¿Qué es la sigmoide?

Es la función que convierte cualquier número real en un valor entre 0 y 1:

```
σ(z) = 1 / (1 + e^(−z))
```

- z muy negativo → cerca de 0
- z = 0 → exactamente 0,5
- z muy positivo → cerca de 1

El modelo primero hace una cuenta lineal, z = intercepto + Σ coeficiente × rasgo, que puede dar cualquier número. Después la sigmoide lo convierte en algo que se lee como probabilidad: **P(SUSTENTADO)**. Esa es toda la "regresión logística".

## 3. ¿Qué son los hiperparámetros?

Hay que separar dos cosas:

- **Parámetros:** el modelo los **aprende de los datos** al entrenar. En M1 son el intercepto y los coeficientes.
- **Hiperparámetros:** los **elige uno antes** de entrenar y fijan cómo aprende.

Los de M1:

| Hiperparámetro | Valor | Qué hace |
| --- | --- | --- |
| `C` | 1,0 | Inversa de la fuerza de la regularización (ver punto 7) |
| `l1_ratio` | 0,0 | Tipo de regularización: L2 pura |
| `class_weight` | `balanced` | Compensa el desbalance. Hay 20 S y 10 D, así que cada D pesa 1,5 y cada S 0,75. Sin eso, el modelo tendería a decir siempre SUSTENTADO |
| `solver` | `lbfgs` | Algoritmo de optimización que busca los coeficientes |
| `max_iter`, `tol` | 1000, 0,0001 | Cuándo deja de iterar el optimizador |
| `random_state` | 0 | Semilla, para que el resultado sea reproducible |

**Por qué no se ajustaron:** ajustar hiperparámetros requiere un conjunto de validación aparte. Con 30 unidades no lo hay, y ajustarlos mirando la prueba sería hacer trampa. Por eso se fijaron de antemano con valores estándar.

## 4. ¿Para qué sirve el umbral?

Convierte la probabilidad en una **decisión**: si P(SUSTENTADO) ≥ 0,5, M1 dice `CONFIRMAR`; si no, `REFUTAR`.

- **Si se baja el umbral**, el modelo confirma más avisos: sube el recall, pero entran más falsos positivos.
- **Si se sube**, confirma menos: mejora la precisión, pero se pierden avisos reales.
- **Se puede agregar abstención:** con una zona intermedia (por ejemplo, entre 0,4 y 0,6), M1 respondería `REVISAR` como B1. Hoy no la tiene.

**Clave para la oral:** un 0,62 **no es una prueba**, es una estimación estadística aprendida de otros casos. La Actividad 8 pide separar la "confianza del modelo" de la "confirmación empírica" (un control que se ejecutó y dio un resultado).

## 5. ¿Qué son el intercepto y los coeficientes?

El modelo calcula z = intercepto + Σ (coeficiente × rasgo), y z se interpreta como **log-odds**, ln(p / (1 − p)):

- **Intercepto (−1,05):** es z cuando todos los rasgos valen 0. Da σ(−1,05) ≈ **0,26**, el punto de partida.
- **Coeficiente:** cuánto mueve z ese rasgo cuando se enciende. Si es positivo, empuja hacia SUSTENTADO; si es negativo, hacia DESCARTADO.

**Ejemplo:** si solo está encendido `b1_confirmar` (+1,53), z = −1,05 + 1,53 = 0,48 y σ(0,48) ≈ **0,62**. Que el coeficiente más grande sea el de B1 confirma lo que vio la ablación `M1-sin-B1`: M1 aprende sobre todo a copiar la regla.

**Dos detalles que conviene saber explicar:**

- **Coeficientes repetidos:** `familia_etag` y `etag_tamano_coherente` tienen exactamente el mismo coeficiente (−0,2103). Lo mismo pasa con `ident_campo_producto` e `ident_banner_coincide`. Es porque en los datos siempre aparecen juntos, y la regularización L2 reparte el peso en partes iguales entre rasgos idénticos. Por eso un coeficiente no se puede leer como "la importancia causal" del rasgo.
- **Coeficientes en 0:** `metodos_control_falta` y otros nunca se encienden en el entrenamiento, así que el modelo no tiene nada que aprender de ellos.

## 6. ¿Los vectores representan a los escenarios?

**No exactamente: cada vector representa una unidad**, es decir, una afirmación adjudicable de un escenario (mecanismo × escenario).

- **Un escenario puede tener varias unidades.** S40 tiene `S40·banner`, `S40·nombre-por-tabla` y `S40·sondeo`. Cada una es una fila de [`data/m1-dataset.csv`](../data/m1-dataset.csv) con su vector de 30 rasgos.
- **El vector es lo que un revisor ve desde afuera:** qué dijo B1, qué respondió el control activo, si el ETag es coherente con el tamaño, etc. No contiene el ID del escenario, el puerto ni la etiqueta. Eso lo exige la regla R8, y lo audita [`ml/test_m1.py`](../ml/test_m1.py).
- **Dos unidades distintas pueden tener el mismo vector.** S41·banner (banner falso) se ve igual que S40·banner (banner real). Por eso ningún modelo con estos rasgos puede separarlas: la información no está en el vector.
- **Los vectores sintéticos de [`ml/test_congelado.py`](../ml/test_congelado.py) no son escenarios.** Son vectores inventados (todo en 0, todo en 1, un rasgo por vez) que solo comprueban que la cuenta del JSON da lo mismo que scikit-learn.

## 7. ¿Qué son la regularización, `penalty` y `l1_ratio`?

**Regularización:** al entrenar, el modelo busca los coeficientes que minimizan el error. La regularización le suma un **castigo por tener coeficientes grandes**, y sirve para tres cosas:

- **Evita el sobreajuste:** que el modelo memorice los 30 casos en vez de aprender algo general.
- **Evita que los coeficientes se vayan al infinito.** Si los datos se pueden separar perfectamente (fácil con 30 unidades y 30 rasgos), sin regularización el optimizador agrandaría los coeficientes para siempre.
- **Reparte el peso entre rasgos correlacionados**, como se vio en el punto 5.

**Los dos tipos clásicos:**

- **L2 (ridge):** castiga la suma de los coeficientes al cuadrado. Achica todos, pero casi nunca los deja en 0 exacto. Es la que usa M1.
- **L1 (lasso):** castiga la suma de los valores absolutos. Lleva varios coeficientes a **0 exacto**, así que funciona como selección automática de rasgos.

**Elastic net** mezcla las dos, y **`l1_ratio`** dice en qué proporción: 0 es L2 pura, 1 es L1 pura y 0,5 es mitad y mitad.

- **`C`** controla la **fuerza** del castigo y funciona al revés de lo que parece: un C chico regulariza mucho, un C grande poco.
- **`penalty`** es el parámetro viejo, donde se elegía `"l1"`, `"l2"` o `"elasticnet"` por nombre. scikit-learn 1.9 lo marca como obsoleto (`get_params()` devuelve `"deprecated"`) y expresa lo mismo con `l1_ratio`. Por eso el JSON guarda `l1_ratio: 0.0` y no `penalty`.
