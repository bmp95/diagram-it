"""Del modelo común a un diagrama Mermaid, una vista cada vez."""
from __future__ import annotations

import re
from collections import defaultdict

from modelo import TIPOS_CAJA, entrada_total, formatear_duracion, formatear_tokens, nombre_modelo

MAX_CAJAS = 12
VISTAS = {
    "agentes": {"disparador", "persona", "orquestador", "skill", "subagente", "mcp"},
    "flujo": {"disparador", "persona", "orquestador", "skill", "subagente", "script", "herramienta", "compuerta",
              "servicio_externo", "paso"},
    "datos": {"skill", "subagente", "script", "herramienta", "hook", "mcp", "dato", "servicio_externo", "paso"},
    "completa": set(TIPOS_CAJA),  # la que usa el Canvas: el sistema entero
}
CLASE = {
    "orquestador": "claude", "paso": "claude", "skill": "claude", "subagente": "claude",
    "persona": "persona", "servicio_externo": "externo",
    "disparador": "script", "script": "script", "herramienta": "script", "hook": "script",
    "mcp": "script", "dato": "script", "compuerta": "script",
}
CLASSDEF = [
    "classDef script fill:#F1EFE8,stroke:#5F5E5A,color:#2C2C2A",
    "classDef claude fill:#EEEDFE,stroke:#534AB7,color:#26215C",
    "classDef persona fill:#FAECE7,stroke:#993C1D,color:#4A1B0C",
    "classDef externo fill:#F1EFE8,stroke:#5F5E5A,color:#2C2C2A,stroke-dasharray:4 3",
    "classDef diferencia fill:#FAEEDA,stroke:#854F0B,color:#412402",
]
NO_SE_JUNTAN = {"persona", "compuerta", "orquestador", "disparador"}
FORMA = {"compuerta": ('{"', '"}'), "dato": ('[("', '")]'), "persona": ('(["', '"])'),
         "skill": ('[["', '"]]')}  # subrutina: unas instrucciones que sigue un agente
# Leyenda: clave, texto, clase y si va con borde discontinuo. Las claves con forma propia comparten nombre con FORMA.
LEYENDA = [
    ("agente", "Nº · agente · modelo", "claude", False),
    ("skill", "Nº · skill · modelo", "claude", False),
    ("script", "Script, herramienta o disparador", "script", False),
    ("compuerta", "Compuerta: regla fija", "script", False),
    ("dato", "Dato: fichero o tabla", "script", False),
    ("persona", "Persona", "persona", False),
    ("externo", "Servicio externo", "externo", False),
    ("diferencia", "Diferencia entre diseño y ejecución", "diferencia", False),
    ("deducida", "Deducida: sin cita", "script", True),
    ("mas", "+N más: cajas agrupadas", "script", True),
]
DE_TIPO = {"orquestador": "agente", "paso": "agente", "skill": "skill", "subagente": "agente",
           "disparador": "script", "script": "script", "herramienta": "script", "hook": "script", "mcp": "script",
           "compuerta": "compuerta", "dato": "dato", "persona": "persona", "servicio_externo": "externo"}
GRISES = [("script", "script"), ("herramienta", "herramienta"), ("mcp", "MCP"), ("hook", "hook"),
          ("disparador", "disparador")]
FLECHAS_LEYENDA = ["continua, invoca, delega o pasa datos", "gruesa, en paralelo",
                   "punteada, deducida: no consta escrita"]


def id_mermaid(texto: str) -> str:
    return "n_" + re.sub(r"[^A-Za-z0-9_]", "_", texto)


def es_diferencia(caja: dict, marcadas: set[str]) -> bool:
    """Una caja sale en ámbar si está marcada o si «+N más» esconde alguna marcada."""
    return caja["id"] in marcadas or any(i in marcadas for i in caja.get("agrupa", []))


def _limpiar(texto: str) -> str:
    return texto.replace('"', "'")


