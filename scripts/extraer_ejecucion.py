"""Lee una sesión de Claude Code (.jsonl y su carpeta subagents/) y saca la traza de ejecución."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from modelo import salida_utf8

URL = re.compile(r"https?://[^\s\"'<>\\)\]]+")
DOMINIO = re.compile(r"^(localhost|[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(:\d+)?$")
SOLO_ESCRIBEN = {"Write", "Edit", "MultiEdit", "NotebookEdit", "TodoWrite"}
INSTRUCCIONES = {"Agent", "Task", "Skill"}  # sus entradas son instrucciones, no accesos
TOKENS_VACIOS = {"entrada": 0, "salida": 0, "cache_lectura": 0, "cache_creacion": 0}


def _leer(ruta: Path):
    with open(ruta, encoding="utf-8", errors="replace") as fichero:
        for linea in fichero:
            try:
                yield json.loads(linea)
            except json.JSONDecodeError:
                continue


def _dentro(ts: str | None, desde: str | None, hasta: str | None) -> bool:
    return ts is not None and (desde is None or ts >= desde) and (hasta is None or ts <= hasta)


def _segundos(inicio: str | None, fin: str | None) -> float | None:
    if not inicio or not fin:
        return None
    a = datetime.fromisoformat(inicio.replace("Z", "+00:00"))
    b = datetime.fromisoformat(fin.replace("Z", "+00:00"))
    return (b - a).total_seconds()


def _cierre_por_hueco(ruta: Path, desde: str, hueco_min: int) -> str | None:
    """Último timestamp antes del primer salto de más de hueco_min minutos, a partir de desde.
    None si no hay salto: la ventana llega hasta el final."""
    anterior = None
    for d in _leer(ruta):
        ts = d.get("timestamp")
        if ts is None or ts < desde:
            continue
        if anterior is not None and _segundos(anterior, ts) > hueco_min * 60:
            return anterior
        anterior = ts
    return None


def _inicio_ultimo_tramo(ruta: Path, hueco_min: int) -> str | None:
    """Timestamp que sigue al último salto de más de hueco_min minutos entre registros.
    None si no hay ningún salto: la sesión entera es un solo tramo."""
    anterior = inicio = None
    for d in _leer(ruta):
        ts = d.get("timestamp")
        if ts is None:
            continue
        if anterior is not None and _segundos(anterior, ts) > hueco_min * 60:
            inicio = ts
        anterior = ts
    return inicio


def dominios(texto: str) -> set[str]:
    """Dominios de las URL de un texto. Se ignoran las URL mal formadas y lo que no parece un dominio."""
    salida = set()
    for url in URL.findall(texto):
        try:
            dominio = urlparse(url).netloc
        except ValueError:
            continue
        if DOMINIO.match(dominio):
            salida.add(dominio)
    return salida


def _procesar(registros, desde: str | None = None, hasta: str | None = None) -> dict:
    modelos, esfuerzos, herramientas, accesos = Counter(), Counter(), Counter(), Counter()
    tokens = dict(TOKENS_VACIOS)
    inicio = fin = None
    errores = preguntas = 0
    llamadas_agente, llamadas_skill, ids = [], [], []
    vistos = set()
    por_mensaje = {}
    for d in registros:
        ts = d.get("timestamp")
        if not _dentro(ts, desde, hasta):
            continue
        inicio = inicio or ts
        fin = ts
        mensaje = d.get("message") or {}
        contenido = mensaje.get("content")
        if d.get("type") == "assistant":
            # Claude Code escribe una línea por bloque de contenido, con el mismo message.id y usage:
            # modelo, esfuerzo y tokens se cuentan solo la primera vez que aparece cada mensaje.
            mid = mensaje.get("id")
            repetido = mid is not None and mid in vistos
            if mid is not None:
                vistos.add(mid)
            if not repetido:
                modelo = mensaje.get("model")
                if modelo and not modelo.startswith("<"):
                    modelos[modelo] += 1
                    if d.get("effort"):
                        esfuerzos[d["effort"]] += 1
            # Las líneas de un mismo message.id repiten el usage, o lo traen creciente:
            # por mensaje se cuenta el máximo de cada campo. Sin message.id, se suma directo.
            uso = mensaje.get("usage") or {}
            campos = {
                "entrada": uso.get("input_tokens") or 0,
                "salida": uso.get("output_tokens") or 0,
                "cache_lectura": uso.get("cache_read_input_tokens") or 0,
                "cache_creacion": uso.get("cache_creation_input_tokens") or 0,
            }
            if mid is None:
                for campo, valor in campos.items():
                    tokens[campo] += valor
            else:
                acum = por_mensaje.setdefault(mid, dict(TOKENS_VACIOS))
                for campo, valor in campos.items():
                    acum[campo] = max(acum[campo], valor)
            for bloque in contenido if isinstance(contenido, list) else []:
                if not isinstance(bloque, dict) or bloque.get("type") != "tool_use":
                    continue
                nombre = bloque.get("name", "?")
                entrada = bloque.get("input") or {}
                herramientas[nombre] += 1
                ids.append(bloque.get("id"))
                if nombre == "AskUserQuestion":
                    preguntas += 1
                if nombre in ("Agent", "Task"):
                    llamadas_agente.append({
                        "tool_use_id": bloque.get("id"),
                        "tipo": entrada.get("subagent_type", "general-purpose"),
                        "descripcion": entrada.get("description", ""),
                        "ts": ts,
                    })
                if nombre == "Skill":
                    llamadas_skill.append({
                        "skill": entrada.get("skill"),
                        "args": str(entrada.get("args", ""))[:200],
                        "ts": ts,
                        "tool_use_id": bloque.get("id"),
                    })
                if nombre in SOLO_ESCRIBEN or nombre in INSTRUCCIONES:
                    continue
                for dominio in dominios(json.dumps(entrada, ensure_ascii=False)):
                    accesos[(nombre, dominio)] += 1
        elif d.get("type") == "user" and isinstance(contenido, list):
            for bloque in contenido:
                if isinstance(bloque, dict) and bloque.get("type") == "tool_result" and bloque.get("is_error"):
                    errores += 1
    for acum in por_mensaje.values():
        for campo, valor in acum.items():
            tokens[campo] += valor
    return {
        "modelo": modelos.most_common(1)[0][0] if modelos else None,
        "esfuerzo": esfuerzos.most_common(1)[0][0] if esfuerzos else None,
        "inicio": inicio,
        "fin": fin,
        "duracion_s": _segundos(inicio, fin),
        "tokens": tokens,
        "herramientas": dict(herramientas.most_common()),
        "accesos": [{"herramienta": h, "dominio": dom, "veces": n} for (h, dom), n in accesos.most_common()],
        "errores": errores,
        "preguntas": preguntas,
        "llamadas_agente": llamadas_agente,
        "llamadas_skill": llamadas_skill,
        "_ids": ids,
    }


def _subagentes(ruta: Path) -> list[dict]:
    carpeta = ruta.with_suffix("") / "subagents"
    if not carpeta.is_dir():
        return []
    salida = []
    for meta_ruta in sorted(carpeta.glob("agent-*.meta.json")):
        agent_id = meta_ruta.name[len("agent-"):-len(".meta.json")]
        try:
            meta = json.loads(meta_ruta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            meta = {}
        jsonl = carpeta / f"agent-{agent_id}.jsonl"
        resumen = _procesar(_leer(jsonl)) if jsonl.exists() else _procesar([])
        salida.append({
            "agent_id": agent_id,
            "tipo": meta.get("agentType"),
            "descripcion": meta.get("description", ""),
            "tool_use_id": meta.get("toolUseId"),
            "profundidad": meta.get("spawnDepth"),
            **resumen,
        })
    return salida


def extraer_ejecucion(ruta, desde: str | None = None, hasta: str | None = None, hueco_min: int = 120,
                      entera: bool = False) -> dict:
    """Traza de una sesión. Con desde/hasta (ISO) solo cuenta lo lanzado dentro de esa ventana.
    Con desde y sin hasta, la ventana se cierra en la primera pausa de más de hueco_min minutos.
    Sin desde ni hasta, toma el último tramo continuo de la sesión (salvo entera=True)."""
    ruta = Path(ruta)
    hasta_efectivo = desde_efectivo = None
    if desde and not hasta:
        hasta_efectivo = _cierre_por_hueco(ruta, desde, hueco_min)
    elif not desde and not hasta and not entera:
        desde_efectivo = _inicio_ultimo_tramo(ruta, hueco_min)
    principal = _procesar(_leer(ruta), desde or desde_efectivo, hasta or hasta_efectivo)
    skills = principal.pop("llamadas_skill")
    dueno = {i: "principal" for i in principal.pop("_ids")}
    pendientes = {a["agent_id"]: a for a in _subagentes(ruta)}
    incluidos = []
    cambiado = True
    while cambiado:
        cambiado = False
        for agent_id, agente in list(pendientes.items()):
            padre = dueno.get(agente["tool_use_id"])
            if padre is None:
                continue
            agente["padre"] = padre
            for i in agente.pop("_ids"):
                dueno[i] = agent_id
            incluidos.append(pendientes.pop(agent_id))
            cambiado = True
    return {
        "sesion": ruta.stem,
        "ruta": str(ruta),
        "desde": desde,
        "hasta": hasta,
        "desde_efectivo": desde_efectivo,
        "hasta_efectivo": hasta_efectivo,
        "principal": principal,
        "skills": skills,
        "subagentes": incluidos,
        "fuera_de_ventana": len(pendientes),
    }


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Traza de ejecución de una sesión de Claude Code")
    p.add_argument("sesion", help="ruta al .jsonl de la sesión")
    p.add_argument("--desde", help="ISO en UTC, p. ej. 2026-11-11T08:00:00Z")
    p.add_argument("--hasta", help="ISO")
    p.add_argument("--hueco", type=int, default=120,
                   help="minutos de pausa que cierran la ventana si hay --desde y no --hasta, "
                        "o que separan tramos si no hay ni --desde ni --hasta (120)")
    p.add_argument("--entera", action="store_true",
                   help="sin --desde ni --hasta, toma la sesión entera en vez del último tramo continuo")
    p.add_argument("-o", "--salida", help="fichero JSON de salida; sin él, a la pantalla")
    a = p.parse_args(argv)
    salida_utf8()
    texto = json.dumps(extraer_ejecucion(a.sesion, a.desde, a.hasta, a.hueco, a.entera), ensure_ascii=False, indent=2)
    if a.salida:
        Path(a.salida).write_text(texto, encoding="utf-8")
        print(a.salida)
    else:
        print(texto)


if __name__ == "__main__":
    main()
