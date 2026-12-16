from ai_writer.figuras import check_draft_figures, problems, report_lines
from tests.test_passages import library  # noqa: F401
from tests.test_zotero_tools import document  # noqa: F401

DRAFT = """# Título

## Introducción

Como muestra la Figura 1, el método funciona; la Tabla 1 resume los datos y la Figura 4 no
existe.

![Figura 1. El método](figuras/metodo.png)

**Tabla 1. Datos**

| A | B |
| --- | --- |
| 1 | 2 |

## Discusión

**Figura 2. Esquema del flujo**

> Datos → Modelo
> Modelo → Resultado

![Figura 3. Falta el archivo](figuras/no-esta.png)

[FIGURA PENDIENTE: Figura 5, mapa de los bolsillos]

```mermaid
graph LR; A-->B
```
"""


def test_figures_tables_and_their_problems(tmp_path):
    (tmp_path / "figuras").mkdir()
    (tmp_path / "figuras/metodo.png").write_bytes(b"png")
    report = check_draft_figures(DRAFT, tmp_path)
    assert [(f["numero"], f["existe"]) for f in report["figuras"]] == [(1, True), (3, False)]
    assert [t["numero"] for t in report["tablas"]] == [1]
    assert [f["ruta"] for f in report["imagenes_que_faltan"]] == ["figuras/no-esta.png"]
    drawn = report["figuras_de_texto"]
    assert [(d["numero"], d["forma"]) for d in drawn] == [(None, "mermaid"), (2, "texto")]
    assert report["sin_figura"] == [{"tipo": "figura", "numero": 4}]
    assert report["pendientes"][0]["numero"] == 5 and report["orden"] is True
    assert any("Modelo → Resultado" in line for line in report["texto_de_figuras"])
    assert problems(report) == 5
    text = "\n".join(report_lines(report))
    assert "Falta la imagen** de la figura 3" in text
    assert "Figura 2** (Discusión) está dibujada con texto" in text
    assert "nombra la figura 4, pero no existe" in text
    assert "Figura pendiente (Discusión)" in text


def test_clean_draft_and_order(tmp_path):
    clean = "## A\n\nVéase la Figura 1.\n\n![Figura 1. Uno](uno.png)\n"
    (tmp_path / "borrador").mkdir()
    (tmp_path / "borrador/uno.png").write_bytes(b"png")
    report = check_draft_figures(clean, tmp_path)
    assert problems(report) == 0
    assert "Todas las figuras y tablas nombradas existen." in report_lines(report)
    swapped = "![Figura 2. Dos](uno.png)\n\n![Figura 1. Uno](uno.png)\n"
    assert check_draft_figures(swapped, tmp_path)["orden"] is False


def test_caption_without_anything_and_urls(tmp_path):
    report = check_draft_figures(
        "**Figura 1. Sola**\n\nTexto normal.\n\n![Figura 2. Web](https://x.org/a.png)\n",
        tmp_path)
    assert report["figuras_de_texto"][0]["forma"] == "solo_pie"
    assert report["imagenes_que_faltan"] == []
    other = check_draft_figures("Su figura 6 lo muestra [@lee2021]. Véase la Figura 7.\n",
                                tmp_path)
    assert other["sin_figura"] == [{"tipo": "figura", "numero": 7}]


def test_pending_figures_reach_status_and_reviewer(document):  # noqa: F811
    from ai_writer import mcp_server, revisor, verificacion

    mcp_server.crear_documento("perspectiva", "T", confirmado=True)
    assert (document / "figuras").is_dir()
    (document / "figuras").rmdir()
    (document / "borrador/documento.md").write_text(
        "## Introducción\n\nTexto.\n\n[FIGURA PENDIENTE: esquema del método]\n", encoding="utf-8")
    data = verificacion.check_document(document)
    assert (document / "figuras").is_dir()
    assert mcp_server.estado_documento()["comprobacion"]["figuras_por_resolver"] == 1
    summary = revisor._verification_summary(data)
    assert summary["figuras"]["pendientes"][0]["que"] == "esquema del método"
