---
name: diagnostico
description: Comprueba la instalación y muestra la biblioteca de Zotero y su índice (TheAIWriter)
---

Antes de nada, llama a la herramienta `usar_carpeta` del servidor `theaiwriter` con la ruta absoluta de tu carpeta de trabajo. Si devuelve `avisos`, menciónalos al usuario al principio de tu respuesta. Si el servidor `theaiwriter` o sus herramientas no aparecen, no leas ni ejecutes el código del plugin por tu cuenta: di al usuario que la primera vez el servidor instala sus dependencias y puede tardar unos minutos, y que cierre y vuelva a abrir Codex; si sigue sin aparecer, que siga «Si algo falla» del manual. Si el error dice que no encuentra uv o termina con el código 127, el servidor no puede arrancar porque falta uv: que lo instale o compruebe en una terminal dónde está con `which uv`; borrar `.venv` no lo arregla.

Comprueba la instalación o consulta la biblioteca con las herramientas MCP de `theaiwriter`. Responde siempre en español.

Petición del usuario: lo que haya pedido el usuario al llamar a esta skill

- Sin petición: llama a `diagnostico` y `probar_claude`, como comprobación de instalación. Avisa antes de que la prueba hace una llamada breve a Codex con la cuenta del usuario. Resume sistema, Python, Zotero (carpeta, obras y PDF), índice, documento actual y si Codex está disponible y respondió. Indica si Pandoc está disponible para exportar a Word. Añade un resumen de `colecciones_zotero` y `estado_indice`: colecciones y obras con PDF, indexadas o pendientes; si hay documento, di qué colecciones usa.
- «Actualiza el índice»: llama a `estado_indice` con `actualizar` a verdadero. No gasta llamadas a Codex. Di cuántas obras se indexaron, cuáles no dieron texto y cuáles fallaron.
- «Obras sin PDF»: consulta `estado_indice`, enuméralas y explica que no se pueden consultar ni comprobar hasta adjuntarles el PDF en Zotero.
- Otras peticiones sobre colecciones o biblioteca: usa `colecciones_zotero` y `estado_indice` según lo que se pide.

La biblioteca se gestiona en Zotero. TheAIWriter solo la lee y recoge los cambios en la siguiente búsqueda. Si una herramienta devuelve `error`, explica qué dice y cómo resolverlo. Si Zotero o Codex fallan, indica primero cómo completar el diagnóstico. Si la instalación funciona y falta `proyecto.yaml`, sugiere `theaiwriter:nuevo`. En un proyecto, muestra el siguiente paso y las alternativas que devuelve `estado_documento`.

Resume la instalación y termina con **Siguiente**, el motivo y **También puedes** cuando haya alternativas.
