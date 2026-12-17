---
name: nuevo
description: Convierte la carpeta actual en un documento nuevo de TheAIWriter (TheAIWriter)
---

Antes de nada, llama a la herramienta `usar_carpeta` del servidor `theaiwriter` con la ruta absoluta de tu carpeta de trabajo. Si devuelve `avisos`, menciónalos al usuario al principio de tu respuesta. Si el servidor `theaiwriter` o sus herramientas no aparecen, no leas ni ejecutes el código del plugin por tu cuenta: di al usuario que la primera vez el servidor instala sus dependencias y puede tardar unos minutos, y que cierre y vuelva a abrir Codex; si sigue sin aparecer, que siga «Si algo falla» del manual. Si el error dice que no encuentra uv o termina con el código 127, el servidor no puede arrancar porque falta uv: que lo instale o compruebe en una terminal dónde está con `which uv`; borrar `.venv` no lo arregla.

Prepara un documento nuevo de TheAIWriter en la carpeta actual, con las obras de Zotero. Responde siempre en español.

Idea del usuario: lo que haya pedido el usuario al llamar a esta skill

## Cómo preguntar

Las decisiones son del usuario: pregúntale aunque su idea parezca dejar clara la respuesta. Si tienes la herramienta `AskUserQuestion`, úsala, con tu propuesta como primera opción. Si no la tienes, pregunta en un mensaje corto y espera su respuesta. No des por contestada ninguna pregunta, ni siquiera si el usuario dijo que aceptaba tus propuestas antes de verlas.

## Pasos

1. Si la carpeta ya tiene un `proyecto.yaml`, explica que puede retomarla e indica el siguiente paso con `estado_documento`. En caso contrario, llama a `colecciones_zotero`. Si devuelve `error`, explica cómo comprobar Zotero con `theaiwriter:diagnostico` antes de intentar crear el proyecto.
2. Pregunta estos cuatro puntos, con tu propuesta para cada uno:
   - Título de trabajo: tu propuesta y la opción de escribir otro.
   - Tipo de documento: ensayo de perspectiva (`perspectiva`), artículo con resultados propios (`resultados`) o memoria para una convocatoria (`convocatoria`). En resultados, las tablas (CSV), figuras y salidas van en `resultados/`. Las notas se pueden añadir a `materiales/`, y los scripts y cuadernos van en `analisis/`. En convocatoria, los PDF oficiales (convocatoria, instrucciones de la memoria y plantilla) van en `convocatoria/`, y el equipo y los recursos se describen en `materiales/equipo.md`.
   - Idioma del documento (por defecto, español).
   - Colecciones de Zotero que usa, mostrando las que hay con sus obras y cuántas traen PDF. Una colección incluye sus subcolecciones; ninguna significa todo Zotero.
3. Después de preguntar, termina tu turno: la respuesta llega en el siguiente mensaje del usuario. Cuando haya contestado a los cuatro puntos, llama a `crear_documento` con el `tipo` elegido («perspectiva», «resultados» o «convocatoria»), el idioma como código (`es`, `en`…) y `confirmado` a verdadero.
4. Llama a `estado_indice` con `actualizar` a verdadero. Avisa antes de que no gasta llamadas a Codex y de que la primera vez tarda unos segundos por PDF.
5. Resume lo creado y cuántas obras con PDF están indexadas. Para Resultados, usa también `estado_hallazgos` para indicar qué materiales ha detectado el plugin.
6. Pregunta: «¿Contestamos ahora las preguntas del abstract? Son cuatro y se tarda unos minutos.» Si dice que sí, haz la entrevista. Si prefiere dejarlo, di que `theaiwriter:escribir` se las hará cuando empiece.

## Entrevista del abstract

Lee `materiales/abstract.md`: cada pregunta está en un comentario `<!-- … -->`. Hazlas de una en una, en ese orden, y espera cada respuesta antes de la siguiente. Si una respuesta es vaga o mezcla dos cosas, repregunta una sola vez con un ejemplo de lo que falta. Si el usuario dice que aún no lo sabe, esa pregunta queda sin respuesta. Al terminar, escribe cada respuesta debajo de su comentario, con las palabras del usuario y sin añadir datos, cifras ni fuentes que no haya dicho. Enséñale el resultado y corrige lo que te pida.

En una convocatoria, ofrece después la misma entrevista para `materiales/equipo.md`, con sus preguntas. Lo que el usuario no sepa se escribe como `[PENDIENTE: qué dato falta]`, nunca inventado.

Antes de cerrar, llama a `estado_documento`. Muestra **Siguiente** con `siguiente` y `motivo_siguiente`, y **También puedes** con `alternativas` cuando las haya. Si el paso es pasar a Word, enlaza [la guía](https://github.com/mikelval82/TheAiWriter/blob/master/docs/exportar.md).
