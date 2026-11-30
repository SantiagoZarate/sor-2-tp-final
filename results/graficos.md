# Gráficos de la comparación experimental

Generado con `uv run --locked python -B -m ml.graficos`. Los datos son los mismos de [`comparacion-m1.md`](comparacion-m1.md), [`comparacion-familias.md`](comparacion-familias.md) y [`omisiones.md`](omisiones.md); aquí solo se dibujan. Con tan pocas unidades, cada barra es un conteo chico: una unidad de diferencia mueve la precisión varios puntos.

## 1. Métricas sobre el mismo conjunto de prueba

![Métricas de B0, B1, M1 y M1-sin-B1](graficos/metricas-m1.svg)

B1 tiene la mejor precisión (0.84) sin perder recall de verificación; se abstiene en 2 unidades. M1 nunca se abstiene: gana VN donde B1 dudaba, pero pierde recall (0.81). Sin B1 como rasgo, la precisión de M1 cae a 0.68.

## 2. Matriz de errores

![Matriz de errores por método](graficos/matriz-errores.svg)

Las 2 abstenciones de B1 caen sobre avisos DESCARTADO: no le cuestan ningún aviso real. Los 3 FN de M1 son avisos reales que B1 confirmaba.

## 3. Confianza de M1 por unidad

![P(SUSTENTADO) por unidad](graficos/probabilidades-m1.svg)

Cada punto es una unidad de prueba, con la probabilidad que le dio M1 sin haberla visto al entrenar; los rombos son las unidades reservadas de r03 con el modelo congelado. M1 se equivoca en 6 unidades (puntos del lado incorrecto del umbral): S38·archivo-real (0.47), S39·archivo-real (0.47), S41·banner (0.91), S42·banner (0.44), S45·etag-3-campos (0.79), S46·banner (0.91). 5 unidades quedan a menos de 0,1 del umbral, donde una zona de abstención las mandaría a revisión. La unidad INDETERMINADO S47·anuncio-allow recibe P = 0.19, una decisión aparentemente segura sobre un caso cuya verdad no se conoce. **La probabilidad es una estimación, no una confirmación.**

## 4. B0 y B1 por familia

![Precisión y abstención por familia](graficos/familias-b0-b1.svg)

B1 mejora la precisión de B0 en todas las familias. Su precisión más baja es en ETag con inodo (0.50 → 0.67): un ETag coherente con el tamaño y la fecha no prueba que el primer campo sea un inodo. Donde más se abstiene es en Recursos reportados (soft-404 dinámico) (0.50).

## 5. Detección del escáner

![Detección frente a condiciones sembradas](graficos/deteccion.svg)

En el inventario evaluable hay 0 omisiones y 6 condiciones ausentes que se reportaron. Los falsos negativos de verificación de la sección 2 se miden sobre unidades de hallazgos ya reportados. Ver [`omisiones.md`](omisiones.md#lectura).

