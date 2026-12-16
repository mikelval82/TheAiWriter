"""Check a draft against the format rules of a journal ficha, without any model."""

import re
from pathlib import Path

from ai_writer.convocatoria import _COMMENT, _HEADING, JournalFicha, _draft_lines, _normalize
from ai_writer.figuras import check_draft_figures

_ABSTRACT = ("resumen", "abstract", "summary")
_KEYWORDS = ("palabras clave", "keywords", "key words")
_KEYWORD_LINE = re.compile(r"^\W*(?:palabras clave|keywords|key words)\W*:\W*(.*)$", re.I)
# Back matter that journals do not count as main text
_NOT_BODY = ("referencias", "references", "bibliografia", "bibliography", "agradecimientos",
             "acknowledg", "financiacion", "funding", "conflict", "conflicto", "contribucion",
             "author contributions", "data availability", "disponibilidad de datos")
_CITATION = re.compile(r"\[[^\]\n]*@[^\]\n]*\]")
_TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?\s*$")
_CAPTION = re.compile(r"^\W*(?:figura|figure|fig\.|tabla|table)\s+\d+", re.I)


def _starts(title: str, names: tuple[str, ...]) -> bool:
    return any(title.startswith(name) for name in names)


def _words(text: str) -> int:
    return sum(1 for token in _CITATION.sub("", text).split() if re.search(r"\w", token))


def _state(value: int, maximum: int | None) -> str:
    if maximum is None:
        return "sin_limite"
    return "excedido" if value > maximum else "aviso" if value >= maximum * 0.9 else "ok"


def check_journal_format(text: str, ficha: JournalFicha, language: str,
                         figures: dict | None = None) -> dict:
    """Measure the draft against `ficha.formato` and list the formalities to do by hand."""
    tramites = [{"requisito": t.requisito, **t.fuente.model_dump()} for t in ficha.tramites]
    rules = ficha.formato
    if rules is None:
        return {"sin_formato": True, "tramites": tramites}
    figures = figures if figures is not None else check_draft_figures(text, Path("."))
    drawn = {line.strip() for line in figures["texto_de_figuras"]}
    lines = _COMMENT.sub("", "\n".join(_draft_lines(text))).splitlines()
    sections: dict[str, list[str]] = {}
    headings, current = [], None
    body, keywords, excluded = [], None, set()
    for line in lines:
        if heading := _HEADING.match(line):
            title = _normalize(heading[2])
            if len(heading[1]) == 1:
                current = None
                continue
            if len(heading[1]) == 2 or current is None:
                current = title
                headings.append(heading[2].strip())
            sections.setdefault(current, [])
            continue
        if current is not None:
            sections[current].append(line)
        if match := _KEYWORD_LINE.match(line):
            keywords = match[1]
            excluded.add("palabras clave")
            continue
        if current is None or _starts(current, _ABSTRACT + _KEYWORDS + _NOT_BODY):
            if line.strip():
                excluded.add(current or "texto antes del primer apartado")
            continue
        if line.lstrip().startswith("|") or _TABLE_RULE.match(line) or _CAPTION.match(line):
            excluded.add("tablas y leyendas")
            continue
        if line.lstrip().startswith("![") or (line.strip() and line.strip() in drawn):
            excluded.add("figuras")
            continue
        body.append(line)
    report: dict = {"tramites": tramites, "excluido": sorted(excluded)}

    if (rule := rules.palabras) is not None:
        count = _words("\n".join(body))
        report["palabras"] = {"palabras": count, "maximo": rule.maximo,
                              "cuenta": rule.cuenta, "estado": _state(count, rule.maximo)}
    if (rule := rules.figuras_tablas) is not None:
        tables = len(figures["tablas"]) + sum(
            1 for f in figures["figuras_de_texto"] if f.get("tipo") == "tabla")
        count = len(figures["figuras"]) + len(figures["pendientes"]) + sum(
            1 for f in figures["figuras_de_texto"] if f.get("tipo", "figura") == "figura")
        report["figuras_tablas"] = {
            "figuras": count, "tablas": tables, "maximo": rule.maximo,
            "estado": "excedido" if count + tables > rule.maximo else "ok",
        }
    if (rule := rules.resumen) is not None:
        name = next((n for n in sections if _starts(n, _ABSTRACT)), None)
        abstract = "\n".join(line for line in sections.get(name, [])
                             if not _KEYWORD_LINE.match(line))
        entry = {"presente": name is not None, "palabras": _words(abstract),
                 "maximo": rule.palabras_maximo, "citas": len(_CITATION.findall(abstract)),
                 "sin_citas": rule.sin_citas}
        problems = name is None or (rule.sin_citas and entry["citas"]) or (
            rule.palabras_maximo is not None and entry["palabras"] > rule.palabras_maximo)
        entry["estado"] = "ausente" if name is None else "revisar" if problems else "ok"
        report["resumen"] = entry
    if (rule := rules.palabras_clave) is not None:
        if keywords is None:
            name = next((n for n in sections if _starts(n, _KEYWORDS)), None)
            keywords = " ".join(sections[name]) if name is not None else None
        terms = [t for t in re.split(r"[;,·\n]", keywords or "") if t.strip(" *_.")]
        count = len(terms)
        low = rule.minimo is not None and count < rule.minimo
        high = rule.maximo is not None and count > rule.maximo
        report["palabras_clave"] = {
            "numero": count, "minimo": rule.minimo, "maximo": rule.maximo,
            "estado": "ausentes" if keywords is None else "revisar" if low or high else "ok",
        }
    if rules.apartados:
        present = [_normalize(h) for h in headings]
        positions = {}
        for section in rules.apartados:
            title = _normalize(section.titulo)
            # «Discusión: lo que cambia» counts as «Discusión»
            positions[section.titulo] = next(
                (i for i, h in enumerate(present)
                 if h == title or h.startswith((title + " ", title + ":"))), None)
        missing = [t for t, i in positions.items() if i is None]
        found = [i for i in positions.values() if i is not None]
        report["apartados"] = {"faltan": missing, "orden": found == sorted(found)}
    if (rule := rules.idioma) is not None:
        wanted, current_language = rule.codigo.lower(), (language or "").lower()
        report["idioma"] = {"exigido": wanted, "proyecto": current_language,
                            "estado": "ok" if wanted.split("-")[0] ==
                            current_language.split("-")[0] else "distinto"}
    return report


