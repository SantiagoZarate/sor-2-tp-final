# M1: evaluación preliminar frente a B0 y B1 (S28–S46)

Generado con `uv run python -B -m ml.m1`. Dataset: [m1-dataset.csv](../data/m1-dataset.csv) (30 unidades T2, 20 SUSTENTADO y 10 DESCARTADO; una fila representativa por unidad, R4/R5). Comparación B0/B1 completa: [`comparacion-familias.md`](comparacion-familias.md).

## Diseño

- **Modelo:** `LogisticRegression(class_weight="balanced", C=1.0)` de scikit-learn. Decide `CONFIRMAR` si P(SUSTENTADO) ≥ 0.5 y `REFUTAR` en otro caso: nunca se abstiene. Los hiperparámetros se fijaron antes de ver resultados.
- **Rasgos:** 30 rasgos externos de [`ml/rasgos.py`](../ml/rasgos.py), los mismos controles archivados que lee B1. Ninguno identifica el escenario, el puerto, el grupo, la corrida ni usa la referencia (R8); `ml/test_m1.py` audita qué archivos se abren.
- **Ablación `M1-sin-B1`:** el mismo modelo sin la decisión de B1 como rasgo, para ver si aprende algo además de copiar la regla.
- **Validación:** se deja afuera un grupo (familia × grupo) por vez. Solo se prueban los 6 grupos con ambas clases (25 unidades). Los grupos de una sola clase (`etag·apache`, `ident·control-mariadb`, `soft404·nginx`) se usan siempre para entrenar y no tienen métrica de prueba.
- **Lectura:** B0 y B1 se calculan sobre las mismas unidades de prueba. `REVISAR` de B1 es abstención y suma a FN si el aviso era sustentado, como en `comparacion-familias.md`.

## Métricas

### Agregado sobre las 25 unidades de prueba

| Conjunto | Baseline | n | VP | FP | FN | VN | Abst. | Precisión | Recall | F1 | Fracción abst. |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Todos los pliegues | B0 | 25 | 16 | 9 | 0 | 0 | 0 | 0.64 | 1.00 | 0.78 | 0.00 |
| Todos los pliegues | B1 | 25 | 16 | 3 | 0 | 4 | 2 | 0.84 | 1.00 | 0.91 | 0.08 |
| Todos los pliegues | M1 | 25 | 13 | 3 | 3 | 6 | 0 | 0.81 | 0.81 | 0.81 | 0.00 |
| Todos los pliegues | M1-sin-B1 | 25 | 13 | 6 | 3 | 3 | 0 | 0.68 | 0.81 | 0.74 | 0.00 |

### Matriz de errores sobre las 25 unidades de prueba

Filas: etiqueta de referencia. Columnas: decisión del método. SUSTENTADO × CONFIRMAR = VP; SUSTENTADO × REFUTAR = FN; SUSTENTADO × REVISAR = FN por abstención (el aviso real queda sin confirmar); DESCARTADO × CONFIRMAR = FP; DESCARTADO × REFUTAR = VN; DESCARTADO × REVISAR = abstención sin error, que solo cuesta una revisión manual.

| Método | Referencia | CONFIRMAR | REFUTAR | REVISAR | Total |
| --- | --- | ---: | ---: | ---: | ---: |
| B0 | SUSTENTADO | 16 | 0 | 0 | 16 |
| B0 | DESCARTADO | 9 | 0 | 0 | 9 |
| B1 | SUSTENTADO | 16 | 0 | 0 | 16 |
| B1 | DESCARTADO | 3 | 4 | 2 | 9 |
| M1 | SUSTENTADO | 13 | 3 | 0 | 16 |
| M1 | DESCARTADO | 3 | 6 | 0 | 9 |
| M1-sin-B1 | SUSTENTADO | 13 | 3 | 0 | 16 |
| M1-sin-B1 | DESCARTADO | 6 | 3 | 0 | 9 |

### Por pliegue

