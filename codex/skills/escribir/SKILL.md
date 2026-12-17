---
name: escribir
description: Planifica y escribe el documento consultando los PDF de Zotero, y verifica las citas (TheAIWriter)
---

Antes de nada, llama a la herramienta `usar_carpeta` del servidor `theaiwriter` con la ruta absoluta de tu carpeta de trabajo. Si devuelve `avisos`, menciónalos al usuario al principio de tu respuesta. Si el servidor `theaiwriter` o sus herramientas no aparecen, no leas ni ejecutes el código del plugin por tu cuenta: di al usuario que la primera vez el servidor instala sus dependencias y puede tardar unos minutos, y que cierre y vuelva a abrir Codex; si sigue sin aparecer, que siga «Si algo falla» del manual. Si el error dice que no encuentra uv o termina con el código 127, el servidor no puede arrancar porque falta uv: que lo instale o compruebe en una terminal dónde está con `which uv`; borrar `.venv` no lo arregla.

Escribe el documento de la carpeta actual apoyándote en los PDF de sus colecciones de Zotero, con las herramientas del servidor MCP `theaiwriter`. Tú planificas y escribes; las herramientas te dan los pasajes. Responde al usuario siempre en español.

Petición del usuario: lo que haya pedido el usuario al llamar a esta skill

## Antes de empezar

1. Lee `proyecto.yaml`. Si no existe, explica que primero hay que crear el documento con `theaiwriter:nuevo` y para.
   - En una convocatoria, si el usuario pide «modalidad» o «modalidad [opción]», llama a `comprobar_ficha`. Si la ficha falta o tiene errores, guía a `theaiwriter:escribir solo ficha` y termina. Si la ficha carece de límites por modalidad, explícalo y termina. En otro caso, muestra las opciones y la selección actual si existe. Espera a que el usuario indique una opción, salvo que ya la haya indicado, y llama a `fijar_modalidad_convocatoria`. Muestra el límite y su cita. Indica como siguiente paso `theaiwriter:comprobar sin juez` si hay borrador, o `theaiwriter:escribir con pausa` para preparar el plan. Termina aquí y conserva el borrador y el plan.
   - En una convocatoria, si pide «presupuesto», consulta `comprobar_ficha`. Si la ficha falta o tiene errores, guía a `theaiwriter:escribir solo ficha` y termina. Si la ficha carece de una regla de idioma por costes directos, explícalo y termina. En otro caso, muestra los costes directos registrados y espera una cifra nueva o una solicitud explícita de dejarlos pendientes, salvo que el investigador ya la haya indicado. Llama entonces a `fijar_costes_directos_convocatoria` con el importe en euros sin separador de miles, o `null` para dejarlos pendientes. Muestra el efecto sobre el idioma y su fuente. Indica el siguiente paso y termina sin modificar el idioma, el plan ni el borrador.
   - En una convocatoria, si pide «datos», consulta `comprobar_ficha`. Si la ficha falta o tiene errores, guía a `theaiwriter:escribir solo ficha` y termina. Muestra las preguntas y opciones de los datos solicitados, o los valores que el investigador quiera cambiar. Llama a `fijar_dato_convocatoria` solo con una respuesta explícita. Para dejar un dato pendiente usa `null`. Indica el siguiente paso sin editar el borrador.
2. Llama obligatoriamente a `guia_escritura` y sigue la guía del tipo de documento. Completa sus preparativos antes de planificar.
   - Para «solo ficha» en una convocatoria, prepara o revisa la ficha siguiendo esa guía. Después resume su estado y termina indicando el siguiente paso, sin redactar ni modificar el borrador.
3. Lee `materiales/abstract.md`. Si no existe, está vacío o `guia_escritura` devuelve `abstract_vacio` a verdadero (solo tiene preguntas en comentarios y encabezados), haz la entrevista antes de seguir. Cada pregunta está en un comentario `<!-- … -->`. Hazlas de una en una, en ese orden, y espera cada respuesta antes de la siguiente; si tienes la herramienta `AskUserQuestion`, puedes usarla con una propuesta tuya como primera opción, pero el usuario contesta. Si una respuesta es vaga o mezcla dos cosas, repregunta una sola vez con un ejemplo de lo que falta. Si el usuario dice que aún no lo sabe, esa pregunta queda sin respuesta. Al terminar, escribe cada respuesta debajo de su comentario, con las palabras del usuario y sin añadir datos, cifras ni fuentes que no haya dicho. Enséñale el resultado, corrige lo que te pida y sigue. No contestes tú las preguntas aunque el usuario te lo pida sin haberlas visto.
   - En una convocatoria, si `materiales/equipo.md` sigue siendo plantilla, ofrece la misma entrevista con sus preguntas. Lo que el usuario no sepa se escribe como `[PENDIENTE: qué dato falta]`, nunca inventado.
4. Llama a `estado_indice` con `actualizar` a verdadero. Si hay obras sin PDF, dilo en una línea. Si solo redactas Métodos o Resultados de un estudio y sus materiales son suficientes, puedes omitir la búsqueda bibliográfica.

## Una sola sección

