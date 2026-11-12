"""Modelo común de /diagram-it: tipos de caja y flecha, validación y formatos."""
from __future__ import annotations

import copy
import re
import sys
from collections import defaultdict

TIPOS_CAJA = {
    "disparador", "orquestador", "skill", "subagente", "script", "herramienta",
    "mcp", "hook", "dato", "persona", "compuerta", "servicio_externo",
    "paso",  # un paso en el que decide Claude dentro de la sesión principal
}
TIPOS_FLECHA = {"invoca", "delega", "en_paralelo", "lee", "escribe", "devuelve", "bucle", "condicion"}
CERTEZAS = {"explicito", "deducido"}
AGENTES = {"orquestador", "paso", "skill", "subagente"}  # las cajas moradas, las que llevan número
NUMERO_DELANTE = re.compile(r"^\s*\d+(\s*[-–]\s*\d+)?\s*·")


def _revisar_certeza(errores: list[str], quien: str, elemento: dict) -> None:
    if elemento.get("certeza") not in CERTEZAS:
        errores.append(f"{quien}: certeza debe ser explicito o deducido")
    elif elemento["certeza"] == "explicito" and not elemento.get("evidencia"):
        errores.append(f"{quien}: explicito sin evidencia")


def _lista(errores: list[str], modelo: dict, clave: str) -> list:
    """modelo[clave] como lista; si no lo es, deja el error y devuelve una lista vacía."""
    valor = modelo.get(clave, [])
    if not isinstance(valor, list):
        errores.append(f"{clave} debe ser una lista")
        return []
    return valor


def _validar_contradiccion(errores: list[str], n: int, c, ids: set[str]) -> None:
    quien = f"contradiccion {n}"
    if not isinstance(c, dict):
        errores.append(f"{quien}: debe ser un objeto")
        return
    if not isinstance(c.get("detalle"), str) or not c["detalle"].strip():
        errores.append(f"{quien}: falta detalle")
    for lado in ("diseno", "ejecucion"):
        if not isinstance(c.get(lado), list):
            errores.append(f"{quien}: {lado} debe ser una lista")
    if c.get("caja") is not None and c["caja"] not in ids:
        errores.append(f"{quien}: caja {c['caja']!r} no existe")


def validar(modelo: dict) -> list[str]:
    """Errores del modelo común; lista vacía si es válido. Los datos mal formados dan mensajes, no excepciones."""
    if not isinstance(modelo, dict):
        return ["el modelo debe ser un objeto"]
    errores: list[str] = []
    ids: set[str] = set()
    for n, caja in enumerate(_lista(errores, modelo, "cajas")):
        if not isinstance(caja, dict):
            errores.append(f"caja {n}: debe ser un objeto")
            continue
        cid = caja.get("id")
        if not cid:
            errores.append(f"caja {n}: falta id")
            continue
        if not isinstance(cid, str):
            errores.append(f"caja {n}: id debe ser texto")
            continue
        if cid in ids:
            errores.append(f"caja {cid}: id repetido")
        ids.add(cid)
        if caja.get("tipo") not in TIPOS_CAJA:
            errores.append(f"caja {cid}: tipo desconocido {caja.get('tipo')!r}")
        _revisar_certeza(errores, f"caja {cid}", caja)
        if isinstance(caja.get("nombre"), str) and NUMERO_DELANTE.match(caja["nombre"]):
            errores.append(f"caja {cid}: el número lo pone nota.py; la etapa del propio sistema va en el subtítulo")
    for n, flecha in enumerate(_lista(errores, modelo, "flechas")):
        if not isinstance(flecha, dict):
            errores.append(f"flecha {n}: debe ser un objeto")
            continue
        for extremo in ("origen", "destino"):
            if not isinstance(flecha.get(extremo), str):
                errores.append(f"flecha {n}: {extremo} debe ser texto")
            elif flecha[extremo] not in ids:
                errores.append(f"flecha {n}: {extremo} {flecha[extremo]!r} no existe")
        if flecha.get("tipo") not in TIPOS_FLECHA:
            errores.append(f"flecha {n}: tipo desconocido {flecha.get('tipo')!r}")
        _revisar_certeza(errores, f"flecha {n}", flecha)
    for n, c in enumerate(_lista(errores, modelo, "contradicciones")):
        _validar_contradiccion(errores, n, c, ids)
    return errores