| Conjunto | Baseline | n | VP | FP | FN | VN | Abst. | Precisión | Recall | F1 | Fracción abst. |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| etag·app-python | B0 | 3 | 1 | 2 | 0 | 0 | 0 | 0.33 | 1.00 | 0.50 | 0.00 |
| etag·app-python | B1 | 3 | 1 | 1 | 0 | 1 | 0 | 0.50 | 1.00 | 0.67 | 0.00 |
| etag·app-python | M1 | 3 | 1 | 1 | 0 | 1 | 0 | 0.50 | 1.00 | 0.67 | 0.00 |
| etag·app-python | M1-sin-B1 | 3 | 1 | 2 | 0 | 0 | 0 | 0.33 | 1.00 | 0.50 | 0.00 |
| ident·banner-apache | B0 | 9 | 7 | 2 | 0 | 0 | 0 | 0.78 | 1.00 | 0.88 | 0.00 |
| ident·banner-apache | B1 | 9 | 7 | 2 | 0 | 0 | 0 | 0.78 | 1.00 | 0.88 | 0.00 |
| ident·banner-apache | M1 | 9 | 7 | 2 | 0 | 0 | 0 | 0.78 | 1.00 | 0.88 | 0.00 |
| ident·banner-apache | M1-sin-B1 | 9 | 7 | 2 | 0 | 0 | 0 | 0.78 | 1.00 | 0.88 | 0.00 |
| ident·puerto-3306-python | B0 | 4 | 2 | 2 | 0 | 0 | 0 | 0.50 | 1.00 | 0.67 | 0.00 |
| ident·puerto-3306-python | B1 | 4 | 2 | 0 | 0 | 1 | 1 | 1.00 | 1.00 | 1.00 | 0.25 |
| ident·puerto-3306-python | M1 | 4 | 1 | 0 | 1 | 2 | 0 | 1.00 | 0.50 | 0.67 | 0.00 |
| ident·puerto-3306-python | M1-sin-B1 | 4 | 1 | 2 | 1 | 0 | 0 | 0.33 | 0.50 | 0.40 | 0.00 |
| metodos·apache | B0 | 3 | 2 | 1 | 0 | 0 | 0 | 0.67 | 1.00 | 0.80 | 0.00 |
| metodos·apache | B1 | 3 | 2 | 0 | 0 | 1 | 0 | 1.00 | 1.00 | 1.00 | 0.00 |
| metodos·apache | M1 | 3 | 2 | 0 | 0 | 1 | 0 | 1.00 | 1.00 | 1.00 | 0.00 |
| metodos·apache | M1-sin-B1 | 3 | 2 | 0 | 0 | 1 | 0 | 1.00 | 1.00 | 1.00 | 0.00 |
| metodos·nginx | B0 | 3 | 2 | 1 | 0 | 0 | 0 | 0.67 | 1.00 | 0.80 | 0.00 |
| metodos·nginx | B1 | 3 | 2 | 0 | 0 | 1 | 0 | 1.00 | 1.00 | 1.00 | 0.00 |
| metodos·nginx | M1 | 3 | 2 | 0 | 0 | 1 | 0 | 1.00 | 1.00 | 1.00 | 0.00 |
| metodos·nginx | M1-sin-B1 | 3 | 2 | 0 | 0 | 1 | 0 | 1.00 | 1.00 | 1.00 | 0.00 |
| soft404·python | B0 | 3 | 2 | 1 | 0 | 0 | 0 | 0.67 | 1.00 | 0.80 | 0.00 |
| soft404·python | B1 | 3 | 2 | 0 | 0 | 0 | 1 | 1.00 | 1.00 | 1.00 | 0.33 |
| soft404·python | M1 | 3 | 0 | 0 | 2 | 1 | 0 | — | 0.00 | — | 0.00 |
| soft404·python | M1-sin-B1 | 3 | 0 | 0 | 2 | 1 | 0 | — | 0.00 | — | 0.00 |

### Tiempo

