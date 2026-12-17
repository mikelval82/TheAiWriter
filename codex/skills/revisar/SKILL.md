---
name: revisar
description: Evalúa el borrador por criterios y propone trabajo concreto sin cambiarlo (TheAIWriter)
---

Antes de nada, llama a la herramienta `usar_carpeta` del servidor `theaiwriter` con la ruta absoluta de tu carpeta de trabajo. Si devuelve `avisos`, menciónalos al usuario al principio de tu respuesta. Si el servidor `theaiwriter` o sus herramientas no aparecen, no leas ni ejecutes el código del plugin por tu cuenta: di al usuario que la primera vez el servidor instala sus dependencias y puede tardar unos minutos, y que cierre y vuelva a abrir Codex; si sigue sin aparecer, que siga «Si algo falla» del manual. Si el error dice que no encuentra uv o termina con el código 127, el servidor no puede arrancar porque falta uv: que lo instale o compruebe en una terminal dónde está con `which uv`; borrar `.venv` no lo arregla.

Revisa el borrador de la carpeta actual por criterios con el servidor MCP `theaiwriter` y explica dónde trabajar más, en español. No cambia el borrador. Escribe solo los archivos que pide este comando (`revista/inventario.md` y `revista/ficha.yaml`); no crees otros.

Petición del usuario: lo que haya pedido el usuario al llamar a esta skill

1. Lee `proyecto.yaml` y determina el origen de los criterios:
   - Tipo `convocatoria`: llama a `comprobar_ficha`. Si falta, hay fallidos o requiere confirmación, sigue el procedimiento de `theaiwriter:escribir solo ficha` antes de revisar la memoria. Si falta la modalidad, sigue `theaiwriter:escribir modalidad`. Debe haber al menos un criterio de evaluación con fuente.
   - Si el usuario nombra una revista, pídele que deje en `revista/` las normas de autores, la guía de revisores y, si las hay, las páginas de tipos de artículo, en PDF. Antes de la ficha, haz el inventario de normas en `revista/inventario.md`:
     - Lee el texto de cada PDF con `leer_normas_revista`: sin fichero te dice cuántas páginas tiene cada uno; luego pide de 5 en 5 hasta que `siguiente` sea nulo, sin saltarte ninguna. Lee ese texto y no la imagen del PDF: en las capturas de webs, un banner puede tapar la página, pero no su texto. Abre la imagen solo si una página trae una tabla o figura que el texto no deja entender. Por cada PDF, un encabezado `## fichero.pdf` y una línea por página: `- p. N: …` con cada norma o regla útil para escribir o enviar el manuscrito, en pocas palabras y con su cifra si la tiene, o `- p. N: nada` si no trae ninguna. Descarta lo demás (publicidad, servicios, avisos de cookies, ejemplos repetidos). Si algo de la página no se lee bien (texto tapado o cortado), dilo en su línea.
     - `comprobar_ficha` falla si falta alguna página en el inventario.
     - Si el inventario muestra varios tipos de artículo con límites distintos, pregunta al usuario cuál es el suyo y espera la respuesta, salvo que ya lo haya dicho; usa solo los límites de ese tipo.

     Redacta `revista/ficha.yaml` a partir del inventario, sin volver a la memoria de lo leído: cada norma del inventario acaba en un grupo o se descarta por no aplicar al tipo de artículo. Cada elemento lleva una cita literal de al menos seis palabras de su página. Di que algo «no consta» solo si no aparece en ninguna línea del inventario. Reparte cada norma en uno de tres grupos:
     - **Criterios** (`criterios`), lo que se juzga leyendo el texto: si la revista da una lista expresa de criterios de publicación o evaluación, van primero, uno por elemento, sin juntarlos ni saltarse ninguno y con su nombre. Si un elemento tiene menos de seis palabras, cita el tramo seguido de la lista que lo contiene, copiado tal cual, con los elementos vecinos que hagan falta. Las demás exigencias para evaluar el manuscrito que detallen un criterio de la lista van en su `descripcion`. Con las que queden, también las de las normas de autores sobre contenido (por ejemplo, que el título enuncie la conclusión), agrupa por tema en pocos criterios más, sin pasar de unos 10 en total salvo que la lista ya los supere. La `descripcion` no añade exigencias que no estén en los PDF.
     - **Formato** (`formato` y `referencias`), lo que se puede contar en el borrador: máximo de palabras (con lo que la revista cuenta, en sus palabras), de figuras y tablas, del resumen y si el resumen va sin citas, número de palabras clave, apartados obligatorios en su orden, idioma y máximo de referencias. Pon solo lo que los PDF fijen para el tipo de artículo; quita lo demás.
     - **Trámites** (`tramites`), lo que se hace aparte o no se puede contar y es obligatorio para enviar este artículo: declaraciones exigidas (uso de IA, conflictos de interés, financiación, disponibilidad de datos), carta de presentación, datos del formulario de envío, estilo de las referencias, abreviaturas. Solo los importantes, como mucho unos 12, cada uno en una frase. Deja fuera lo que no aplica a este artículo (ecuaciones si no las hay, temas especiales, otros tipos de artículo) y los consejos generales de buena práctica: siguen en el inventario.

     Plazos y tasas no van en ningún grupo. Escribe la ficha en YAML de bloques, como este esquema (no en JSON):

     ```yaml
     revista: "Nombre de la revista"
     confirmada: false
     tipo_articulo:          # solo si los PDF distinguen tipos de artículo
       nombre: "Perspective"
       fuente: {fichero: "tipos-de-articulo.pdf", pagina: 8, cita: "Copia aquí la cita literal"}
     criterios:
       - nombre: "Nombre del criterio"
         maximo: null         # puntuación solo si consta en el PDF
         umbral: null         # umbral solo si consta en el PDF
         descripcion: "Descripción del criterio según el PDF"
         fuente:
           fichero: "guia-revisores.pdf"
           pagina: 2          # página del PDF, desde 1
           cita: "Copia aquí una cita literal de al menos seis palabras del PDF"
     referencias:             # solo si los PDF fijan un máximo de referencias; si no, quítalo
       maximo: 50
       fuente: {fichero: "normas-autores.pdf", pagina: 3, cita: "Copia aquí la cita literal del límite"}
     formato:                 # quita las reglas que los PDF no fijen
       palabras: {maximo: 3000, cuenta: "lo que la revista dice que cuenta", fuente: {…}}
       figuras_tablas: {maximo: 2, fuente: {…}}
       resumen: {palabras_maximo: 250, sin_citas: true, fuente: {…}}
       palabras_clave: {minimo: 5, maximo: 8, fuente: {…}}
       apartados:             # obligatorios, en el orden que pide la revista
         - {titulo: "Introduction", fuente: {…}}
       idioma: {codigo: "en", fuente: {…}}
     tramites:
       - {requisito: "Declarar el uso de IA generativa en los agradecimientos", fuente: {…}}
     ```

     Los valores del ejemplo son ilustrativos: sustitúyelos por los de los PDF, y cada `{…}` por `{fichero, pagina, cita}`. Los títulos de `apartados` van como los escribirá el borrador. Llama a `comprobar_ficha`, corrige los fallidos y revisa los avisos de página. Si no hay fallidos, enseña el texto de `mostrar_ficha` y pregunta «¿Confirmas la ficha? (sí/no)». Llama a `confirmar_ficha` solo tras el sí. No enseñes el YAML salvo que el usuario lo pida. Recuerda que el formato lo mide `theaiwriter:comprobar` y los trámites salen allí como lista para antes del envío.
   - Si ya existe `revista/ficha.yaml` en un artículo, usa sus criterios aunque el usuario no vuelva a nombrar la revista; compruébala igualmente con `comprobar_ficha`. Si no tiene `formato` ni `tramites`, ofrece completarla con las normas de autores: inventario y tres grupos, como arriba; si no hay fallidos y falta confirmación, enseña `mostrar_ficha`, pregunta «¿Confirmas la ficha? (sí/no)» y llama a `confirmar_ficha` solo tras el sí.
   - Sin revista ni ficha de revista, usa los criterios genéricos del tipo (`perspectiva` o `resultados`) y dilo al usuario.