def recortar(modelo: dict, vista: str, maximo: int = MAX_CAJAS,
             marcadas: set[str] | None = None) -> tuple[list[dict], list[dict]]:
    """Cajas y flechas de una vista; si pasan de `maximo` (12), lo que sobra se junta en «+N más».
    Se conservan primero las marcadas y las de tipo persona, compuerta, orquestador y disparador."""
    marcadas = marcadas or set()
    cajas = [c for c in modelo["cajas"] if c["tipo"] in VISTAS[vista]]
    redirige = {}
    if len(cajas) > maximo:
        sitio = maximo - 1
        clave = [c for c in cajas if c["id"] in marcadas or c["tipo"] in NO_SE_JUNTAN]
        resto = [c for c in cajas if c not in clave]
        quedan = clave[:sitio]
        quedan += resto[:sitio - len(quedan)]
        ids_quedan = {c["id"] for c in quedan}
        sobran = [c for c in cajas if c["id"] not in ids_quedan]
        cajas = [c for c in cajas if c["id"] in ids_quedan] + [
            {"id": "mas", "tipo": "script", "nombre": f"+{len(sobran)} más", "certeza": "deducido",
             "agrupa": [c["id"] for c in sobran]}]
        redirige = {c["id"]: "mas" for c in sobran}
    ids = {c["id"] for c in cajas}
    flechas, vistas = [], set()
    for f in modelo.get("flechas", []):
        origen, destino = redirige.get(f["origen"], f["origen"]), redirige.get(f["destino"], f["destino"])
        if origen in ids and destino in ids and origen != destino and (origen, destino) not in vistas:
            vistas.add((origen, destino))
            flechas.append({**f, "origen": origen, "destino": destino})
    return cajas, flechas


def etiqueta(caja: dict) -> str:
    """Número de orden y nombre (y modelo si es un agente) en la primera línea; ejecución o subtítulo en la segunda."""
    lineas = [f"{caja['numero']} · {caja['nombre']}" if caja.get("numero") else caja["nombre"]]
    if caja["tipo"] in ("orquestador", "skill", "subagente"):
        ejecucion = caja.get("ejecucion") or {}
        modelo = ejecucion.get("modelo") or caja.get("modelo_declarado")
        if modelo or caja["tipo"] != "orquestador":  # la sesión principal no «hereda»: es la sesión
            lineas[0] += f" · {nombre_modelo(modelo)}"
        if ejecucion.get("tokens"):
            lineas.append(" · ".join([formatear_tokens(entrada_total(ejecucion["tokens"])),
                                      formatear_tokens(ejecucion["tokens"].get("salida")),
                                      formatear_duracion(ejecucion.get("duracion_s"))]))
    if len(lineas) == 1 and caja.get("subtitulo"):
        lineas.append(caja["subtitulo"])
    if caja["tipo"] == "skill":
        lineas.append(linea_skill(caja))
    return "<br/>".join(_limpiar(linea) for linea in lineas)


def linea_skill(caja: dict) -> str:
    """«skill», y con sesión cuántas veces se invocó: así se ve qué skill entra en el flujo y si se usó."""
    veces = (caja.get("ejecucion") or {}).get("veces")
    if veces is None:
        return "skill"
    return f"skill · invocada ×{veces}" if veces else "skill · no invocada"


def con_invocaciones(modelo: dict) -> bool:
    return any("ejecucion" in c for c in modelo["cajas"] if c["tipo"] == "skill")


def _flecha(f: dict) -> str:
    origen, destino = id_mermaid(f["origen"]), id_mermaid(f["destino"])
    texto = _limpiar(f["etiqueta"]) if f.get("etiqueta") else None
    if f.get("certeza") == "deducido":
        return f'  {origen} -. "{texto}" .-> {destino}' if texto else f"  {origen} -.-> {destino}"
    if f.get("tipo") == "en_paralelo":
        return f'  {origen} == "{texto}" ==> {destino}' if texto else f"  {origen} ==> {destino}"
    return f'  {origen} -- "{texto}" --> {destino}' if texto else f"  {origen} --> {destino}"


