---
name: exportar
description: Exporta el borrador a Word con Pandoc (TheAIWriter)
---

Antes de nada, llama a la herramienta `usar_carpeta` del servidor `theaiwriter` con la ruta absoluta de tu carpeta de trabajo. Si devuelve `avisos`, menciónalos al usuario al principio de tu respuesta. Si el servidor `theaiwriter` o sus herramientas no aparecen, no leas ni ejecutes el código del plugin por tu cuenta: di al usuario que la primera vez el servidor instala sus dependencias y puede tardar unos minutos, y que cierre y vuelva a abrir Codex; si sigue sin aparecer, que siga «Si algo falla» del manual. Si el error dice que no encuentra uv o termina con el código 127, el servidor no puede arrancar porque falta uv: que lo instale o compruebe en una terminal dónde está con `which uv`; borrar `.venv` no lo arregla.

Exporta el borrador del proyecto a Word. Responde en español. Petición del usuario: lo que haya pedido el usuario al llamar a esta skill

1. Consulta `estado_documento`. Si falta un borrador, orienta a `theaiwriter:escribir`. Si la comprobación o la revisión está pendiente, falló, quedó desactualizada o señala problemas, consulta también los recuentos de hallazgos y el siguiente paso. Si `comprobacion` trae `figuras_por_resolver`, di que hay figuras pendientes, dibujadas con texto o sin imagen, que no saldrán bien en Word. Si queda algo por decidir, explica qué falta y ofrece el siguiente paso del estado o una exportación provisional. Continúa si el investigador pidió una exportación provisional o la acepta.
2. Si se pide un estilo CSL o una plantilla, usa la ruta del archivo correspondiente dentro del proyecto. Si ya existe `exportacion/documento.docx`, aplícale `reemplazar: true` solo si el usuario pidió reemplazarlo o lo confirmó.
3. Llama a `exportar_documento`. Si falta la bibliografía, orienta a `theaiwriter:comprobar sin juez`. Si falta Pandoc, enlaza su instalación y explica que puede indicar la ruta de una instalación existente con `THEAIWRITER_PANDOC`. Pide que vuelva a abrir Codex para repetir la exportación. Si Pandoc avisa de una figura o referencia que no se pudo incluir, indica qué corregir y propone `theaiwriter:exportar reemplazar` después de corregirlo.
4. Si se generó el DOCX, indica dónde está y si la exportación es provisional. Termina con **Siguiente** y el archivo que debe abrir en Word. Como alternativa, remite a `theaiwriter:estado` para retomar la revisión de los pendientes o a la [guía de exportación](https://github.com/mikelval82/TheAiWriter/blob/master/docs/exportar.md) si necesita citas vivas de Zotero.
   - Sin plantilla, el Word sale en A4, con márgenes de 2,5 cm y Calibri de 12 puntos (`formato`). En una convocatoria, si `exportar_documento` devuelve `plantilla`, muestra la regla de formato de la ficha si la hay y ofrece `theaiwriter:exportar reemplazar` con el modelo oficial de Word guardado en el proyecto.
   - En una convocatoria, cuando la memoria respete la plantilla oficial, guarda su PDF como `exportacion/documento.pdf`. Después usa `theaiwriter:comprobar sin juez` para contar las páginas y contrastarlas con la ficha.

La exportación estándar usa referencias formateadas. El borrador sigue en Markdown.
