"""Check that the figures and tables named in the draft exist, without any model."""

import re
from pathlib import Path

PENDING = re.compile(r"\[FIGURA PENDIENTE(?::\s*([^\]\n]*))?\]", re.I)
# Folders where Pandoc looks for images when exporting
IMAGE_FOLDERS = ("borrador", ".", "resultados", "figuras")
_IMAGE = re.compile(r"!\[([^\]\n]*)\]\(\s*<?([^)\s>]+)>?[^)\n]*\)")
_FIGURE = r"(?:figura|figure|fig\.)"
_TABLE = r"(?:tabla|table)"
_CAPTION = re.compile(rf"^\W*({_FIGURE}|{_TABLE})\s+(\d+)\s*[.:—–-]", re.I)
_NUMBER = re.compile(rf"({_FIGURE}|{_TABLE})\s+(\d+)", re.I)
_MENTION = re.compile(rf"\b({_FIGURE}|{_TABLE})s?\s+(\d+)(?!\d)", re.I)
_TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})\s*([\w-]*)")
_HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$")
_COMMENT = re.compile(r"<!--.*?-->", re.S)


def _kind(label: str) -> str:
    return "tabla" if re.match(_TABLE, label, re.I) else "figura"


def _blocks(lines: list[str]) -> list[dict]:
    """Paragraph-like blocks: consecutive non-blank lines, with fences kept whole."""
    blocks, current, fence, section = [], None, "", ""
    for index, line in enumerate(lines):
        marker = _FENCE.match(line)
        if fence:
            current["lines"].append(index)
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence):
                fence, current = "", None
            continue
        if marker:
            current = {"lines": [index], "fence": marker[2].lower() or "codigo",
                       "section": section}
            blocks.append(current)
            fence = marker[1]
            continue
        if heading := _HEADING.match(line):
            section, current = heading[1], None
            continue
        if not line.strip():
            current = None
            continue
        if current is None or current.get("fence"):
            current = {"lines": [], "fence": None, "section": section}
            blocks.append(current)
        current["lines"].append(index)
    return blocks


def _image_exists(folder: Path, target: str) -> bool:
    if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):  # a URL, not checked
        return True
    root = folder.resolve()
    for base in IMAGE_FOLDERS:
        path = (root / base / target).resolve()
        if path.is_relative_to(root) and path.is_file():
            return True
    return False


