"""Dónde vive un objetivo de /diagram-it y en qué sesiones se usó."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

from modelo import salida_utf8

CLAUDE_HOME = Path(os.environ.get("DIAGRAM_IT_CLAUDE_HOME", Path.home() / ".claude"))
COMANDO = re.compile(r"<command-name>/([^<]+)</command-name>")


def raices_por_defecto() -> dict:
    return {
        "skills": [Path.cwd() / ".claude" / "skills", CLAUDE_HOME / "skills"],
        "plugins": CLAUDE_HOME / "plugins" / "cache",
        "proyectos": CLAUDE_HOME / "projects",
    }


def _mas_reciente(rutas: list[Path]) -> Path | None:
    return max(rutas, key=lambda p: p.stat().st_mtime) if rutas else None


def _raiz_plugin(nombre: str, cache: Path) -> Path | None:
    return _mas_reciente([p for p in cache.glob(f"*/{nombre}/*") if (p / ".claude-plugin" / "plugin.json").exists()])


def localizar(objetivo: str, raices: dict | None = None) -> dict:
    r = raices or raices_por_defecto()
    ruta = Path(objetivo)
    if ruta.is_dir():
        ruta = ruta.resolve()
        return {"tipo": "carpeta", "ruta": str(ruta), "nombre": ruta.name, "plugin_raiz": None}
    if ":" in objetivo:
        plugin, skill = objetivo.split(":", 1)
        raiz = _raiz_plugin(plugin, r["plugins"])
        if raiz and (raiz / "skills" / skill / "SKILL.md").exists():
            return {"tipo": "skill", "ruta": str(raiz / "skills" / skill), "nombre": objetivo, "plugin_raiz": str(raiz)}
        raise FileNotFoundError(f"No encuentro la skill {skill!r} en el plugin {plugin!r}")
    for base in r["skills"]:
        if (base / objetivo / "SKILL.md").exists():
            return {"tipo": "skill", "ruta": str(base / objetivo), "nombre": objetivo, "plugin_raiz": None}
    raiz = _raiz_plugin(objetivo, r["plugins"])
    if raiz:
        return {"tipo": "plugin", "ruta": str(raiz), "nombre": objetivo, "plugin_raiz": str(raiz)}
    skill_md = _mas_reciente(list(r["plugins"].glob(f"*/*/*/skills/{objetivo}/SKILL.md")))
    if skill_md:
        raiz = skill_md.parents[2]
        return {"tipo": "skill", "ruta": str(skill_md.parent), "nombre": f"{raiz.parent.name}:{objetivo}",
                "plugin_raiz": str(raiz)}
    raise FileNotFoundError(f"No encuentro {objetivo!r} como carpeta, skill ni plugin")


def carpeta_proyecto(ruta: str) -> str:
    """Nombre de la carpeta de sesiones que Claude Code usa para un proyecto."""
    return re.sub(r"[^A-Za-z0-9-]", "-", ruta)


def _coincide_skill(invocada: str, nombre: str, tipo: str) -> bool:
    if tipo == "plugin":
        return invocada.startswith(nombre + ":")
    return invocada == nombre or invocada.endswith(":" + nombre) or nombre.endswith(":" + invocada)


def _es_invocacion(registro: dict, nombre: str, tipo: str) -> bool:
    contenido = (registro.get("message") or {}).get("content")
    if registro.get("type") == "user":
        textos = [contenido] if isinstance(contenido, str) else [
            b.get("text", "") for b in contenido or [] if isinstance(b, dict) and b.get("type") == "text"]
        return any(_coincide_skill(c, nombre, tipo) for t in textos for c in COMANDO.findall(t))
    for bloque in contenido if isinstance(contenido, list) else []:
        if isinstance(bloque, dict) and bloque.get("type") == "tool_use" and bloque.get("name") == "Skill":
            if _coincide_skill((bloque.get("input") or {}).get("skill", ""), nombre, tipo):
                return True
    return False


def buscar_sesiones(localizado: dict, proyectos: Path, limite: int = 5) -> list[dict]:
    tipo, nombre = localizado["tipo"], localizado["nombre"]
    if tipo == "carpeta":
        carpeta = proyectos / carpeta_proyecto(localizado["ruta"])
        ficheros = sorted(carpeta.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
        return [{"sesion": str(f), "invocaciones": [], "ultima": None} for f in ficheros[:limite]]
    resultados = []
    for fichero in proyectos.glob("*/*.jsonl"):
        invocaciones = []
        with open(fichero, encoding="utf-8", errors="replace") as fh:
            for linea in fh:
                if '"Skill"' not in linea and "<command-name>" not in linea:
                    continue
                try:
                    registro = json.loads(linea)
                except json.JSONDecodeError:
                    continue
                if registro.get("timestamp") and _es_invocacion(registro, nombre, tipo):
                    invocaciones.append(registro["timestamp"])
        if invocaciones:
            resultados.append({"sesion": str(fichero), "invocaciones": invocaciones, "ultima": max(invocaciones)})
    resultados.sort(key=lambda r: r["ultima"], reverse=True)
    return resultados[:limite]


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Dónde vive un objetivo y en qué sesiones se usó")
    p.add_argument("objetivo")
    p.add_argument("--sesiones", type=int, default=5)
    a = p.parse_args(argv)
    salida_utf8()
    raices = raices_por_defecto()
    try:
        localizado = localizar(a.objetivo, raices)
    except FileNotFoundError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        sys.exit(1)
    salida = {**localizado, "sesiones": buscar_sesiones(localizado, raices["proyectos"], a.sesiones)}
    print(json.dumps(salida, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
