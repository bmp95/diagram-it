"""Del modelo común a un Canvas de Obsidian (JSON Canvas 1.0): la pizarra que se puede mover a mano."""
from __future__ import annotations

from collections import defaultdict

from a_mermaid import (CLASE, claves_leyenda, con_cifras, con_invocaciones, es_diferencia, etiqueta, id_mermaid,
                       recortar)
from modelo import capas

ANCHO, ALTO, HUECO_X, HUECO_Y = 260, 80, 40, 60
COLOR = {"claude": "6", "persona": "1", "diferencia": "2"}
# En el Canvas no hay formas: la leyenda explica los colores. Claves que la activan, texto y color.
LEYENDA = [
    ({"agente"}, "Nº · agente · modelo", "6"),
    ({"skill"}, "Nº · skill · modelo", "6"),
    ({"persona"}, "Persona", "1"),
    ({"diferencia"}, "Diferencia entre diseño y ejecución", "2"),
    ({"script", "compuerta", "dato", "externo", "mas"}, "Sin color: no decide Claude", None),
    ({"deducida"}, "(deducido): sin cita", None),
]
ALTO_LEYENDA = 60


def _leyenda(modelo: dict, cajas: list[dict], marcadas: set[str], borde_x: int) -> tuple[dict, list[dict]]:
    """Grupo «Leyenda» con una tarjeta por color que sale, en columna a la izquierda del diagrama."""
    presentes = set().union(*(claves_leyenda(c, marcadas) for c in cajas))
    x = borde_x - 80 - ANCHO
    tarjetas = []
    for claves, texto, color in LEYENDA:
        if not claves & presentes:
            continue
        if "agente" in claves and con_cifras(modelo):
            texto += "\nentrada · salida · duración"
        if "skill" in claves:
            texto += "\nskill · invocada ×N" if con_invocaciones(modelo) else "\nskill"
        tarjeta = {"id": f"leyenda-{len(tarjetas)}", "type": "text", "text": texto,
                   "x": x, "y": len(tarjetas) * (ALTO_LEYENDA + 20), "width": ANCHO, "height": ALTO_LEYENDA}
        if color:
            tarjeta["color"] = color
        tarjetas.append(tarjeta)
    alto = len(tarjetas) * (ALTO_LEYENDA + 20) - 20
    grupo = {"id": "g_leyenda", "type": "group", "label": "Leyenda",
             "x": x - 20, "y": -40, "width": ANCHO + 40, "height": alto + 60}
    return grupo, tarjetas


def a_canvas(modelo: dict, vista: str = "completa", marcadas: set[str] | None = None, maximo: int = 40,
             leyenda: bool = False) -> dict:
    marcadas = marcadas or set()
    cajas, flechas = recortar(modelo, vista, maximo, marcadas)
    fila = capas(cajas, flechas)
    orden: dict = {}
    for c in cajas:
        if c.get("grupo"):
            orden.setdefault(c["grupo"], len(orden))
    por_fila = defaultdict(list)
    for c in cajas:
        por_fila[fila[c["id"]]].append(c)
    nodos, posicion = [], {}
    for n in sorted(por_fila):
        de_la_fila = sorted(por_fila[n], key=lambda c: orden.get(c.get("grupo"), len(orden)))
        ancho = len(de_la_fila) * ANCHO + (len(de_la_fila) - 1) * HUECO_X
        for k, c in enumerate(de_la_fila):
            x, y = -ancho // 2 + k * (ANCHO + HUECO_X), n * (ALTO + HUECO_Y)
            posicion[c["id"]] = (x, y)
            deducida = c.get("certeza") == "deducido" and "agrupa" not in c  # «+N más» agrupa, no deduce
            texto = etiqueta(c).replace("<br/>", "\n") + ("\n(deducido)" if deducida else "")
            nodo = {"id": c["id"], "type": "text", "text": texto,
                    "x": x, "y": y, "width": ANCHO, "height": ALTO}
            clase = "diferencia" if es_diferencia(c, marcadas) else CLASE[c["tipo"]]
            if clase in COLOR:
                nodo["color"] = COLOR[clase]
            nodos.append(nodo)
    puntos = defaultdict(list)
    for c in cajas:
        if c.get("grupo"):
            puntos[c["grupo"]].append(posicion[c["id"]])
    grupos = []
    for nombre, ps in puntos.items():
        x0, y0 = min(p[0] for p in ps) - 20, min(p[1] for p in ps) - 40
        x1, y1 = max(p[0] for p in ps) + ANCHO + 20, max(p[1] for p in ps) + ALTO + 20
        grupos.append({"id": "g" + id_mermaid(nombre), "type": "group", "label": nombre,
                       "x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0})
    aristas = []
    for k, f in enumerate(flechas):
        arista = {"id": f"e{k}", "fromNode": f["origen"], "fromSide": "bottom", "toNode": f["destino"], "toSide": "top"}
        texto = " ".join(t for t in (f.get("etiqueta"), "(deducido)" if f.get("certeza") == "deducido" else None) if t)
        if texto:
            arista["label"] = texto
        aristas.append(arista)
    if leyenda and nodos:
        grupo, tarjetas = _leyenda(modelo, cajas, marcadas, min(n["x"] for n in grupos + nodos))
        return {"nodes": grupos + [grupo] + nodos + tarjetas, "edges": aristas}
    return {"nodes": grupos + nodos, "edges": aristas}
