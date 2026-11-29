# Hipótesis de la Fase 1 y qué mostraron los datos

La plantilla del informe no tiene una sección de hipótesis, así que no van en el informe. Las hipótesis salen de la [consigna](consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf) (sección 5) y sirven de guía para las conclusiones (sección 8 del informe) y para la oral.

Las cifras se verificaron el 2026-11-28 contra [`results/comparacion-familias.md`](../results/comparacion-familias.md), [`results/comparacion-m1.md`](../results/comparacion-m1.md) y [`results/omisiones.md`](../results/omisiones.md).

## H1. Limitaciones del escaneo

> Los reportes pueden contener hallazgos que no corresponden al estado real del servicio examinado.

**Se confirma.**

- De las 30 unidades T2 de desarrollo (S28–S46), 10 son `DESCARTADO`.
- En el universo de detección, el escáner dio 6 avisos falsos sobre 20 avisos reportados (32 escenarios × condición: 14 VP, 0 omisiones, 6 FP y 12 VN).
- S01–S27 no dieron ningún `DESCARTADO`; por eso se diseñaron las familias refutables. H1 se confirma en los casos donde la heurística del escáner es engañable, no en cualquier configuración.

## H2. Evidencia complementaria

> Incorporar verificaciones técnicas independientes puede reducir las confirmaciones incorrectas frente a aceptar directamente los reportes de escáneres.

**Se confirma.**

- En las 30 unidades de desarrollo, los FP bajan de 10 (B0) a 3 (B1) sin perder *recall* (1,00), con una abstención del 10 %.
- En las 25 unidades de prueba de M1, bajan de 9 a 3.
- Los 3 errores que quedan (S41 y S46 con banner falso, S45 con ETag coherente) son casos donde la evidencia externa coincide con el escáner: desde afuera no se pueden refutar.

## H3. Aprendizaje automático

> Un clasificador puede asistir en la distinción entre hallazgos sustentados y casos que requieren revisión, pero su utilidad depende de la calidad y diversidad de los ejemplos disponibles.

**Se confirma en parte.**

- M1 no supera a B1: F1 0,81 contra 0,91 sobre las 25 unidades de prueba. Repite los 3 FP de B1 y agrega 3 FN.
- Sin la decisión de B1 como rasgo (M1-sin-B1), empeora a F1 0,74 y 6 FP: lo que aprende es sobre todo a copiar la regla.
- Da probabilidades altas a errores y una confianza aparente a un caso sin verdad conocida: en S47, reservado e `INDETERMINADO`, refuta con P = 0,19.
- Esto confirma la segunda parte de H3: con 30 unidades y pocos grupos por familia, la utilidad está limitada por los ejemplos.