def capas(cajas: list[dict], flechas: list[dict]) -> dict[str, int]:
    """Fila de cada caja: el camino más largo desde una caja sin entradas. Ni los bucles ni los devuelve cuentan."""
    ids = {c["id"] for c in cajas}
    entrantes = defaultdict(list)
    for f in flechas:
        if f.get("tipo") not in ("bucle", "devuelve"):
            entrantes[f["destino"]].append(f["origen"])
    fila: dict[str, int] = {}

    def calcular(i: str, camino: frozenset) -> int:
        if i in fila:
            return fila[i]
        previas = [calcular(o, camino | {i}) + 1 for o in entrantes[i] if o in ids and o not in camino]
        fila[i] = max(previas, default=0)
        return fila[i]

    for c in cajas:
        calcular(c["id"], frozenset())
    return fila


def numerar(modelo: dict) -> dict:
    """Copia del modelo con «numero» en cada agente (orquestador, paso, skill, subagente), en orden de ejecución:
    por fila y, dentro de la fila, en el orden del modelo. Se numera el modelo entero, así cada agente
    lleva el mismo número en todas las vistas, en el Canvas y en las tablas."""
    resultado = copy.deepcopy(modelo)
    fila = capas(resultado["cajas"], resultado.get("flechas", []))
    agentes = [(fila[c["id"]], n, c) for n, c in enumerate(resultado["cajas"]) if c["tipo"] in AGENTES]
    for c in resultado["cajas"]:
        c.pop("numero", None)
    for numero, (_, _, caja) in enumerate(sorted(agentes, key=lambda t: t[:2]), start=1):
        caja["numero"] = numero
    return resultado


def nombre_modelo(modelo: str | None) -> str:
    """'claude-sonnet-5' -> 'Sonnet 5'; 'claude-opus-5-5' -> 'Opus 5.5'; vacío o inherit -> 'hereda'."""
    if not modelo or modelo.lower() in ("inherit", "hereda"):
        return "hereda"
    partes = [p for p in modelo.lower().split("-") if p != "claude" and not re.fullmatch(r"\d{8}", p)]
    if not partes:
        return modelo
    version = ".".join(p for p in partes[1:] if p.isdigit())
    return f"{partes[0].capitalize()} {version}".strip()


def familia_modelo(modelo: str | None) -> str | None:
    nombre = nombre_modelo(modelo)
    return None if nombre == "hereda" else nombre.split(" ")[0].lower()


def mismo_modelo(declarado: str | None, real: str | None, principal: str | None = None) -> bool:
    """Compara por familia (sonnet, opus, haiku). Sin dato real no hay diferencia que marcar."""
    if not real:
        return True
    esperado = principal if nombre_modelo(declarado) == "hereda" else declarado
    if not esperado:
        return True
    return familia_modelo(esperado) == familia_modelo(real)


def formatear_tokens(n: int | None) -> str:
    if n is None:
        return "no consta"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f} M".replace(".", ",")
    if n >= 1_000:
        return f"{round(n / 1_000)} k"
    return str(n)


def formatear_duracion(segundos: float | None) -> str:
    if segundos is None:
        return "no consta"
    if segundos < 60:
        return f"{round(segundos)} s"
    if segundos < 7200:
        return f"{round(segundos / 60)} min"
    horas, minutos = divmod(round(segundos / 60), 60)
    return f"{horas} h {minutos} min"


def entrada_total(tokens: dict | None) -> int | None:
    """Tokens de entrada que vio el modelo: los nuevos más los de caché."""
    if not tokens:
        return None
    return tokens.get("entrada", 0) + tokens.get("cache_lectura", 0) + tokens.get("cache_creacion", 0)


def salida_utf8() -> None:
    """La consola de Windows no siempre es UTF-8; así los acentos salen bien."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
