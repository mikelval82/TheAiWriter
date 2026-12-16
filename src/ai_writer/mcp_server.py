"""MCP tools for Claude to write with Zotero PDF passages and verify citations.

Exposes diagnostics, document setup, Zotero collections and passage consultation,
references, citation checks and document verification.

Claude Code starts it with ``uv run`` from the plugin folder; its working directory
is the folder where the student opened Claude, which is the document folder.
Codex starts it in the plugin folder instead, so its skills call ``usar_carpeta``.
"""

import contextlib
import functools
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import MCPServer

from ai_writer.evidencia import Fuente
from ai_writer.hallazgos import Propuesta, Seleccion
from ai_writer.library import PROJECT_FILE, LibraryError, Project
from ai_writer.reglas_convocatoria import Value
from config.settings import settings

server = MCPServer("theaiwriter")


# Codex starts plugin servers in the plugin folder and does not say where the user
# works, so its skills call `usar_carpeta` first.
_chosen_folder: Path | None = None
NO_FOLDER = (
    "Falta la carpeta de trabajo: llama antes a `usar_carpeta` con la ruta absoluta "
    "de la carpeta en la que trabaja el usuario."
)
FOLDER_FREE_TOOLS = {"usar_carpeta", "diagnostico", "probar_claude", "colecciones_zotero"}


def _needs_folder() -> bool:
    return (
        _chosen_folder is None
        and os.getenv("THEAIWRITER_CLIENTE") == "codex"
        and not os.getenv("CLAUDE_PROJECT_DIR")
    )