2. Recomienda haber pasado `theaiwriter:comprobar` antes: la revisión usa su resultado de apoyo de las citas y actualiza las comprobaciones que no necesitan un modelo. No vuelve a juzgar las citas.
3. Avisa en una línea de que hace una llamada a Codex con su cuenta y corre en segundo plano. Llama a `revisar_documento`; consulta `estado_revision` cuando el usuario lo pida o pasados unos minutos.
4. Presenta las prioridades y, por criterio, su nivel y el trabajo que haría falta. Señala las carencias con el apartado del borrador; no des puntuaciones numéricas. Recuerda que la evaluación es automática y orientativa y no sustituye a la de la convocatoria o revista. Los `[PENDIENTE: …]` piden conseguir el dato, nunca inventarlo; reconocer limitaciones y riesgos es una fortaleza.
   - En convocatorias, presenta también las observaciones de coherencia entre objetivos y métodos, actividades y cronograma y actividades y presupuesto. Indica el apartado, la línea y el pasaje del borrador para cada observación. Señala si alguna relación quedó pendiente o se revisó solo en parte. Para proponer cambios usa `theaiwriter:corregir coherencia`.
5. Conserva el borrador y resume el estado de la revisión. No edites a mano `informes/revision.md` ni la ficha ya confirmada: si tienes algo que añadir a la revisión, dilo en tu respuesta.

El informe completo queda en `informes/revision.md` y el resultado también en `informes/revision.json`.

Antes de cerrar, llama a `estado_documento`. Muestra **Siguiente** con `siguiente` y `motivo_siguiente`, y **También puedes** con `alternativas` cuando las haya. Si el paso es pasar a Word, enlaza [la guía](https://github.com/mikelval82/TheAiWriter/blob/master/docs/exportar.md).
