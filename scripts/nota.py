"""Escribe la nota (Mermaid, diferencias, ejecución) y el Canvas a partir del modelo y la traza."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

from a_canvas import a_canvas
from a_mermaid import VISTAS, a_mermaid, leyenda, recortar
from cruzar import anotar, caja_de, diferencias
from modelo import entrada_total, formatear_duracion, formatear_tokens, nombre_modelo, numerar, salida_utf8, validar

SALIDA = Path(os.environ.get("DIAGRAM_IT_SALIDA", "diagram-it"))  # relativa al directorio actual
TITULOS = {"no_ejecutado": "Diseñado y no ejecutado", "no_disenado": "Ejecutado y no diseñado",
           "modelo_distinto": "Modelo distinto", "lento": "Cuello de botella", "contradiccion": "Contradicción"}


def slug(texto: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-")


def _celda(valor) -> str:
    texto = ", ".join(valor) if isinstance(valor, list) else str(valor if valor is not None else "")
    return texto.replace("|", "\\|").replace("\n", " ") or "—"


def _preparar(modelo: dict, traza: dict | None) -> dict:
    """El modelo que se dibuja: con la ejecución pegada y los agentes numerados."""
    return numerar(anotar(modelo, traza))


def _numero(caja: dict | None) -> str:
    return str(caja["numero"]) if caja and caja.get("numero") else "—"


def _fila_ejecucion(numero: str, nombre: str, datos: dict) -> str:
    tokens = datos.get("tokens") or {}
    return "| " + " | ".join([
        numero,
        _celda(nombre),
        nombre_modelo(datos["modelo"]) if datos.get("modelo") else "no consta",
        _celda(datos.get("esfuerzo") or "no consta"),
        formatear_tokens(entrada_total(tokens)),
        formatear_tokens(tokens.get("salida")),
        formatear_duracion(datos.get("duracion_s")),
        str(datos.get("errores", 0)),
    ]) + " |"


def _ventana(traza: dict) -> str:
    """Ventana medida: «desde → hasta»; si la cerró una pausa, lo dice."""
    desde = traza.get("desde") or traza.get("desde_efectivo") or "inicio"
    if traza.get("hasta"):
        return f"{desde} → {traza['hasta']}"
    if traza.get("hasta_efectivo"):
        return f"{desde} → {traza['hasta_efectivo']}, ventana cerrada en la primera pausa larga"
    return f"{desde} → fin"


def componer_nota(objetivo: str, fecha: str, modelo: dict, traza: dict | None, analisis_md: str,
                  vistas: list[str], nombre_canvas: str | None = None) -> str:
    anotado = _preparar(modelo, traza)
    por_id = {c["id"]: c for c in anotado["cajas"]}
    difs = diferencias(modelo, traza)
    marcadas = {d["caja"] for d in difs if d.get("caja")}
    if traza:
        fuente = f"sesión `{traza['sesion']}` ({_ventana(traza)})"
    else:
        fuente = "sin sesión: solo diseño"
    partes = ["---", "tipo: output", f"fecha: {fecha}", f"tema: diagrama de {objetivo} hecho con /diagram-it", "---", "",
              f"# {objetivo} — cómo está montado y cómo se ejecutó", "", f"Ejecución: {fuente}."]
    if nombre_canvas:
        partes.append(f"Pizarra: [[{nombre_canvas}]]")
    partes += ["", analisis_md.strip(), ""]
    codigo, flechas = leyenda(anotado, vistas, marcadas)
    frases = [f"Flechas: {'; '.join(flechas)}."] if flechas else []
    if any(c.get("numero") for c in anotado["cajas"]):
        frases.append("El número es el orden de ejecución de cada agente: es el mismo en todas las vistas, "
                      "en el Canvas y en las tablas.")
    partes += ["## Leyenda", "", "```mermaid", codigo, "```", ""] + ([" ".join(frases), ""] if frases else [])
    for vista in vistas:
        partes += [f"## Vista de {vista}", "", "```mermaid", a_mermaid(anotado, vista, marcadas), "```", ""]
        juntas = [c["agrupa"] for c in recortar(anotado, vista, marcadas=marcadas)[0] if "agrupa" in c]
        if juntas:
            partes += [f"> Vista recortada: {len(juntas[0])} cajas agrupadas en «+{len(juntas[0])} más». "
                       "Agrupa en el modelo para verlas todas.", ""]
    partes += ["## Diferencias entre diseño y ejecución", ""]
    if difs:
        partes += ["| Tipo | Qué pasa | Prueba en el diseño | Prueba en la ejecución |", "|---|---|---|---|"]
        partes += [f"| {TITULOS[d['tipo']]} | {_celda(d['detalle'])} | {_celda(d.get('diseno'))} | "
                   f"{_celda(d.get('ejecucion'))} |" for d in difs]
    else:
        partes.append("No hay diferencias." if traza else "No consta: sin sesión no se puede comparar con la ejecución.")
    partes.append("")
    if traza:
        orquestador = next((c for c in anotado["cajas"] if c["tipo"] == "orquestador"), None)
        partes += ["## Ejecución por agente", "",
                   "| Nº | Agente | Modelo | Esfuerzo | Entrada | Salida | Duración | Errores |",
                   "|---|---|---|---|---|---|---|---|",
                   _fila_ejecucion(_numero(orquestador), "principal", traza["principal"])]
        filas = [(por_id.get(caja_de(anotado, a.get("tipo"))), a) for a in traza.get("subagentes", [])]
        filas.sort(key=lambda fila: (fila[0] or {}).get("numero") or float("inf"))  # sin caja, al final
        partes += [_fila_ejecucion(_numero(caja), a.get("tipo") or a["agent_id"], a) for caja, a in filas]
        partes.append("")
    partes += ["## Lo que no se puede saber sin ejecutar", ""]
    partes += [f"- {n}" for n in modelo.get("no_se_sabe", [])] or ["- Nada."]
    partes += ["", "## De dónde sale cada caja", ""]
    partes += [f"- **{str(c['numero']) + ' · ' if c.get('numero') else ''}{c['nombre']}** ({c['certeza']}): "
               f"{_celda(c.get('evidencia')) if c.get('evidencia') else 'deducido, sin cita'}" for c in anotado["cajas"]]
    return "\n".join(partes) + "\n"


def _base_libre(carpeta: Path, nombre: str, sobrescribir: bool) -> Path:
    """Ruta sin extensión de la nota y el canvas. Si ya existen, el primer sufijo libre (-2, -3…)
    para no pisar lo que el usuario haya movido o anotado; con sobrescribir, la misma."""
    base = carpeta / nombre
    n = 2
    while not sobrescribir and (base.with_suffix(".md").exists() or base.with_suffix(".canvas").exists()):
        base = carpeta / f"{nombre}-{n}"
        n += 1
    return base


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Escribe la nota y el Canvas de /diagram-it")
    p.add_argument("--objetivo", required=True)
    p.add_argument("--modelo", required=True, help="diseno.json (modelo común)")
    p.add_argument("--traza", help="traza.json de extraer_ejecucion.py")
    p.add_argument("--analisis", required=True, help="analisis.md escrito por Claude")
    p.add_argument("--vistas", default="agentes,flujo")
    p.add_argument("--salida-dir", default=str(SALIDA))
    p.add_argument("--fecha", default=date.today().isoformat())
    p.add_argument("--sobrescribir", action="store_true",
                   help="pisa la nota y el canvas del mismo día en vez de crear -2, -3…")
    a = p.parse_args(argv)
    salida_utf8()
    modelo = json.loads(Path(a.modelo).read_text(encoding="utf-8"))
    errores = validar(modelo)
    if errores:
        print("El modelo no es válido:\n" + "\n".join(f"- {e}" for e in errores))
        sys.exit(1)
    vistas = [v.strip() for v in a.vistas.split(",") if v.strip()]
    desconocidas = [v for v in vistas if v not in VISTAS]
    if not vistas or desconocidas:
        print(f"Vistas desconocidas: {desconocidas}. Valen: {sorted(VISTAS)}")
        sys.exit(2)
    traza = json.loads(Path(a.traza).read_text(encoding="utf-8")) if a.traza else None
    analisis = Path(a.analisis).read_text(encoding="utf-8")
    base = _base_libre(Path(a.salida_dir), f"{a.fecha}-diagram-it-{slug(a.objetivo)}", a.sobrescribir)
    nota, canvas = base.with_suffix(".md"), base.with_suffix(".canvas")
    marcadas = {d["caja"] for d in diferencias(modelo, traza) if d.get("caja")}
    texto_canvas = json.dumps(a_canvas(_preparar(modelo, traza), "completa", marcadas, leyenda=True), ensure_ascii=False, indent=2)
    texto_nota = componer_nota(a.objetivo, a.fecha, modelo, traza, analisis, vistas, canvas.name)
    base.parent.mkdir(parents=True, exist_ok=True)  # todo compuesto: ahora se escriben los dos ficheros
    canvas.write_text(texto_canvas, encoding="utf-8")
    nota.write_text(texto_nota, encoding="utf-8")
    print(json.dumps({"nota": str(nota), "canvas": str(canvas)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
