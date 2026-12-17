---
name: ayuda
description: Explica qué hace cada comando, qué necesita y qué toca ahora (TheAIWriter)
---

Antes de nada, llama a la herramienta `usar_carpeta` del servidor `theaiwriter` con la ruta absoluta de tu carpeta de trabajo. Si devuelve `avisos`, menciónalos al usuario al principio de tu respuesta. Si el servidor `theaiwriter` o sus herramientas no aparecen, no leas ni ejecutes el código del plugin por tu cuenta: di al usuario que la primera vez el servidor instala sus dependencias y puede tardar unos minutos, y que cierre y vuelva a abrir Codex; si sigue sin aparecer, que siga «Si algo falla» del manual. Si el error dice que no encuentra uv o termina con el código 127, el servidor no puede arrancar porque falta uv: que lo instale o compruebe en una terminal dónde está con `which uv`; borrar `.venv` no lo arregla.

Explica TheAIWriter al usuario. Responde siempre en español, breve y sin tecnicismos. No escribas ni cambies ficheros y no lances comprobaciones ni revisiones: esta ayuda no gasta más que la conversación.

Duda del usuario: lo que haya pedido el usuario al llamar a esta skill

## Sin duda concreta

1. Llama a `estado_documento`. Si hay un proyecto, muestra su título y tipo antes de explicar cómo retomarlo.
2. Explica los comandos principales en una línea cada uno.
   - `theaiwriter:nuevo`: crea el documento (perspectiva, resultados o convocatoria) y dice qué materiales rellenar.
   - `theaiwriter:escribir`: plan y borrador con los PDF de Zotero; con «con pausa» espera a que apruebes el plan; con el nombre de una sección («Discusión») escribe o rehace solo esa.
   - En proyectos de Resultados, `theaiwriter:hallazgos` muestra de dónde sale cada resultado y te permite aprobarlo, editarlo o dejarlo pendiente.
   - `theaiwriter:comprobar` comprueba las citas y señala qué pasajes respaldan las frases citadas. Con «sin juez» hace solo las comprobaciones inmediatas. Con «evidencia» y una frase o un apartado, abre los detalles del informe. También avisa de figuras que faltan o están dibujadas con texto: las figuras son imágenes que guardas en `figuras/`.
   - `theaiwriter:exportar` crea un DOCX editable con Pandoc. Acepta una plantilla o estilo y ofrece exportar una copia provisional si sigues revisando.
3. Añade que `theaiwriter:estado` sirve para retomar el trabajo. Si toca corregir, revisar por criterios o resolver un problema de instalación, explica también el comando correspondiente.
4. Recuerda en una línea qué gasta cuota de la cuenta de Codex: escribir, el juez de `comprobar` (una llamada por párrafo con citas) y `revisar` (una llamada).

## Con una duda

Lee el manual del plugin, `la raíz del plugin (tres carpetas por encima de este SKILL.md)/docs/manual.md`, y, si la duda es sobre Word, LibreOffice, Pandoc o citas vivas, `la raíz del plugin (tres carpetas por encima de este SKILL.md)/docs/exportar.md`. Contesta con lo que digan; si no lo cubren, dilo y no lo inventes. Si la duda es sobre el documento actual, llama también a `estado_documento`.

Enlaza el [manual completo](https://github.com/mikelval82/TheAiWriter/blob/master/docs/manual.md). Usa el estado ya consultado o consúltalo antes de cerrar. Si falta `proyecto.yaml`, sugiere abrir la carpeta de trabajo y usar `theaiwriter:nuevo`, con `theaiwriter:diagnostico` como alternativa para comprobar la instalación. Ante otro error, indica cómo resolverlo antes de avanzar. En un proyecto, muestra **Siguiente** con `siguiente` y `motivo_siguiente`, y **También puedes** con `alternativas` cuando las haya. Si toca pasar a Word, enlaza la guía de exportación.