def check_draft_figures(text: str, folder: Path) -> dict:
    """Images and tables of the draft, the numbers the prose names, and what is missing."""
    lines = _COMMENT.sub(lambda m: "\n" * m[0].count("\n"), text).splitlines()
    blocks = _blocks(lines)
    figures, tables, text_figures, pending, captions = [], [], [], [], []
    figure_text: list[str] = []
    for position, block in enumerate(blocks):
        content = [lines[i] for i in block["lines"]]
        section = block["section"]
        if block["fence"] in ("mermaid", "dot", "graphviz"):
            text_figures.append({"numero": None, "seccion": section, "forma": block["fence"]})
            figure_text.extend(content)
            continue
        if block["fence"]:
            continue
        for line in content:
            for match in _IMAGE.finditer(line):
                number = _NUMBER.search(match[1])
                figures.append({
                    "numero": int(number[2]) if number else None, "ruta": match[2],
                    "existe": _image_exists(folder, match[2]), "seccion": section,
                })
            for match in PENDING.finditer(line):
                number = _NUMBER.search(match[1] or "")
                pending.append({"que": (match[1] or "").strip(), "seccion": section,
                                "numero": int(number[2]) if number else None})
        if any(_TABLE_RULE.match(line) for line in content):
            tables.append({"numero": None, "seccion": section, "bloque": position})
        caption = _CAPTION.match(content[0])
        if caption and not _IMAGE.search(content[0]):
            captions.append({"tipo": _kind(caption[1]), "numero": int(caption[2]),
                             "seccion": section, "bloque": position})

    for caption in captions:
        neighbours = [blocks[i] for i in range(caption["bloque"] - 1, caption["bloque"] + 2)
                      if 0 <= i < len(blocks)]
        if caption["tipo"] == "tabla":
            table = next((t for t in tables if abs(t["bloque"] - caption["bloque"]) <= 1
                          and t["numero"] is None), None)
            if table is not None:
                table["numero"] = caption["numero"]
                continue
        else:
            images = [b for b in neighbours if not b["fence"]
                      and any(_IMAGE.search(lines[i]) for i in b["lines"])]
            for image in images:
                for figure in figures:
                    if figure["numero"] is None:
                        figure["numero"] = caption["numero"]
                        break
            if images:
                continue
            if any(PENDING.search(lines[i]) for b in neighbours for i in b["lines"]):
                continue
        # A caption with nothing it describes: often a scheme drawn with text
        drawn = next((b for b in neighbours if b["fence"] or all(
            lines[i].lstrip().startswith(">") for i in b["lines"])), None)
        text_figures.append({
            "numero": caption["numero"], "tipo": caption["tipo"], "seccion": caption["seccion"],
            "forma": "texto" if drawn is not None else "solo_pie",
        })
        if drawn is not None:
            figure_text.extend(lines[i] for i in drawn["lines"])

    for index, figure in enumerate(figures, 1):
        if figure["numero"] is None:
            figure["numero"] = index
    for index, table in enumerate(tables, 1):
        if table["numero"] is None:
            table["numero"] = index
        table.pop("bloque")

    caption_lines = {blocks[c["bloque"]]["lines"][0] for c in captions}
    mentioned = {"figura": set(), "tabla": set()}
    for index, line in enumerate(lines):
        if index in caption_lines or _IMAGE.search(line):
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", line):
            if "@" in sentence:  # «la figura 6 de [@x]» is a figure of another work
                continue
            for match in _MENTION.finditer(sentence):
                mentioned[_kind(match[1])].add(int(match[2]))
    present = {"figura": {f["numero"] for f in figures} | {p["numero"] for p in pending},
               "tabla": {t["numero"] for t in tables}}
    order = [f["numero"] for f in figures]
    return {
        "figuras": figures,
        "tablas": tables,
        "imagenes_que_faltan": [f for f in figures if not f["existe"]],
        "sin_figura": [{"tipo": kind, "numero": n} for kind in ("figura", "tabla")
                       for n in sorted(mentioned[kind] - present[kind])
                       if not any(t.get("numero") == n and t.get("tipo", "figura") == kind
                                  for t in text_figures)],
        "figuras_de_texto": text_figures,
        "pendientes": pending,
        "orden": order == sorted(order),
        "texto_de_figuras": figure_text,
    }


def report_lines(report: dict) -> list[str]:
    """The figures section of the verification report."""
    figures, tables = report["figuras"], report["tablas"]
    lines = ["", "## Figuras y tablas", "",
             f"{len(figures)} figuras con imagen y {len(tables)} tablas."]
    for figure in report["imagenes_que_faltan"]:
        lines.append(f"- **Falta la imagen** de la figura {figure['numero']}: {figure['ruta']} "
                     f"({figure['seccion'] or 'sin sección'}). Guárdala en figuras/.")
    for entry in report["figuras_de_texto"]:
        label = f"{entry.get('tipo', 'figura').capitalize()} {entry['numero'] or 'sin número'}"
        if entry["forma"] == "solo_pie":
            reason = "tiene pie pero ninguna imagen ni tabla al lado"
        else:
            reason = "está dibujada con texto y no saldrá como figura en Word"
        lines.append(f"- **{label}** ({entry['seccion'] or 'sin sección'}) {reason}. "
                     "Sustitúyela por una imagen en figuras/ o por [FIGURA PENDIENTE: qué debe "
                     "mostrar].")
    for entry in report["sin_figura"]:
        lines.append(f"- El texto nombra la {entry['tipo']} {entry['numero']}, pero no existe.")
    if not report["orden"]:
        lines.append("- Las figuras no aparecen en orden de número.")
    for entry in report["pendientes"]:
        lines.append(f"- Figura pendiente ({entry['seccion'] or 'sin sección'}): "
                     f"{entry['que'] or 'sin descripción'}.")
    if len(lines) == 4:
        lines.append("Todas las figuras y tablas nombradas existen.")
    return lines


def problems(report: dict) -> int:
    """How many figure issues are left to solve before sending the manuscript."""
    return (len(report["imagenes_que_faltan"]) + len(report["figuras_de_texto"])
            + len(report["sin_figura"]) + len(report["pendientes"]) + (not report["orden"]))