Si el usuario nombra una sección («Discusión», «solo Métodos», «rehaz la Introducción»), trabaja solo en ella:
- Si existe `borrador/plan.md`, úsalo y no repitas la exploración general ni el plan (pasos 5 a 7). Si no existe, haz primero el plan del documento entero, enséñalo y espera su aprobación antes de redactar.
- Escribe esa sección con los pasos 8 a 11, con búsquedas propias de la sección. En `borrador/documento.md` sustituye solo esa sección, de su encabezado al siguiente del mismo nivel, y deja el resto del texto tal cual. Si el documento no existe, créalo con los encabezados del plan y solo esa sección escrita.
- Si la sección ya tenía texto, la rehaces entera; en Métodos y Resultados, con el antes y después del paso 8. Para cambios puntuales, remite a `theaiwriter:corregir`.
- Al comprobar (pasos 12 a 14), el juez solo vuelve a juzgar las frases nuevas o cambiadas: resume lo de esta sección.
- Termina proponiendo la siguiente sección del plan que siga sin escribir, como `theaiwriter:escribir [sección]`.

## Plan

5. Para las secciones que requieren bibliografía, explora antes de planificar con `buscar_pasajes` sobre los temas del abstract, en el idioma de los papers y con los términos que usarían. Cada búsqueda trae unos 8 pasajes, como mucho 3 por obra, así que el número de búsquedas depende de la colección:
   - Si la colección tiene más de 30 obras con PDF (`con_pdf` de `estado_indice`), empieza por el catálogo: llama a `estado_indice` con `listar` a verdadero y, con el abstract delante, clasifica cada obra por su título en «del tema», «quizá» o «no». Un título puede engañar: en la duda, «quizá».
   - Haz al menos 6 búsquedas generales, con consultas distintas entre sí (temas, métodos, resultados, objeciones). No cuentes las obras tú: cada búsqueda devuelve `cobertura` con `obras_nuevas`, `obras_vistas` y `sin_ver`. Sigue mientras aparezcan obras nuevas y para cuando dos búsquedas seguidas den `obras_nuevas` 0.
   - Después, busca con `claves` las obras que aún no han salido: primero las «del tema» del catálogo, luego las «quizá», agrupando varias obras por búsqueda. En colecciones de 30 obras o menos, todas las que falten (`estado_indice` con `listar` te dice cuáles).
   - En total, como mucho 20 búsquedas, para no llenar tu contexto: el detalle se busca luego por secciones.
   - Termina el plan con «Obras de la colección que no se usan». Una línea con el motivo para cada obra «del tema» o «quizá» que no uses (buscada sin nada útil, o no buscada por el tope). Las clasificadas como «no» por el título, solo su número y tres ejemplos, para que el usuario pueda revisar la clasificación.
6. Escribe `borrador/plan.md`: el objetivo, las secciones (si `revista/ficha.yaml` tiene apartados obligatorios o límite de palabras del resumen, respétalos) y, para cada sección, qué va a sostener y qué obras lo apoyan. Para cada afirmación central de Introducción y Discusión, indica todas las obras que la sostienen, con su página y su pasaje, o déjala con una fuente pendiente. Si falta apoyo para una parte del abstract, señálalo.
   - Di cuántas obras prevés citar y compáralo con `referencias` de `guia_escritura`: el rango orientativo del tipo de documento y, si la revista lo fija, su máximo, que no se pasa. Si quedas por debajo del rango, explica por qué (la colección no da para más, faltan obras de un tema, falta buscar) en vez de añadir citas para llegar.
7. En un proyecto de Resultados, enseña el plan con los hallazgos por sección y pide aprobación antes de redactar. Aprobar el plan no aprueba hallazgos: si alguno sigue propuesto o pendiente, no lo uses y remite a `theaiwriter:hallazgos`. Aplica la misma pausa en los otros tipos si el usuario pidió «con pausa».
   - Si el abstract deja sin responder algo central (objetivos, hipótesis o resultados esperados), puedes proponerlo en el plan a partir de la bibliografía, en un apartado «Propuesto por Codex» y con las obras en que se apoya. Entonces pausa siempre, aunque no se pidiera «con pausa», y antes de pedir aprobación explica las consecuencias: el texto se escribirá en torno a esa propuesta y lo que depende de ella (métodos, cronograma, presupuesto, impacto) también; es lo que más pesa en la evaluación y no sale del equipo, así que conviene contrastarla; puede cambiar más adelante con `theaiwriter:escribir con pausa` del plan o de las secciones afectadas, que habrá que revisar. Si la aprueba, en el plan queda como propuesta aceptada de forma provisional y en `materiales/abstract.md` sigue como pendiente, para que el investigador la defina cuando la tenga.

## Escritura

8. Escribe `borrador/documento.md` sección a sección, en el idioma del documento. Si una sección de Métodos o Resultados ya existe, agrupa el antes y después de esa sección y espera a que el investigador elija qué cambios aplicar. Para cada sección:
   - Si la sección usa bibliografía, vuelve a buscar con consultas concretas de esa sección.
   - Antes de citar un dato, un resultado o una cifra de una obra, lee su contexto con `leer_pasaje`.
   - Cita con `[@clave]`, usando solo claves que hayan salido en `buscar_pasajes`, `leer_pasaje` o `leer_paginas`.