def _for_codex(value):
    """Name the steps as Codex skills: `theaiwriter:corregir` instead of `/theaiwriter:corregir`."""
    if isinstance(value, str):
        return value.replace("/theaiwriter:", "theaiwriter:")
    if isinstance(value, dict):
        return {key: _for_codex(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_for_codex(item) for item in value]
    return value


def tool(function):
    """Register a tool, routing its prints to stderr to preserve the MCP protocol."""

    @functools.wraps(function)
    def quiet(*args, **kwargs):
        if function.__name__ not in FOLDER_FREE_TOOLS and _needs_folder():
            return NO_FOLDER if function.__annotations__.get("return") is str else {"error": NO_FOLDER}
        with contextlib.redirect_stdout(sys.stderr):
            result = function(*args, **kwargs)
        return _for_codex(result) if os.getenv("THEAIWRITER_CLIENTE") == "codex" else result

    server.tool()(quiet)
    return quiet


# Works that searches have returned in this session, by document folder
_seen_works: dict[str, set[str]] = {}


def _document_folder() -> Path:
    if _chosen_folder is not None:
        return _chosen_folder
    return Path(os.getenv("CLAUDE_PROJECT_DIR") or os.getcwd())


@tool
def usar_carpeta(ruta: str) -> dict:
    """Fija la carpeta de trabajo del usuario (ruta absoluta). En Codex se llama antes que nada.

    Devuelve también los avisos pendientes del juez o del revisor, que en Claude Code
    entrega un hook.
    """
    from ai_writer.avisos import pop_notices

    global _chosen_folder
    folder = Path(ruta).expanduser()
    if not folder.is_absolute() or not folder.is_dir():
        return {"error": f"La ruta {ruta!r} no es una carpeta absoluta que exista."}
    _chosen_folder = folder.resolve()
    is_document = (_chosen_folder / PROJECT_FILE).exists()
    return {
        "carpeta": str(_chosen_folder),
        "es_un_documento": is_document,
        "avisos": pop_notices(_chosen_folder) if is_document else [],
    }


def _error(error: LibraryError) -> dict:
    return {"error": str(error)}


@tool
def diagnostico() -> dict:
    """Informa de dónde corre el plugin: sistema, Python, carpetas y con qué programa juzga."""
    from ai_writer.exportacion import pandoc_executable
    from ai_writer.zotero import Zotero, default_index_dir

    is_document = (_document_folder() / PROJECT_FILE).exists()
    try:
        zotero = Zotero()
        found = {
            "carpeta": str(zotero.root),
            "obras": len(zotero.works()),
            "con_pdf": sum(bool(w.pdfs) for w in zotero.works()),
        }
    except LibraryError as error:
        found = {"error": str(error)}
    return {
        "sistema": platform.platform(),
        "python": sys.version.split()[0],
        "carpeta_del_documento": str(_document_folder()),
        "es_un_documento": is_document,
        "zotero": found,
        "indice_de_pasajes": str(default_index_dir()),
        "claude_en_path": shutil.which("claude"),
        "codex_en_path": shutil.which(settings.ai.codex_bin),
        "juez_y_revisor": settings.ai.llm_backend,
        "pandoc": pandoc_executable(),
    }


@tool
def probar_claude() -> dict:
    """Hace una llamada breve con el programa del juez (Claude o Codex) y la cuenta del usuario."""
    if settings.ai.llm_backend == "codex":
        return _probar_codex()
    claude = shutil.which("claude")
    if claude is None:
        return {"ok": False, "error": "claude no está en el PATH del servidor"}
    start = time.monotonic()
    completed = subprocess.run(
        [
            claude,
            "-p",
            "Responde solo: ok",
            "--model",
            "haiku",
            "--output-format",
            "json",
            "--tools",
            "",
            "--no-session-persistence",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        stdin=subprocess.DEVNULL,
    )
    try:
        output = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return {"ok": False, "codigo": completed.returncode, "stderr": completed.stderr[-500:]}
    return {
        "ok": not output.get("is_error", True),
        "respuesta": output.get("result"),
        "segundos": round(time.monotonic() - start, 1),
    }


def _probar_codex() -> dict:
    from ai_writer.llm import LLMError, LLMRequest
    from ai_writer.llm.backends.codex_cli import CodexBackend

    start = time.monotonic()
    try:
        response = CodexBackend().complete(
            LLMRequest(system="", user="Responde solo: ok", model="", max_tokens=16, temperature=0, timeout=120)
        )
    except LLMError as error:
        return {"ok": False, "programa": "codex", "error": str(error)[-500:]}
    return {"ok": True, "programa": "codex", "respuesta": response.text, "segundos": round(time.monotonic() - start, 1)}


@tool
def crear_documento(
    tipo: str,
    titulo: str,
    idioma: str = "es",
    colecciones: list[str] | None = None,
    confirmado: bool = False,
) -> dict:
    """Crea `proyecto.yaml` y las carpetas materiales/, borrador/, informes/ y exportacion/.
    `confirmado` solo es verdadero si el usuario ha contestado, en un mensaje posterior a
    tus preguntas, al título, el tipo, el idioma y las colecciones; si no, no crea nada.
    `tipo` acepta «perspectiva», «resultados» o «convocatoria»; `idioma` es un código como
    «es» o «en». Resultados añade resultados/
    y analisis/; convocatoria añade convocatoria/ y materiales/equipo.md.
    Las colecciones se validan contra Zotero;
    sin colecciones, el documento usa todas las obras."""
    from ai_writer.consulta import open_index, scope

    if not confirmado:
        return {
            "creado": False,
            "aviso": "No se ha creado nada. Pregunta al usuario el título, el tipo, el idioma y "
            "las colecciones, con tu propuesta, y termina tu turno. Llama de nuevo con "
            "`confirmado` a verdadero cuando haya contestado.",
        }
    folder = _document_folder()
    try:
        project = Project.create(
            folder,
            tipo=tipo,
            titulo=titulo,
            idioma=idioma,
            colecciones=colecciones or [],
        )
        index = open_index()
        return {"documento": str(folder / PROJECT_FILE), **index.status(scope(project, index))}
    except LibraryError as error:
        return _error(error)
    except ValueError as error:
        return {"error": f"Datos no válidos: {error}"}


@tool
def guia_escritura() -> dict:
    """Lee proyecto.yaml y devuelve la guía de escritura obligatoria para su tipo."""
    from importlib.resources import files

    from ai_writer.library import is_template

    try:
        project = Project.load(_document_folder())
    except LibraryError as error:
        return _error(error)
    except ValueError as error:
        return {"error": f"Datos no válidos en proyecto.yaml: {error}"}
    guide = files("ai_writer").joinpath("guias", f"{project.tipo}.md")
    return {
        "tipo": project.tipo, "guia": guide.read_text(encoding="utf-8"),
        "abstract_vacio": is_template(_document_folder() / "materiales/abstract.md"),
        "referencias": _reference_range(project.tipo),
    }


# Usual number of references by document kind: a guide for the plan, never a target to fill
REFERENCE_RANGES = {"resultados": (25, 50), "perspectiva": (30, 60), "convocatoria": (15, 40)}


def _reference_range(kind: str) -> dict:
    """The usual range for the kind and, if the journal ficha sets one, its maximum."""
    from ai_writer.convocatoria import JournalFicha

    low, high = REFERENCE_RANGES[kind]
    answer = {"orientativo": f"{low} a {high}", "maximo": None}
    try:
        limit = JournalFicha.load(_document_folder()).referencias
    except LibraryError:
        limit = None
    if limit is not None:
        answer.update(maximo=limit.maximo, fuente=limit.fuente.model_dump())
    return answer


@tool
def estado_documento() -> dict:
    """Resume materiales, borrador, comprobación, revisión y siguiente paso, sin modelo."""
    from ai_writer.estado import document_status

    try:
        return document_status(_document_folder())
    except LibraryError as error:
        return _error(error)
    except ValueError as error:
        return {"error": f"Datos no válidos en el documento: {error}"}


def _results_folder() -> Path:
    folder = _document_folder()
    if Project.load(folder).tipo != "resultados":
        raise LibraryError("El registro de hallazgos está disponible en documentos de tipo resultados.")
    return folder


@tool
def estado_hallazgos(incluir_materiales: bool = True) -> dict:
    """Lista los hallazgos con su evidencia y versión. Puede incluir los archivos del estudio."""
    from ai_writer.evidencia import inventory
    from ai_writer.hallazgos import list_findings

    try:
        folder = _results_folder()
        report = {"hallazgos": list_findings(folder)}
        if incluir_materiales:
            report["materiales"] = inventory(folder)
        return report
    except (LibraryError, ValueError) as error:
        return {"error": str(error)}


@tool
def leer_evidencia_resultados(fuente: Fuente) -> dict:
    """Lee una celda CSV, un fragmento literal de una salida de Jupyter o una línea de resultados."""
    from ai_writer.evidencia import read_source

    try:
        evidence = read_source(_results_folder(), fuente)
        evidence.pop("codigo", None)
        return evidence
    except (LibraryError, ValueError) as error:
        return {"error": str(error)}


@tool
def guardar_hallazgos(propuestas: list[Propuesta]) -> dict:
    """Registra propuestas sin aprobar. Para editar, usa el id y la versión en sustituye."""
    from ai_writer.hallazgos import save_findings

    try:
        return {"hallazgos": save_findings(_results_folder(), propuestas)}
    except (LibraryError, ValueError) as error:
        return {"error": str(error)}


@tool
def decidir_hallazgos(
    seleccion: list[Seleccion], decision: Literal["aprobado", "pendiente"],
    respuesta_del_usuario: str = "",
) -> dict:
    """Guarda una decisión explícita del investigador usando el id y versión de cada hallazgo
    mostrado. `respuesta_del_usuario` es su mensaje con la decisión, copiado tal cual y
    posterior a enseñarle los hallazgos; se guarda junto a cada uno. Aprobar un plan, o
    pedirte que sigas sin preguntar, no es decidir hallazgos."""
    from ai_writer.hallazgos import decide_findings

    try:
        return {"hallazgos": decide_findings(_results_folder(), seleccion, decision,
                                             respuesta_del_usuario)}
    except (LibraryError, ValueError) as error:
        return {"error": str(error)}


@tool
def mostrar_ficha() -> str:
    """Muestra la ficha de convocatoria o revista como texto legible, sin modelo."""
    from ai_writer.convocatoria import ficha_text

    try:
        return ficha_text(_document_folder())
    except (LibraryError, ValueError) as error:
        return str(error)


@tool
def confirmar_ficha(revision: str | None = None, respuesta_del_usuario: str = "") -> dict:
    """Confirma tras el sí. En convocatoria pasa la revisión devuelta por comprobar_ficha.
    `respuesta_del_usuario` es su mensaje con el sí, copiado tal cual y posterior a enseñarle
    la ficha. Aprobar un plan o pedirte que sigas no confirma una ficha; si la ficha cambió
    después de confirmarla, enséñale qué cambió y vuelve a preguntar."""
    from ai_writer.convocatoria import confirm_ficha

    if not respuesta_del_usuario.strip():
        return {"confirmada": False, "motivo": (
            "Falta la respuesta del investigador. Enséñale la ficha, pregúntale si la confirma "
            "y pasa su respuesta tal cual.")}
    return confirm_ficha(_document_folder(), revision, respuesta_del_usuario.strip())


@tool
def leer_normas_revista(fichero: str = "", desde: int = 1, hasta: int | None = None) -> dict:
    """Texto extraído de los PDF de `revista/`, de 5 en 5 páginas como mucho, para el
    inventario de normas. Lee el texto aunque un banner tape la imagen de la página. Sin
    `fichero`, lista los PDF con su número de páginas."""
    from ai_writer.convocatoria import journal_pages

    try:
        return journal_pages(_document_folder(), fichero, desde, hasta)
    except LibraryError as error:
        return _error(error)


@tool
def comprobar_ficha() -> dict:
    """Comprueba la ficha contra sus PDF, sin modelo. En convocatoria devuelve revisión y reglas."""
    from ai_writer.convocatoria import JOURNAL_FICHA, check_ficha, check_journal_ficha

    folder = _document_folder()
    try:
        project = Project.load(folder)
    except LibraryError as error:
        return _error(error)
    except ValueError as error:
        return {"error": f"Datos no válidos en proyecto.yaml: {error}"}
    if project.tipo != "convocatoria" and (folder / JOURNAL_FICHA).exists():
        return check_journal_ficha(folder)
    return check_ficha(folder)


@tool
def fijar_modalidad_convocatoria(modalidad: str) -> dict:
    """Guarda la modalidad de la propuesta indicada explícitamente por el investigador."""
    from ai_writer.convocatoria import set_call_modality

    try:
        return set_call_modality(_document_folder(), modalidad)
    except (LibraryError, OSError) as error:
        return {"error": str(error)}


@tool
def fijar_costes_directos_convocatoria(importe_eur: str | None) -> dict:
    """Guarda costes directos indicados por el investigador. Usa euros sin miles o null."""
    from ai_writer.convocatoria import set_direct_costs

    try:
        return set_direct_costs(_document_folder(), importe_eur)
    except (LibraryError, OSError, ValueError) as error:
        return {"error": str(error)}


@tool
def fijar_dato_convocatoria(dato: str, valor: Value | None) -> dict:
    """Guarda un dato definido en la ficha tras la respuesta explícita del investigador."""
    from ai_writer.convocatoria import set_proposal_value

    try:
        return set_proposal_value(_document_folder(), dato, valor)
    except (LibraryError, OSError, ValueError) as error:
        return {"error": str(error)}


# Zotero: passages to consult while writing


def _zotero_document() -> tuple:
    """(passage index, the open document or None, item keys it may cite or None for all)."""
    from ai_writer.consulta import open_index, scope

    folder = _document_folder()
    project = Project.load(folder) if (folder / PROJECT_FILE).exists() else None
    index = open_index()
    return index, project, scope(project, index)


@tool
def colecciones_zotero() -> dict:
    """Lista las colecciones de Zotero de este ordenador, con cuántas obras tiene cada una
    y cuántas traen PDF. Solo las obras con PDF se pueden consultar por pasajes."""
    from ai_writer.consulta import open_index

    try:
        zotero = open_index().zotero
    except LibraryError as error:
        return _error(error)
    return {
        "carpeta": str(zotero.root),
        "obras": len(zotero.works()),
        "colecciones": [
            {
                "ruta": c.path,
                "obras": len(keys := zotero.item_keys([c.key])),
                "con_pdf": sum(bool(zotero.work(key).pdfs) for key in keys),
            }
            for c in zotero.collections()
        ],
    }


@tool
def estado_indice(actualizar: bool = False, listar: bool = False) -> dict:
    """Cuántas obras del documento (o de todo Zotero, fuera de un documento) tienen PDF y
    están indexadas. Con `actualizar`, indexa las pendientes: no gasta llamadas a Claude,
    pero la primera vez descarga el modelo de búsqueda y tarda unos segundos por PDF.
    Con `listar`, añade `obras_con_pdf`: la clave, el título y el año de cada obra citable.
    Las obras repetidas (preprint y publicada, o importadas dos veces) llevan
    `misma_obra_que` con la clave de la versión que se cita."""
    try:
        index, _, allowed = _zotero_document()
        done = index.update(allowed) if actualizar else None
        status = index.status(allowed)
    except LibraryError as error:
        return _error(error)
    works = [w for w in index.zotero.works() if allowed is None or w.item_key in allowed]
    status["obras_sin_pdf"] = [f"{w.title} ({w.year or 's. f.'})" for w in works if not w.pdfs][:50]
    repeated = index.duplicates(allowed)
    if repeated:
        status["repetidas"] = len(repeated)
    if listar:
        status["obras_con_pdf"] = [
            {"clave": index.keys[w.item_key], "titulo": w.title, "año": w.year}
            | ({"misma_obra_que": repeated[index.keys[w.item_key]]}
               if index.keys[w.item_key] in repeated else {})
            for w in works if w.pdfs and w.item_key in index.keys
        ]
    if done is not None:
        status["actualizacion"] = done
    return status


@tool
def buscar_pasajes(
    consulta: str, n: int = 8, claves: list[str] | None = None, por_obra: int = 3
) -> dict:
    """Busca pasajes en los PDF de las obras que el documento puede citar. Combina
    significado y palabras: funciona mejor en el idioma de los papers y con los términos
    que usarían. Cada resultado trae `id` (para `leer_pasaje`), la `clave` con la que se
    cita, `[@clave]`, la sección, las páginas y el texto literal. `claves` limita la
    búsqueda a esas obras; `por_obra` es el máximo de pasajes de una misma obra.
    `cobertura` cuenta las obras distintas que han salido en esta sesión: las nuevas de esta
    búsqueda, las vistas y las de la colección que aún no han salido.
    Cita solo lo que hayas leído aquí o en `leer_pasaje`."""
    try:
        index, project, allowed = _zotero_document()
        indexed = index.update(allowed) if index.pending(allowed) else None
        repeated = index.duplicates(allowed)
        citable = index.status(allowed)["con_pdf"] - len(repeated)
        if claves:
            wanted = {index.work_of(key.lstrip("@")) for key in claves} - {None}
            allowed = {w.item_key for w in wanted if allowed is None or w.item_key in allowed}
        results = index.search(consulta, n=n, item_keys=allowed, max_per_work=por_obra)
    except LibraryError as error:
        return _error(error)
    if project is not None:
        from ai_writer.consulta import record

        record(_document_folder(), consulta, [r["id"] for r in results])
    seen = _seen_works.setdefault(str(_document_folder()), set())
    found = {repeated.get(r["clave"], r["clave"]) for r in results}
    new = found - seen
    seen |= found
    answer = {
        "consulta": consulta,
        "resultados": results,
        "cobertura": {"obras_nuevas": len(new), "obras_vistas": len(seen),
                      "sin_ver": max(citable - len(seen), 0)},
    }
    if indexed:
        answer["indexadas_ahora"] = len(indexed["indexadas"])
    return answer


@tool
def leer_pasaje(id: str, alcance: str = "vecinos") -> dict:
    """Lee alrededor de un pasaje de `buscar_pasajes`. `alcance`: «vecinos» (el anterior,
    él y el siguiente) o «seccion» (la sección entera). Úsala antes de citar un dato
    concreto, para ver su contexto."""
    try:
        index, project, _ = _zotero_document()
        passages = index.read(id, "seccion" if alcance.lower().startswith("sec") else "vecinos")
    except LibraryError as error:
        return _error(error)
    if not passages:
        return {"error": f"No existe el pasaje «{id}»."}
    if project is not None:
        from ai_writer.consulta import record

        record(_document_folder(), None, [p["id"] for p in passages])
    return {"clave": passages[0]["clave"], "titulo": passages[0]["titulo"], "pasajes": passages}


@tool
def leer_paginas(clave: str, desde: int, hasta: int | None = None) -> dict:
    """Lee los pasajes de una obra que caen en esas páginas del PDF (como mucho 6 páginas
    por llamada)."""
    try:
        index, project, _ = _zotero_document()
        last = min(hasta or desde, desde + 5)
        passages = index.pages(clave.lstrip("@"), desde, last)
    except LibraryError as error:
        return _error(error)
    if not passages:
        return {"error": f"No hay texto de «{clave}» en las páginas {desde}-{last}."}
    if project is not None:
        from ai_writer.consulta import record

        record(_document_folder(), None, [p["id"] for p in passages])
    return {"clave": passages[0]["clave"], "titulo": passages[0]["titulo"], "pasajes": passages}


# References and citation checks


@tool
def referencia(clave: str) -> dict:
    """Datos de una obra de Zotero: título, autores, año, revista, DOI, BibTeX,
    pasajes disponibles y si está en las colecciones del documento."""
    from ai_writer.consulta import reference

    try:
        index, _, allowed = _zotero_document()
        found = reference(index, clave.lstrip("@"), allowed)
    except LibraryError as error:
        return _error(error)
    return found or {"error": f"La clave «{clave}» no existe en Zotero."}


@tool
def exportar_documento(
    estilo_csl: str | None = None, plantilla_docx: str | None = None, reemplazar: bool = False,
) -> dict:
    """Genera exportacion/documento.docx desde el borrador con Pandoc, sin modelo.
    El estilo y la plantilla son archivos del proyecto. Reemplaza solo cuando se indica."""
    from ai_writer.exportacion import export_document

    try:
        return export_document(
            _document_folder(), style=estilo_csl, template=plantilla_docx,
            replace_existing=reemplazar,
        )
    except (LibraryError, OSError, ValueError) as error:
        return {"error": str(error)}


@tool
def preparar_citas_vivas() -> dict:
    """Escribe `exportacion/documento-zotero.md`, una copia del borrador con las claves que cada
    obra tiene guardadas en Zotero (las de Better BibTeX), para pasarla a Word con citas vivas
    según `docs/exportar.md`. No cambia el borrador ni Zotero. `sin_clave_en_zotero` son las
    obras citadas que aún no tienen clave allí: el filtro no las convertirá."""
    from ai_writer.consulta import live_citations_draft

    try:
        index, _, _ = _zotero_document()
        return live_citations_draft(_document_folder(), index)
    except LibraryError as error:
        return _error(error)


@tool
def comprobar_citas(texto: str) -> dict:
    """Comprueba que cada `[@clave]` exista en Zotero y esté en las colecciones del
    documento. Úsala antes de dar por bueno cualquier texto con citas."""
    from ai_writer.verificacion import check_citations

    try:
        index, _, allowed = _zotero_document()
        report = check_citations(texto, index, allowed)
    except LibraryError as error:
        return _error(error)
    bad = report["desconocidas"] + report["fuera_de_las_colecciones"] + report["mal_formadas"]
    return {"correcto": not bad, **report}


@tool
def comprobar_documento(juez: bool = True) -> dict:
    """Verifica el borrador `borrador/documento.md` de un documento sobre Zotero. Al momento
    y sin gastar llamadas: que cada `[@clave]` exista y esté en las colecciones, y que cada
    cita literal entre comillas esté tal cual en el PDF; en documentos de tipo resultados,
    coteja las frases enlazadas con los hallazgos aprobados o busca las cifras de borradores
    anteriores en resultados/. En convocatorias,
    comprueba la ficha, el borrador y las páginas reales de `exportacion/documento.pdf` si existe.
    Además escribe
    `borrador/referencias.bib`. Con `juez`, lanza en segundo plano el juez de apoyo, que
    compara cada frase citada con pasajes de la obra (una llamada a Claude por párrafo con
    citas; el resultado se consulta con `estado_comprobacion`). El informe queda en
    `informes/comprobacion.md`."""
    from ai_writer import verificacion

    folder = _document_folder()
    try:
        data = verificacion.check_document(folder)
        if juez and not verificacion.judge_running(data):
            data = verificacion.start_judge(folder)
    except LibraryError as error:
        return _error(error)
    return verificacion.overview(data)


@tool
def estado_comprobacion() -> dict:
    """Resultado de la última verificación del borrador y cómo va el juez de apoyo: cuántas
    frases están apoyadas, parciales, tergiversadas o no apoyadas, y las que hay que
    revisar con el motivo."""
    from ai_writer import verificacion

    try:
        Project.load(_document_folder())
        return verificacion.overview(verificacion.status(_document_folder()))
    except LibraryError as error:
        return _error(error)


@tool
def evidencia_citas(frase: str = "", seccion: str = "", desde: int = 0, limite: int = 12) -> dict:
    """Muestra los veredictos guardados y sus pasajes de Zotero, incluidas las citas apoyadas.
    Filtra por un fragmento de la frase o por el nombre del apartado. No lanza el juez."""
    from ai_writer.verificacion import citation_evidence

    try:
        return citation_evidence(
            _document_folder(), phrase=frase, section=seccion, offset=desde, limit=limite
        )
    except (LibraryError, ValueError, OSError) as error:
        return {"error": str(error)}


@tool
def revisar_documento() -> dict:
    """Evalúa el borrador por criterios en segundo plano con una llamada a Claude.
    No cambia el borrador. El resultado se consulta con `estado_revision` y queda en
    `informes/revision.md`. Usa la ficha confirmada de convocatoria o revista, o los
    criterios genéricos del tipo si no hay revista."""
    from ai_writer import revisor

    try:
        return revisor.start_review(_document_folder())
    except LibraryError as error:
        return _error(error)


@tool
def estado_revision() -> dict:
    """Devuelve la revisión por criterios y las observaciones de coherencia de una convocatoria."""
    from ai_writer import revisor

    try:
        Project.load(_document_folder())
        return revisor.review_status(_document_folder())
    except LibraryError as error:
        return _error(error)


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
