"""Generate the Codex skills in codex/skills/ from the Claude Code commands in commands/.

Run it after changing a command: ``python scripts/generar_skills_codex.py``.
tests/test_codex.py fails while the skills are out of date.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMANDS = ROOT / "commands"
SKILLS = ROOT / "codex" / "skills"

PREAMBLE = (
    "Antes de nada, llama a la herramienta `usar_carpeta` del servidor `theaiwriter` con la "
    "ruta absoluta de tu carpeta de trabajo. Si devuelve `avisos`, menciónalos al usuario al "
    "principio de tu respuesta. Si el servidor `theaiwriter` o sus herramientas no aparecen, no "
    "leas ni ejecutes el código del plugin por tu cuenta: di al usuario que la primera vez el "
    "servidor instala sus dependencias y puede tardar unos minutos, y que cierre y vuelva a abrir "
    "Codex; si sigue sin aparecer, que siga «Si algo falla» del manual. Si el error dice que no "
    "encuentra uv o termina con el código 127, el servidor no puede arrancar porque falta uv: "
    "que lo instale o compruebe en una terminal dónde está con `which uv`; borrar `.venv` no lo "
    "arregla.\n\n"
)


def skill_text(command: str) -> str:
    """Translate one command file into a SKILL.md for Codex."""
    _, front, body = command.split("---", 2)
    description = re.search(r"^description:\s*(.+)$", front, re.MULTILINE).group(1).strip()
    body = body.lstrip()
    body = body.replace("$ARGUMENTS", "lo que haya pedido el usuario al llamar a esta skill")
    body = body.replace("${CLAUDE_PLUGIN_ROOT}/", "la raíz del plugin (tres carpetas por encima de este SKILL.md)/")
    body = body.replace("/theaiwriter:", "theaiwriter:")
    body = body.replace("Claude Code", "Codex").replace("Claude", "Codex")
    return f"---\nname: {{name}}\ndescription: {description} (TheAIWriter)\n---\n\n{PREAMBLE}{body}"


def expected() -> dict[Path, str]:
    """The skill files that the current commands produce."""
    files = {}
    for path in sorted(COMMANDS.glob("*.md")):
        text = skill_text(path.read_text(encoding="utf-8")).replace("{name}", path.stem)
        files[SKILLS / path.stem / "SKILL.md"] = text
    return files


def main() -> int:
    files = expected()
    for path in SKILLS.glob("*/SKILL.md"):
        if path not in files:
            path.unlink()
            path.parent.rmdir()
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    print(f"{len(files)} skills en {SKILLS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
