"""Diseño en bruto: skills, agentes, hooks, MCP, ficheros de memoria y menciones con su línea."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from localizar import CLAUDE_HOME, localizar
from modelo import salida_utf8

FICHEROS_MEMORIA = ["CLAUDE.md", "AGENTS.md", "GEMINI.md", "CODEX.md", "KIMI.md", "QWEN.md", "GROK.md", ".cursorrules"]
CITA = re.compile(r"(?<![\w/.-])((?:referencias|references|scripts|config|estado|pasada|templates|modes)/[\w./-]*\w)")
COMANDO = re.compile(r"(?<![\w/.])/([a-z][\w-]+)(?![\w/-])")
SKILL_CON_PLUGIN = re.compile(r"`([a-z][\w-]*:[a-z][\w-]+)`")


def leer_cabecera(texto: str) -> tuple[dict, int]:
    """Campos de una cabecera YAML sencilla (clave: valor) y la línea (desde 1) donde empieza el cuerpo."""
    lineas = texto.splitlines()
    if not lineas or lineas[0].strip() != "---":
        return {}, 1
    campos: dict[str, str] = {}
    clave = None
    for n, linea in enumerate(lineas[1:], start=2):
        if linea.strip() == "---":
            return campos, n + 1
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", linea)
        if m:
            clave, valor = m.group(1), m.group(2).strip()
            if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
                valor = valor[1:-1]
            campos[clave] = valor
        elif clave and linea[:1] in (" ", "\t"):
            campos[clave] = f"{campos[clave]} {linea.strip()}".strip()
    return campos, len(lineas) + 1


def _lista(valor: str | None) -> list[str]:
    if not valor:
        return []
    return [t for t in (p.strip(" -[]'\"") for p in re.split(r",|\s+-\s+", valor)) if t]


def _leer(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8", errors="replace")


def _componente(ruta: Path, ambito: str) -> dict:
    campos, _ = leer_cabecera(_leer(ruta))
    nombre = campos.get("name") or (ruta.parent.name if ruta.name == "SKILL.md" else ruta.stem)
    return {
        "nombre": nombre,
        "descripcion": campos.get("description", ""),
        "modelo": campos.get("model"),
        "herramientas": _lista(campos.get("tools") or campos.get("allowed-tools")),
        "fichero": str(ruta),
        "ambito": ambito,
    }


def _agentes(carpeta: Path, ambito: str) -> list[dict]:
    return [_componente(p, ambito) for p in sorted(carpeta.glob("*.md"))]


def _memoria(raiz: Path) -> list[str]:
    return [str(raiz / f) for f in FICHEROS_MEMORIA if (raiz / f).exists()]


def _hooks(ruta: Path) -> list[dict]:
    try:
        datos = json.loads(_leer(ruta))
    except (OSError, json.JSONDecodeError):
        return []
    salida = []
    for evento, grupos in (datos.get("hooks") or {}).items():
        for grupo in grupos or []:
            for hook in grupo.get("hooks", []):
                comando = " ".join([hook.get("command", "")] + [str(a) for a in hook.get("args", [])]).strip()
                salida.append({"evento": evento, "matcher": grupo.get("matcher", ""), "comando": comando,
                               "fichero": str(ruta)})
    return salida


def _mcp(ruta: Path) -> list[dict]:
    try:
        datos = json.loads(_leer(ruta))
    except (OSError, json.JSONDecodeError):
        return []
    return [{"nombre": n, "fichero": str(ruta)} for n in (datos.get("mcpServers") or {})]


def _proyecto_de(ruta: Path) -> Path | None:
    """Carpeta .claude más cercana hacia arriba."""
    for padre in [ruta, *ruta.parents]:
        if padre.name == ".claude":
            return padre
    return None


def _leer_proyecto(d: dict, raiz: Path) -> None:
    dot = raiz / ".claude"
    d["skills"] += [_componente(p, "proyecto") for p in sorted((dot / "skills").glob("*/SKILL.md"))]
    d["agentes"] += _agentes(dot / "agents", "proyecto")
    for nombre in ("settings.json", "settings.local.json"):
        d["hooks"] += _hooks(dot / nombre)
    d["mcp"] += _mcp(raiz / ".mcp.json")
    d["memoria"] += _memoria(raiz)


def _leer_plugin(d: dict, raiz: Path, con_skills: bool, con_memoria: bool) -> None:
    if con_skills:
        d["skills"] += [_componente(p, "plugin") for p in sorted((raiz / "skills").glob("*/SKILL.md"))]
    d["agentes"] += _agentes(raiz / "agents", "plugin")
    d["hooks"] += _hooks(raiz / "hooks" / "hooks.json")
    d["mcp"] += _mcp(raiz / ".mcp.json") + _mcp(raiz / ".claude-plugin" / "plugin.json")
    if con_memoria:
        d["memoria"] += _memoria(raiz)


def _menciones(ruta: Path, agentes: set[str], skills: set[str], propio: str, raiz: Path) -> tuple[list[dict], list[dict]]:
    menciones, citas, vistas = [], [], set()

    def anadir(texto: str, tipo: str, n: int) -> None:
        if texto != propio and (texto, n) not in vistas:
            vistas.add((texto, n))
            menciones.append({"texto": texto, "tipo": tipo, "fichero": str(ruta), "linea": n})

    for n, linea in enumerate(_leer(ruta).splitlines(), start=1):
        for a in sorted(agentes):
            if re.search(rf"(?<![\w-]){re.escape(a)}(?![\w-])", linea):
                anadir(a, "agente", n)
        for s in sorted(skills):
            if re.search(rf"[/:`]{re.escape(s)}(?![\w-])", linea):
                anadir(s, "skill", n)
        for s in SKILL_CON_PLUGIN.findall(linea):
            anadir(s, "skill", n)
        for c in COMANDO.findall(linea):
            anadir(c, "skill", n)
        limpia = linea.replace("\\", "/").replace("./", " ")
        for cita in CITA.findall(limpia):
            citas.append({"ruta": cita, "existe": (ruta.parent / cita).exists() or (raiz / cita).exists(), "fichero": str(ruta), "linea": n})
    return menciones, citas


def _anotar_menciones(d: dict, ruta: Path, claude_home: Path, plugin: Path | None) -> None:
    agentes = {a["nombre"] for a in d["agentes"]}
    carpetas = [claude_home / "skills"] + ([plugin / "skills"] if plugin else [])
    if d["tipo"] == "skill":
        carpetas.append(ruta.parent)
    skills = {p.parent.name for c in carpetas for p in c.glob("*/SKILL.md")} | {s["nombre"] for s in d["skills"]}
    if d["tipo"] == "skill":
        ficheros = [(ruta / "SKILL.md", ruta.name)]
    else:
        ficheros = [(Path(m), "") for m in d["memoria"]]
        ficheros += [(Path(s["fichero"]), s["nombre"]) for s in d["skills"]]
        ficheros += [(Path(a["fichero"]), a["nombre"]) for a in d["agentes"] if a["ambito"] != "usuario"]
    for fichero, propio in ficheros:
        menciones, citas = _menciones(fichero, agentes, skills, propio, Path(d["ruta"]))
        d["menciones"] += menciones
        d["ficheros_citados"] += citas
    # Los agentes de usuario son muchos y casi siempre ajenos: solo se quedan los que alguien menciona.
    mencionados = {m["texto"] for m in d["menciones"] if m["tipo"] == "agente"}
    d["agentes"] = [a for a in d["agentes"] if a["ambito"] != "usuario" or a["nombre"] in mencionados]


def extraer_diseno(localizado: dict, claude_home: Path = CLAUDE_HOME) -> dict:
    tipo, ruta = localizado["tipo"], Path(localizado["ruta"])
    d = {"objetivo": localizado["nombre"], "tipo": tipo, "ruta": str(ruta), "skills": [], "agentes": [],
         "hooks": [], "mcp": [], "memoria": [], "menciones": [], "ficheros_citados": []}
    d["agentes"] += _agentes(claude_home / "agents", "usuario")
    plugin = Path(localizado["plugin_raiz"]) if localizado.get("plugin_raiz") else None
    if tipo == "carpeta":
        _leer_proyecto(d, ruta)
        if (ruta / ".claude-plugin" / "plugin.json").exists():
            plugin = ruta
    if plugin is not None:
        _leer_plugin(d, plugin, con_skills=(tipo != "skill"), con_memoria=(tipo == "plugin"))
    if tipo == "skill":
        d["skills"].append(_componente(ruta / "SKILL.md", "objetivo"))
        dot = _proyecto_de(ruta)
        if dot is not None and dot.resolve() != claude_home.resolve():
            d["agentes"] += _agentes(dot / "agents", "proyecto")
    _anotar_menciones(d, ruta, claude_home, plugin)
    return d


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Diseño en bruto de una skill, un plugin o un proyecto")
    p.add_argument("objetivo")
    p.add_argument("-o", "--salida")
    a = p.parse_args(argv)
    salida_utf8()
    try:
        localizado = localizar(a.objetivo)
    except FileNotFoundError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        sys.exit(1)
    texto = json.dumps(extraer_diseno(localizado), ensure_ascii=False, indent=2)
    if a.salida:
        Path(a.salida).write_text(texto, encoding="utf-8")
        print(a.salida)
    else:
        print(texto)


if __name__ == "__main__":
    main()
