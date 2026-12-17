---
name: estado
description: Muestra materiales pendientes, borrador, informes y las acciones disponibles (TheAIWriter)
---

Antes de nada, llama a la herramienta `usar_carpeta` del servidor `theaiwriter` con la ruta absoluta de tu carpeta de trabajo. Si devuelve `avisos`, menciónalos al usuario al principio de tu respuesta. Si el servidor `theaiwriter` o sus herramientas no aparecen, no leas ni ejecutes el código del plugin por tu cuenta: di al usuario que la primera vez el servidor instala sus dependencias y puede tardar unos minutos, y que cierre y vuelva a abrir Codex; si sigue sin aparecer, que siga «Si algo falla» del manual. Si el error dice que no encuentra uv o termina con el código 127, el servidor no puede arrancar porque falta uv: que lo instale o compruebe en una terminal dónde está con `which uv`; borrar `.venv` no lo arregla.

Llama a `estado_documento` y responde en español. Muestra el título, el tipo, los materiales pendientes, el avance del borrador y el estado de los informes. Si hay una copia de Word, muestra dónde está y si hay que actualizarla. En documentos de tipo Resultados, muestra los recuentos de hallazgos, incluidas las fuentes que han cambiado. Si ya hay una comprobación de hallazgos, indica cuántas frases coinciden y cuáles requieren revisar el vínculo o añadirlo. Si hay comprobación, usa el recuento de pares de frase y obra para explicar cuántos se han juzgado del total y cuántos quedan pendientes. Si hay fuentes por revisar, indica cuántas y dónde verlas. Llama a `estado_indice` solo si el usuario pregunta por Zotero o si la indexación afecta al siguiente paso.

Si `comprobacion` trae `figuras_por_resolver`, di cuántos avisos de figuras quedan (imágenes que faltan, figuras dibujadas con texto, pendientes) y que se resuelven guardando las imágenes en `figuras/` y con `theaiwriter:corregir`.

Si falta `proyecto.yaml`, sugiere abrir la carpeta de trabajo y usar `theaiwriter:nuevo`. Ante otro error, indica cómo resolverlo antes de avanzar.

Si el proyecto de convocatoria devuelve `modalidad`, muestra la selección y el máximo de páginas o la pregunta pendiente. Para modificar la elección, indica `theaiwriter:escribir modalidad`.

Si devuelve `idioma_por_presupuesto`, muestra si el importe en costes directos activa la condición de idioma y si el idioma declarado coincide. Para consultar o corregir el importe, indica `theaiwriter:escribir presupuesto`.

Si `comprobacion.pdf_final` está disponible, muestra el recuento y el máximo, o explica por qué sigue pendiente. Si se guardó o sustituyó el PDF después del informe, indica que debe volver a comprobarse.

Muestra **Siguiente** con `siguiente` y `motivo_siguiente`, y **También puedes** con `alternativas` cuando las haya. Si hace falta ayuda para exportar, enlaza [la guía](https://github.com/mikelval82/TheAiWriter/blob/master/docs/exportar.md).