Calcular los rasgos de las 30 unidades lleva 3.7 ms, una sola vez. El tiempo de B1 por familia está en `comparacion-familias.md`. Los tiempos cambian entre ejecuciones; el resto del archivo no.

| Pliegue | Variante | Entrenamiento | Predicción |
| --- | --- | ---: | ---: |
| etag·app-python | M1 | 7.1 ms | 0.09 ms |
| etag·app-python | M1-sin-B1 | 1.0 ms | 0.06 ms |
| ident·banner-apache | M1 | 0.8 ms | 0.06 ms |
| ident·banner-apache | M1-sin-B1 | 0.8 ms | 0.05 ms |
| ident·puerto-3306-python | M1 | 0.8 ms | 0.05 ms |
| ident·puerto-3306-python | M1-sin-B1 | 0.8 ms | 0.05 ms |
| metodos·apache | M1 | 0.8 ms | 0.04 ms |
| metodos·apache | M1-sin-B1 | 0.8 ms | 0.05 ms |
| metodos·nginx | M1 | 0.8 ms | 0.05 ms |
| metodos·nginx | M1-sin-B1 | 0.8 ms | 0.05 ms |
| soft404·python | M1 | 0.8 ms | 0.04 ms |
| soft404·python | M1-sin-B1 | 0.8 ms | 0.05 ms |

## Decisiones por unidad

Los casos difíciles (errores y abstenciones de B1) se marcan con ⚑.

| Unidad | Pliegue | Etiqueta | B0 | B1 | M1 | P(S) M1 | M1-sin-B1 | P(S) sin B1 |
| --- | --- | --- | --- | --- | --- | ---: | --- | ---: |
| S32·etag-3-campos | etag·apache | SUSTENTADO | CONFIRMAR | CONFIRMAR | — | — | — | — |
| S34·etag-3-campos | etag·app-python | DESCARTADO | CONFIRMAR | REFUTAR | REFUTAR | 0.23 | CONFIRMAR | 0.57 |
| S35·etag-3-campos | etag·app-python | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.79 | CONFIRMAR | 0.63 |
| S45·etag-3-campos ⚑ | etag·app-python | DESCARTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.79 | CONFIRMAR | 0.63 |
| S40·banner | ident·banner-apache | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.91 | CONFIRMAR | 0.88 |
| S40·nombre-por-tabla | ident·banner-apache | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.80 | CONFIRMAR | 0.62 |
| S40·sondeo | ident·banner-apache | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.87 | CONFIRMAR | 0.78 |
| S41·banner ⚑ | ident·banner-apache | DESCARTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.91 | CONFIRMAR | 0.88 |
| S41·nombre-por-tabla | ident·banner-apache | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.80 | CONFIRMAR | 0.62 |
| S41·sondeo | ident·banner-apache | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.87 | CONFIRMAR | 0.78 |
| S46·banner ⚑ | ident·banner-apache | DESCARTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.91 | CONFIRMAR | 0.88 |
| S46·nombre-por-tabla | ident·banner-apache | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.80 | CONFIRMAR | 0.62 |
| S46·sondeo | ident·banner-apache | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.87 | CONFIRMAR | 0.78 |
| S44·banner | ident·control-mariadb | SUSTENTADO | CONFIRMAR | CONFIRMAR | — | — | — | — |
| S44·nombre-por-tabla | ident·control-mariadb | SUSTENTADO | CONFIRMAR | CONFIRMAR | — | — | — | — |
| S44·sondeo | ident·control-mariadb | SUSTENTADO | CONFIRMAR | CONFIRMAR | — | — | — | — |
| S42·banner | ident·puerto-3306-python | SUSTENTADO | CONFIRMAR | CONFIRMAR | REFUTAR | 0.44 | REFUTAR | 0.43 |
| S42·nombre-por-tabla | ident·puerto-3306-python | DESCARTADO | CONFIRMAR | REFUTAR | REFUTAR | 0.48 | CONFIRMAR | 0.82 |
| S42·sondeo | ident·puerto-3306-python | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.85 | CONFIRMAR | 0.85 |
| S43·nombre-por-tabla ⚑ | ident·puerto-3306-python | DESCARTADO | CONFIRMAR | REVISAR | REFUTAR | 0.48 | CONFIRMAR | 0.78 |
| S30·anuncio-allow | metodos·apache | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.74 | CONFIRMAR | 0.57 |
| S30·prueba-activa | metodos·apache | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.74 | CONFIRMAR | 0.57 |
| S31·anuncio-allow | metodos·apache | DESCARTADO | CONFIRMAR | REFUTAR | REFUTAR | 0.15 | REFUTAR | 0.30 |
| S28·anuncio-allow | metodos·nginx | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.74 | CONFIRMAR | 0.57 |
| S28·prueba-activa | metodos·nginx | SUSTENTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR | 0.74 | CONFIRMAR | 0.57 |
| S29·anuncio-allow | metodos·nginx | DESCARTADO | CONFIRMAR | REFUTAR | REFUTAR | 0.15 | REFUTAR | 0.30 |
| S36·reserva-con-token ⚑ | soft404·nginx | DESCARTADO | CONFIRMAR | REVISAR | — | — | — | — |
| S38·archivo-real | soft404·python | SUSTENTADO | CONFIRMAR | CONFIRMAR | REFUTAR | 0.47 | REFUTAR | 0.20 |
| S38·reserva-con-token ⚑ | soft404·python | DESCARTADO | CONFIRMAR | REVISAR | REFUTAR | 0.11 | REFUTAR | 0.17 |
| S39·archivo-real | soft404·python | SUSTENTADO | CONFIRMAR | CONFIRMAR | REFUTAR | 0.47 | REFUTAR | 0.20 |