def report_lines(report: dict) -> list[str]:
    """The journal sections of the verification report."""
    lines = ["", "## Formato de la revista", ""]
    if report.get("sin_formato"):
        lines.append("La ficha de la revista no tiene reglas de formato. Pide "
                     "/theaiwriter:revisar para completarla con las normas de autores.")
    if "error" in report:
        lines.append(report["error"])
    if words := report.get("palabras"):
        counted = f" La revista cuenta: {words['cuenta']}." if words["cuenta"] else ""
        lines.append(f"Palabras del cuerpo: {words['palabras']} de {words['maximo']}; "
                     f"{words['estado']}.{counted}")
    if excluded := report.get("excluido"):
        lines.append("No contado: título, encabezados, citas, " + ", ".join(excluded) + ".")
    if figures := report.get("figuras_tablas"):
        lines.append(f"Figuras y tablas: {figures['figuras']} figuras y {figures['tablas']} "
                     f"tablas de {figures['maximo']}; {figures['estado']}. Cuenta también las "
                     "pendientes y las dibujadas con texto.")
    if abstract := report.get("resumen"):
        if not abstract["presente"]:
            lines.append("Resumen: no hay apartado «Resumen» ni «Abstract».")
        else:
            maximum = f" de {abstract['maximo']}" if abstract["maximo"] else ""
            quotes = f"; {abstract['citas']} citas" if abstract["sin_citas"] else ""
            lines.append(f"Resumen: {abstract['palabras']} palabras{maximum}{quotes}; "
                         f"{abstract['estado']}.")
    if keywords := report.get("palabras_clave"):
        span = " a ".join(str(n) for n in (keywords["minimo"], keywords["maximo"]) if n is not None)
        lines.append(f"Palabras clave: {keywords['numero']} (se piden {span or 'algunas'}); "
                     f"{keywords['estado']}.")
    if sections := report.get("apartados"):
        lines.append("Apartados obligatorios que faltan: " + (", ".join(sections["faltan"])
                                                               or "ninguno") + ". Orden: "
                     + ("correcto." if sections["orden"] else "revisar."))
    if language := report.get("idioma"):
        lines.append(f"Idioma: la revista pide {language['exigido']} y el proyecto está en "
                     f"{language['proyecto'] or 'sin indicar'}; {language['estado']}.")
    if report.get("tramites"):
        lines += ["", "## Trámites antes del envío", "",
                  "No se comprueban: revísalos tú antes de enviar."]
        lines += [f"- {t['requisito']} ({t['fichero']}, p. {t['pagina']})"
                  for t in report["tramites"]]
    return lines
