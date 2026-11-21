# Fixtures sintéticas de adjudicación

[`adjudicacion-cabecera.json`](adjudicacion-cabecera.json) contiene tres ejemplos inventados para discutir cómo adjudicar una alerta de ausencia de `X-Content-Type-Options` en `GET /`. No hay salidas de escáner ni registros de ejecuciones. Estas fixtures quedan fuera del dataset real, del entrenamiento y de las métricas.

La observación HTTP indica qué cabeceras devuelve la respuesta ilustrada. El control de configuración es una fuente independiente: indica qué revisión estaba activa y qué se sabe de su configuración efectiva, no algo inferido de las cabeceras. `null` indica una revisión no verificada.

- **SUSTENTADO** (`cabecera-01`): la respuesta comparable no trae la cabecera; la configuración efectiva concuerda.
- **DESCARTADO** (`cabecera-02`): la respuesta comparable trae `nosniff` y la configuración efectiva lo corrobora; se refuta una alerta que sí existe en el ejemplo.
- **INDETERMINADO** (`cabecera-03`): no se puede vincular la respuesta con la revisión de la alerta, aunque coincidan el origen, el método y la ruta.

**Sin alerta** no equivale a **DESCARTADO**: no hay un hallazgo que adjudicar, por lo que no corresponde asignar una etiqueta de hallazgo. Ese escenario no se incluye en el JSON.
