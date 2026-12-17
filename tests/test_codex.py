"""Tests for running the MCP tools from Codex, which does not give the user's folder."""

import json

import pytest

from ai_writer import mcp_server


@pytest.fixture
def codex(tmp_path, monkeypatch):
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    monkeypatch.setenv("THEAIWRITER_CLIENTE", "codex")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(mcp_server, "_chosen_folder", None)
    return tmp_path


def test_tools_ask_for_the_folder_until_it_is_chosen(codex):
    assert mcp_server.estado_documento() == {"error": mcp_server.NO_FOLDER}
    assert mcp_server.mostrar_ficha() == mcp_server.NO_FOLDER

    folder = codex / "doc"
    folder.mkdir()
    (folder / "proyecto.yaml").write_text("tipo: perspectiva\n")
    (folder / "informes").mkdir()
    (folder / "informes" / "avisos.json").write_text('[{"texto": "El juez ha terminado.", "fecha": "hoy"}]')
    assert mcp_server.usar_carpeta(str(folder)) == {
        "carpeta": str(folder), "es_un_documento": True, "avisos": ["El juez ha terminado."]
    }
    assert mcp_server.usar_carpeta(str(folder))["avisos"] == []
    assert mcp_server._document_folder() == folder
    assert "error" not in mcp_server.diagnostico()


def test_usar_carpeta_rejects_relative_or_missing_paths(codex):
    assert "error" in mcp_server.usar_carpeta("doc")
    assert "error" in mcp_server.usar_carpeta(str(codex / "no-existe"))
    assert mcp_server._chosen_folder is None


def test_claude_code_needs_no_folder(tmp_path, monkeypatch):
    monkeypatch.delenv("THEAIWRITER_CLIENTE", raising=False)
    monkeypatch.setattr(mcp_server, "_chosen_folder", None)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    assert mcp_server._document_folder() == tmp_path
    assert not mcp_server._needs_folder()


def test_codex_gets_skill_names_instead_of_slash_commands(codex):
    folder = codex / "doc"
    folder.mkdir()
    mcp_server.usar_carpeta(str(folder))
    assert "/theaiwriter:" not in json.dumps(mcp_server.estado_documento(), ensure_ascii=False)
    assert mcp_server._for_codex({"a": ["Siguiente: /theaiwriter:nuevo"]}) == {"a": ["Siguiente: theaiwriter:nuevo"]}


def test_codex_skills_match_the_commands():
    import importlib.util
    from pathlib import Path

    script = Path(__file__).resolve().parent.parent / "scripts" / "generar_skills_codex.py"
    spec = importlib.util.spec_from_file_location("generar_skills_codex", script)
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    files = generator.expected()
    stale = [p.parent.name for p, text in files.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
    extra = [p.parent.name for p in generator.SKILLS.glob("*/SKILL.md") if p not in files]
    assert not stale and not extra, "Ejecuta python scripts/generar_skills_codex.py"


def test_codex_permissions_name_real_tools():
    from pathlib import Path

    config = json.loads((Path(__file__).resolve().parent.parent / "codex" / "mcp.json").read_text())
    for name in config["mcpServers"]["theaiwriter"]["tools"]:
        assert callable(getattr(mcp_server, name, None)), name


def test_both_plugin_manifests_share_the_version():
    from pathlib import Path

    from ai_writer import __version__

    root = Path(__file__).resolve().parent.parent
    for manifest in (".claude-plugin/plugin.json", ".codex-plugin/plugin.json"):
        assert json.loads((root / manifest).read_text())["version"] == __version__, manifest


def test_language_names_become_codes():
    from ai_writer.library import Project

    assert Project(tipo="perspectiva", titulo="t", idioma="español").idioma == "es"
    assert Project(tipo="perspectiva", titulo="t", idioma="en-GB").idioma == "en-GB"
    with pytest.raises(ValueError):
        Project(tipo="perspectiva", titulo="t", idioma="lengua inventada")


def _run_launcher(tmp_path, home, path):
    import subprocess
    from pathlib import Path

    script = Path(__file__).resolve().parent.parent / "scripts" / "uv.sh"
    env = {"HOME": str(home), "PATH": path}
    return subprocess.run(["/bin/sh", str(script), "--version"], env=env, cwd=tmp_path,
                          capture_output=True, text=True, check=False)


def test_launcher_finds_uv_outside_the_app_path(tmp_path):
    home = tmp_path / "home"
    (home / ".local/bin").mkdir(parents=True)
    fake = home / ".local/bin/uv"
    fake.write_text('#!/bin/sh\necho "uv falso $* $UV_PYTHON_PREFERENCE"\n')
    fake.chmod(0o755)
    result = _run_launcher(tmp_path, home, "/usr/bin:/bin")
    assert result.returncode == 0 and result.stdout.strip() == "uv falso --version only-managed"


def test_launcher_explains_a_missing_uv(tmp_path):
    result = _run_launcher(tmp_path, tmp_path / "vacio", "/nonexistent")
    assert result.returncode == 127 and "no encuentro uv" in result.stderr


def test_hooks_and_codex_server_start_through_the_launcher():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    hooks = json.loads((root / "hooks" / "hooks.json").read_text())["hooks"]
    commands = [hook["command"] for groups in hooks.values() for group in groups
                for hook in group["hooks"]]
    assert commands and all(c.startswith('sh "${CLAUDE_PLUGIN_ROOT}/scripts/uv.sh" run')
                            for c in commands)
    server = json.loads((root / "codex" / "mcp.json").read_text())["mcpServers"]["theaiwriter"]
    assert server["command"] == "sh" and server["args"][:2] == ["scripts/uv.sh", "run"]
    claude = json.loads((root / ".claude-plugin" / "plugin.json").read_text())
    assert claude["mcpServers"]["theaiwriter"]["env"]["UV_PYTHON_PREFERENCE"] == "only-managed"