9. Reglas de las citas, sin excepciones:
   - Cada frase con cita dice lo que dice el pasaje que leíste, con el mismo alcance. No generalices un resultado de un estudio a «los estudios muestran»: «varios estudios» exige citar varios, y que cada uno lo diga.
   - Toda frase que diga lo que dice una obra lleva su `[@clave]` en la misma frase, aunque la anterior o la siguiente ya la citen. Sin cita no se comprueba.
   - Si la obra recoge la afirmación de otra obra, dilo así («según recogen…») o no la cites como hallazgo suyo.
   - La cita va justo detrás de lo que dice la obra. Lo que aportas tú (un plan, una hipótesis, una valoración) va en otra frase, no antes de la cita.
   - Ninguna cifra, muestra o tamaño de efecto atribuido a una obra que no hayas leído en un pasaje.
   - Nada de tu memoria: si lo sabes pero no está en los pasajes, no lleva cita de estas colecciones.
   - Una cita literal va entre «», copiada tal cual y en el idioma original del paper.
   - Si a una afirmación le falta fuente, márcala con `[@?]` en lugar de forzar una cita.
10. Varias obras para una misma afirmación:
   - En las afirmaciones de contexto o de consenso («los modelos de X se usan para Y», «la confianza alta no garantiza Z»), cita todas las obras de la colección que lo digan, normalmente de 2 a 4, cada una con su pasaje leído. Una afirmación así con una sola obra parece la opinión de un solo estudio.
   - Agrúpalas en una cita, `[@a; @b; @c]`, solo si cada obra sostiene la afirmación entera. Si cada una aporta una parte (una dio el 41 %, otra el 17 %), parte la frase o pon cada cita detrás de su parte.
   - El juez comprueba cada obra por separado: una que no lo diga sale marcada aunque las otras sí lo digan.
   - Prefiere la fuente primaria. Si una obra solo recoge lo que dijo otra, cita la original; si solo tienes la que lo recoge, dilo («según recoge…»).
   - Si dos claves son la misma obra (preprint y versión publicada), cita solo la publicada.
   - No añadas citas para llegar a un número: cada una tiene que aportar algo que se pueda comprobar en su pasaje.

11. Figuras y tablas:
   - Una figura es siempre un archivo de imagen (PNG, JPG o SVG) que hace el investigador y que se guarda en `figuras/` (en Resultados, también valen las de `resultados/`). Nunca la dibujes con texto, flechas, citas o bloques de código: no sale como figura en Word y el revisor la tomaría por real.
   - En el plan, propón cada figura que ayude de verdad: qué muestra, por qué ayuda, su pie y, si resume trabajos ajenos, de qué obras sale. Respeta el máximo de figuras y tablas de la ficha de la revista si lo hay. Pide al investigador que la haga o que te diga qué archivo usar.
   - En el borrador, si el archivo existe, enlázalo en su propio párrafo: `![Figura 1. Pie de la figura](figuras/nombre.png)`. Si aún no existe, deja en su lugar `[FIGURA PENDIENTE: Figura 1, qué debe mostrar]`. Las tablas van en Markdown, con su pie «Tabla 1. …» en el párrafo anterior.
   - Numera figuras y tablas por orden de aparición y nómbralas en el texto («la Figura 1 muestra…») solo si existen o están pendientes con ese número.

## Comprobación

12. Al terminar, avisa del coste del juez y llama a `comprobar_documento`. Resume las claves que no existan o estén fuera de las colecciones, las citas literales que no coincidan y lo que marque «Figuras y tablas».
13. El juez de apoyo corre en segundo plano y hace una llamada a Codex por cada párrafo con citas. Consulta el resultado con `estado_comprobacion` cuando lo pida o al cabo de unos minutos.
14. Con el resultado del juez, resume las frases tergiversadas, no apoyadas y parciales y los avisos sobre hallazgos, cifras o convocatoria. Las correcciones se proponen con `theaiwriter:corregir`, con el visto bueno del usuario.
15. Resume dónde están el borrador, el informe `informes/comprobacion.md` y la bibliografía `borrador/referencias.bib`. Indica cuántos pares de frase y obra se han juzgado del total y cuántos quedan pendientes. Si hay obras sin citar que podrían aportar algo, indícalas.

No edites a mano los archivos de `informes/`: los escriben las herramientas. Una ficha confirmada tampoco se edita: si algo de ella debe cambiar, explica qué y por qué, y espera a que el investigador la revise y la confirme de nuevo. Escribe solo los archivos que piden este comando y la guía del tipo de documento; no crees otros.

Antes de empezar, avisa en una línea de lo que gasta con la cuenta de Codex del usuario.

Antes de cerrar, llama a `estado_documento`. Muestra **Siguiente** con `siguiente` y `motivo_siguiente`, y **También puedes** con `alternativas` cuando las haya. Si el paso es pasar a Word, enlaza [la guía](https://github.com/mikelval82/TheAiWriter/blob/master/docs/exportar.md).
