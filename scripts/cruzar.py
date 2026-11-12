"""Pega la ejecución a cada caja del diseño y saca las diferencias mecánicas entre ambos."""
from __future__ import annotations

import copy
import statistics
from collections import Counter, defaultdict

from modelo import formatear_duracion, mismo_modelo, nombre_modelo

CLAVES_TOKENS = ("entrada", "salida", "cache_lectura", "cache_creacion")


def coincide(nombre_diseno: str | None, nombre_traza: str | None) -> bool:
    """'seo-technical' coincide con 'claude-seo:seo-technical' y al revés."""
    if not nombre_diseno or not nombre_traza:
        return False
    a, b = nombre_diseno.lower(), nombre_traza.lower()
    return a == b or b.endswith(":" + a) or a.endswith(":" + b)


def _agregar(corridas: list[dict]) -> dict:
    modelos = Counter(a["modelo"] for a in corridas if a.get("modelo"))
    esfuerzos = Counter(a["esfuerzo"] for a in corridas if a.get("esfuerzo"))
    duraciones = [a["duracion_s"] for a in corridas if a.get("duracion_s") is not None]
    return {
        "veces": len(corridas),
        "modelo": modelos.most_common(1)[0][0] if modelos else None,
        "esfuerzo": esfuerzos.most_common(1)[0][0] if esfuerzos else None,
        "tokens": {k: sum((a.get("tokens") or {}).get(k, 0) for a in corridas) for k in CLAVES_TOKENS},
        "duracion_s": max(duraciones) if duraciones else None,
        "errores": sum(a.get("errores", 0) for a in corridas),
    }


def anotar(modelo: dict, traza: dict | None) -> dict:
    """Copia del modelo con «ejecucion» en cada caja de orquestador, skill o subagente que corrió.
    Con sesión, una skill que no se invocó lleva {"veces": 0}, para poder marcarla."""
    resultado = copy.deepcopy(modelo)
    if not traza:
        return resultado
    principal = traza.get("principal") or {}
    hay_orquestador = False
    for caja in resultado["cajas"]:
        if caja["tipo"] == "subagente":
            corridas = [a for a in traza.get("subagentes", []) if coincide(caja["nombre"], a.get("tipo"))]
            if corridas:
                caja["ejecucion"] = _agregar(corridas)
        elif caja["tipo"] == "skill":
            veces = sum(1 for s in traza.get("skills", []) if coincide(caja["nombre"], s.get("skill")))
            caja["ejecucion"] = {"veces": veces, "modelo": principal.get("modelo"),
                                 "esfuerzo": principal.get("esfuerzo")} if veces else {"veces": 0}
        elif caja["tipo"] == "orquestador" and not hay_orquestador:
            hay_orquestador = True  # solo el primero es la sesión principal
            if not principal.get("modelo"):
                continue
            caja["ejecucion"] = {"veces": 1, "modelo": principal.get("modelo"), "esfuerzo": principal.get("esfuerzo"),
                                 "tokens": principal.get("tokens"), "duracion_s": principal.get("duracion_s"),
                                 "errores": principal.get("errores", 0)}
    return resultado


def caja_de(modelo: dict, nombre: str | None) -> str | None:
    for caja in modelo["cajas"]:
        if caja["tipo"] in ("subagente", "skill", "orquestador") and coincide(caja["nombre"], nombre):
            return caja["id"]
    return None


def _lentos(modelo: dict, traza: dict, factor: float = 3.0) -> list[dict]:
    por_padre = defaultdict(list)
    for a in traza.get("subagentes", []):
        if a.get("duracion_s"):
            por_padre[a.get("padre")].append(a)
    salida = []
    for hermanos in por_padre.values():
        if len(hermanos) < 3:
            continue
        mediana = statistics.median(a["duracion_s"] for a in hermanos)
        for a in hermanos:
            if a["duracion_s"] > factor * mediana:
                salida.append({
                    "tipo": "lento", "caja": caja_de(modelo, a.get("tipo")),
                    "detalle": f"{a.get('tipo')} tardó {formatear_duracion(a['duracion_s'])}; "
                               f"la mediana de los lanzados con él es {formatear_duracion(mediana)}",
                    "diseno": [], "ejecucion": [f"subagente {a['agent_id']}"],
                })
    return salida


def diferencias(modelo: dict, traza: dict | None) -> list[dict]:
    """Diferencias mecánicas, más las contradicciones que Claude haya escrito en el modelo."""
    salida = [{**c, "tipo": "contradiccion"} for c in modelo.get("contradicciones", [])]
    if not traza:
        return salida
    principal = traza.get("principal") or {}
    subagentes = traza.get("subagentes", [])
    for caja in modelo["cajas"]:
        if caja["tipo"] != "subagente":
            continue
        corridas = [a for a in subagentes if coincide(caja["nombre"], a.get("tipo"))]
        if not corridas and not caja.get("condicion"):
            salida.append({"tipo": "no_ejecutado", "caja": caja["id"],
                           "detalle": f"{caja['nombre']} está en el diseño sin condición y no se lanzó",
                           "diseno": caja.get("evidencia", []), "ejecucion": [f"sesión {traza.get('sesion')}"]})
        distinta = next((a for a in corridas if not mismo_modelo(caja.get("modelo_declarado"), a.get("modelo"),
                                                                 principal.get("modelo"))), None)
        if distinta:
            salida.append({"tipo": "modelo_distinto", "caja": caja["id"],
                           "detalle": f"{caja['nombre']}: declara {nombre_modelo(caja.get('modelo_declarado'))} "
                                      f"y usó {nombre_modelo(distinta.get('modelo'))}",
                           "diseno": caja.get("evidencia", []), "ejecucion": [f"subagente {distinta['agent_id']}"]})
    for a in subagentes:
        if caja_de(modelo, a.get("tipo")) is None:
            salida.append({"tipo": "no_disenado", "caja": None,
                           "detalle": f"se lanzó el subagente {a.get('tipo')} y no está en el diseño",
                           "diseno": [], "ejecucion": [f"subagente {a['agent_id']}"]})
    ajenas = defaultdict(list)
    for s in traza.get("skills", []):
        if caja_de(modelo, s.get("skill")) is None:
            ajenas[s.get("skill")].append(s)
    for nombre, llamadas in ajenas.items():
        veces = f" (×{len(llamadas)})" if len(llamadas) > 1 else ""
        salida.append({"tipo": "no_disenado", "caja": None,
                       "detalle": f"se invocó la skill {nombre} y no está en el diseño{veces}",
                       "diseno": [], "ejecucion": [f"llamada {s.get('ts')}" for s in llamadas]})
    salida.extend(_lentos(modelo, traza))
    return salida