def a_mermaid(modelo: dict, vista: str = "agentes", marcadas: set[str] | None = None) -> str:
    marcadas = marcadas or set()
    cajas, flechas = recortar(modelo, vista, marcadas=marcadas)
    lineas = ["flowchart TD"]
    for caja in cajas:
        abre, cierra = FORMA.get(caja["tipo"], ('["', '"]'))
        lineas.append(f"  {id_mermaid(caja['id'])}{abre}{etiqueta(caja)}{cierra}")
    lineas += [_flecha(f) for f in flechas]
    lineas += [f"  {c}" for c in CLASSDEF]
    por_clase = defaultdict(list)
    for caja in cajas:
        por_clase["diferencia" if es_diferencia(caja, marcadas) else CLASE[caja["tipo"]]].append(id_mermaid(caja["id"]))
    lineas += [f"  class {','.join(ids)} {clase}" for clase, ids in por_clase.items()]
    lineas += [f"  style {id_mermaid(c['id'])} stroke-dasharray:4 3" for c in cajas if c.get("certeza") == "deducido"]
    return "\n".join(lineas)


def claves_leyenda(caja: dict, marcadas: set[str]) -> set[str]:
    """Qué entradas de la leyenda explica esta caja tal como se dibuja."""
    if "agrupa" in caja:
        claves = {"mas"}
    else:
        claves = {DE_TIPO[caja["tipo"]]}
        if caja.get("certeza") == "deducido":
            claves.add("deducida")
    if es_diferencia(caja, marcadas):
        claves.add("diferencia")
    return claves


def _clase_flecha(f: dict) -> str:
    if f.get("certeza") == "deducido":
        return FLECHAS_LEYENDA[2]
    return FLECHAS_LEYENDA[1] if f.get("tipo") == "en_paralelo" else FLECHAS_LEYENDA[0]


def _lista_grises(nombres: list[str]) -> str:
    """['MCP', 'disparador'] -> 'MCP o disparador', con la primera letra en mayúscula."""
    texto = nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " o " + nombres[-1]
    return texto[0].upper() + texto[1:]


def con_cifras(modelo: dict) -> bool:
    return any((c.get("ejecucion") or {}).get("tokens") for c in modelo["cajas"])


def leyenda(modelo: dict, vistas: list[str], marcadas: set[str] | None = None) -> tuple[str, list[str]]:
    """Mermaid con una caja por forma y color que sale en las vistas, en filas de cuatro,
    y las clases de flecha que aparecen, para explicarlas en texto."""
    marcadas = marcadas or set()
    presentes, flechas, tipos = set(), set(), set()
    for vista in vistas:
        cajas, de_la_vista = recortar(modelo, vista, marcadas=marcadas)
        for caja in cajas:
            presentes |= claves_leyenda(caja, marcadas)
            tipos.add(caja["tipo"] if "agrupa" not in caja else None)
        flechas |= {_clase_flecha(f) for f in de_la_vista}
    entradas = [e for e in LEYENDA if e[0] in presentes]
    lineas = ["flowchart LR"]
    for clave, texto, _, _ in entradas:
        if clave == "agente" and con_cifras(modelo):
            texto += "<br/>entrada · salida · duración"
        if clave == "skill":
            texto += "<br/>skill · invocada ×N" if con_invocaciones(modelo) else "<br/>skill"
        if clave == "script":
            texto = _lista_grises([nombre for tipo, nombre in GRISES if tipo in tipos])
        abre, cierra = FORMA.get(clave, ('["', '"]'))
        lineas.append(f"  l_{clave}{abre}{texto}{cierra}")
    for i in range(0, len(entradas), 4):
        if len(entradas[i:i + 4]) > 1:
            lineas.append("  " + " ~~~ ".join(f"l_{e[0]}" for e in entradas[i:i + 4]))
    lineas += [f"  {c}" for c in CLASSDEF]
    por_clase = defaultdict(list)
    for clave, _, clase, _ in entradas:
        por_clase[clase].append(f"l_{clave}")
    lineas += [f"  class {','.join(ids)} {clase}" for clase, ids in por_clase.items()]
    lineas += [f"  style l_{clave} stroke-dasharray:4 3" for clave, _, _, discontinua in entradas if discontinua]
    return "\n".join(lineas), [texto for texto in FLECHAS_LEYENDA if texto in flechas]
