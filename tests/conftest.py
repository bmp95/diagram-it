import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def escribir_jsonl(ruta: Path, registros: list[dict]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in registros) + "\n", encoding="utf-8")


def _asistente(ts, modelo, contenido, uso=None, esfuerzo="high"):
    return {"type": "assistant", "timestamp": ts, "effort": esfuerzo,
            "message": {"model": modelo, "usage": uso or {}, "content": contenido}}


def _uso_herramienta(id_, nombre, entrada):
    return {"type": "tool_use", "id": id_, "name": nombre, "input": entrada}


@pytest.fixture
def sesion_min(tmp_path) -> Path:
    """Opus invoca la skill demo, lanza el subagente revisor (Haiku) y lee una web con curl y con Chrome."""
    sesion = tmp_path / "proyectos" / "G--demo" / "s1.jsonl"
    escribir_jsonl(sesion, [
        {"type": "user", "timestamp": "2026-11-11T08:00:00.000Z",
         "message": {"role": "user", "content": "<command-name>/demo</command-name>"}},
        _asistente("2026-11-11T08:00:05.000Z", "claude-opus-5",
                   [_uso_herramienta("toolu_S", "Skill", {"skill": "demo", "args": "x"})],
                   {"input_tokens": 10, "output_tokens": 20, "cache_read_input_tokens": 1000,
                    "cache_creation_input_tokens": 100}),
        _asistente("2026-11-11T08:01:00.000Z", "claude-opus-5", [
            _uso_herramienta("toolu_A", "Agent", {"subagent_type": "revisor", "description": "Revisar", "prompt": "..."}),
            _uso_herramienta("toolu_B", "Bash", {"command": "curl -s https://docs.example.com/guia/1"}),
            _uso_herramienta("toolu_C", "mcp__claude-in-chrome__navigate", {"url": "https://docs.example.com/guia/2"}),
        ], {"input_tokens": 5, "output_tokens": 5}),
        {"type": "user", "timestamp": "2026-11-11T08:01:01.000Z",
         "message": {"role": "user", "content": [
             {"type": "tool_result", "tool_use_id": "toolu_B", "is_error": True, "content": "fallo"}]}},
        _asistente("2026-11-11T09:00:00.000Z", "<synthetic>", [], esfuerzo=None),
    ])
    sub = sesion.with_suffix("") / "subagents"
    sub.mkdir(parents=True)
    (sub / "agent-x1.meta.json").write_text(json.dumps(
        {"agentType": "revisor", "description": "Revisar", "toolUseId": "toolu_A", "spawnDepth": 1}), encoding="utf-8")
    escribir_jsonl(sub / "agent-x1.jsonl", [
        {"type": "user", "isSidechain": True, "agentId": "x1", "timestamp": "2026-11-11T08:01:02.000Z",
         "message": {"role": "user", "content": "..."}},
        _asistente("2026-11-11T08:11:02.000Z", "claude-haiku-5-5",
                   [_uso_herramienta("toolu_R", "Read", {"file_path": "a.md"})],
                   {"input_tokens": 300, "output_tokens": 40}, esfuerzo="low"),
    ])
    return sesion


def _escribir(raiz: Path, relativa: str, texto: str) -> None:
    ruta = raiz / relativa
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


SKILL_DEMO = """---
name: demo
description: "Demo de prueba"
---
# Demo
Paso 1: ejecuta scripts/limpiar.py
Paso 2: lanza el subagente revisor en paralelo
Paso 3: si sale bien, llama a /otra
Lee referencias/guia.md antes.
"""


@pytest.fixture
def proyecto_min(tmp_path) -> Path:
    raiz = tmp_path / "proyecto"
    _escribir(raiz, "CLAUDE.md", "Usa la skill /demo para todo.\n")
    _escribir(raiz, "AGENTS.md", "Instrucciones para otras IA.\n")
    _escribir(raiz, ".mcp.json", json.dumps({"mcpServers": {"gmail": {"command": "x"}}}))
    _escribir(raiz, ".claude/settings.json", json.dumps({"hooks": {"PostToolUse": [
        {"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "python", "args": ["check.py"]}]}]}}))
    _escribir(raiz, ".claude/agents/revisor.md",
              "---\nname: revisor\ndescription: Revisa\nmodel: haiku\ntools: Read, Grep\n---\nCuerpo\n")
    _escribir(raiz, ".claude/skills/demo/SKILL.md", SKILL_DEMO)
    _escribir(raiz, ".claude/skills/demo/scripts/limpiar.py", "")
    _escribir(raiz, ".claude/skills/otra/SKILL.md", "---\nname: otra\ndescription: Otra\n---\n")
    return raiz