### Casos difíciles

| Unidad | Qué es | Etiqueta | B1 | M1 | M1-sin-B1 |
| --- | --- | --- | --- | --- | --- |
| S41·banner | banner Apache falso; la sonda externa coincide con Nmap | DESCARTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR |
| S46·banner | banner Apache falso sobre OpenResty | DESCARTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR |
| S45·etag-3-campos | ETag con tamaño y mtime reales, sin inodo | DESCARTADO | CONFIRMAR | CONFIRMAR | CONFIRMAR |
| S36·reserva-con-token | reserva con token por solicitud (Nginx) | DESCARTADO | REVISAR | no se prueba (grupo de una clase) | no se prueba (grupo de una clase) |
| S38·reserva-con-token | reserva con token por solicitud (Python) | DESCARTADO | REVISAR | REFUTAR | REFUTAR |
| S43·nombre-por-tabla | servicio mudo en 3306 | DESCARTADO | REVISAR | REFUTAR | CONFIRMAR |

## Coeficientes (modelo entrenado con las 30 unidades)

Solo descriptivo: muestra qué rasgos usa el modelo, no una estimación fuera de muestra. Un coeficiente positivo empuja hacia SUSTENTADO. Se omiten los rasgos que valen 0 en todas las unidades.

| Rasgo | M1 | M1-sin-B1 |
| --- | ---: | ---: |
| `b1_confirmar` | 1.53 | — |
| `b1_refutar` | -0.84 | — |
| `b1_revisar` | -0.69 | — |
| `metodos_control_acepta` | 0.60 | 1.00 |
| `ident_campo_producto` | -0.54 | -0.48 |
| `ident_banner_coincide` | -0.54 | -0.48 |
| `ident_protocolo_coincide` | 0.54 | 1.10 |
| `ident_campo_nombre` | 0.46 | 0.31 |
| `soft404_cuerpo_cambia` | -0.39 | -0.74 |
| `metodos_control_rechaza` | -0.37 | -0.77 |
| `familia_metodos` | 0.22 | 0.23 |
| `ident_sonda_responde` | 0.22 | 0.39 |
| `soft404_aleatoria_otro_estado` | 0.21 | 0.37 |
| `familia_etag` | -0.21 | -0.13 |
| `etag_tamano_coherente` | -0.21 | -0.13 |
| `familia_ident` | -0.09 | -0.17 |
| `herramienta_nikto` | 0.09 | 0.17 |
| `familia_soft404` | 0.07 | 0.08 |
| `soft404_estado_200` | 0.07 | 0.08 |
| `etag_mtime_coherente` | -0.07 | 0.34 |
| `ident_nmap_sondeo` | 0.05 | 0.28 |
| `ident_nmap_conf` | 0.01 | 0.14 |

## Limitaciones (evaluación preliminar)

- **Pocos datos:** 30 unidades y 6 pliegues de prueba de 3 a 9 unidades. Un acierto o un error cambia mucho las métricas de un pliegue; no hay intervalo de confianza que tenga sentido.
- **Réplicas:** r02 repite r01 en Debian. Una réplica cae en la misma unidad y no agrega grupos independientes; S45 y S46 solo existen en r02.
- **Grupos sin prueba:** `etag·apache`, `ident·control-mariadb`, `soft404·nginx` tienen una sola clase; sus unidades solo entrenan.
- **Vectores idénticos con etiqueta distinta:** con los atributos medidos, estas unidades tienen la misma representación. M1 no puede distinguirlas a partir de esos vectores:
  - S32·etag-3-campos (SUSTENTADO); S35·etag-3-campos (SUSTENTADO); S45·etag-3-campos (DESCARTADO)
  - S40·banner (SUSTENTADO); S41·banner (DESCARTADO); S42·banner (SUSTENTADO); S44·banner (SUSTENTADO); S46·banner (DESCARTADO)
- **Abstenciones de B1 que M1 decide:** M1 nunca se abstiene, así que convierte `b1_revisar` en una decisión aprendida de otras unidades. Si esas unidades son de otra familia, la decisión se apoya en una correlación entre familias y no en el caso:
  - S43·nombre-por-tabla (DESCARTADO) → M1 REFUTAR. En entrenamiento, `b1_revisar` aparece en: S36·reserva-con-token (soft404·nginx, DESCARTADO), S38·reserva-con-token (soft404·python, DESCARTADO).
  - S38·reserva-con-token (DESCARTADO) → M1 REFUTAR. En entrenamiento, `b1_revisar` aparece en: S36·reserva-con-token (soft404·nginx, DESCARTADO), S43·nombre-por-tabla (ident·puerto-3306-python, DESCARTADO).

## Escenarios reservados: M1 congelado

M1 se entrenó con las 30 unidades de desarrollo y se guardó en [`ml/modelo-m1.json`](../ml/modelo-m1.json) antes de adquirir estas corridas: el commit de ese archivo es anterior a la evidencia (`git log -- ml/modelo-m1.json scans/evidencia/`). Aquí no se reentrena: la probabilidad se calcula con los coeficientes del JSON.

P(SUSTENTADO) es una **estimación estadística** aprendida de otros escenarios, no una prueba. La confirmación empírica es la de la referencia (controles internos). Con INDETERMINADO no hay verdad conocida: lo correcto es abstenerse, y M1 no puede.

| Unidad | Pliegue | Referencia | B0 | B1 | M1 congelado | P(S) | Lectura | Rasgos ≠ 0 |
| --- | --- | --- | --- | --- | --- | ---: | --- | --- |
| S47·anuncio-allow | metodos·apache-auth | INDETERMINADO | CONFIRMAR | REVISAR | REFUTAR | 0.19 | sin verdad conocida; B1 se abstiene y M1 decide igual | `familia_metodos` `herramienta_nikto` `b1_revisar` `metodos_control_falta` |
| S48·anuncio-allow | metodos·nginx-limit | DESCARTADO | CONFIRMAR | REFUTAR | REFUTAR | 0.12 | acierto | `familia_metodos` `herramienta_nikto` `b1_refutar` `metodos_control_rechaza` |

- **Rasgos que el modelo nunca vio encendidos** (coeficiente 0, no aportan nada): `metodos_control_falta`. El caso es nuevo para M1 justo en lo que lo distingue.

