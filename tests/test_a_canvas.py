import json

from a_canvas import a_canvas, capas


def _c(id_, tipo="subagente", **k):
    return {"id": id_, "tipo": tipo, "nombre": id_, "certeza": "explicito", "evidencia": ["f:1"], **k}


def _f(o, d, tipo="invoca", **k):
    return {"origen": o, "destino": d, "tipo": tipo, "certeza": "explicito", "evidencia": ["f:1"], **k}


MODELO = {"cajas": [_c("u", "persona"), _c("s", "skill", grupo="Auditoría", subtitulo="Orquesta"),
                    _c("a", grupo="Auditoría"), _c("b", grupo="Auditoría")],
          "flechas": [_f("u", "s"), _f("s", "a", "en_paralelo"), _f("s", "b", "en_paralelo"), _f("a", "s", "bucle")]}


def test_capas_por_el_camino_mas_largo_sin_contar_bucles():
    assert capas(MODELO["cajas"], MODELO["flechas"]) == {"u": 0, "s": 1, "a": 2, "b": 2}


def test_los_paralelos_comparten_fila():
    nodos = {n["id"]: n for n in a_canvas(MODELO)["nodes"]}
    assert nodos["a"]["y"] == nodos["b"]["y"] == 2 * 140
    assert nodos["a"]["x"] != nodos["b"]["x"]


def test_colores_y_saltos_de_linea():
    nodos = {n["id"]: n for n in a_canvas(MODELO, marcadas={"b"})["nodes"]}
    assert (nodos["u"]["color"], nodos["a"]["color"], nodos["b"]["color"]) == ("1", "6", "2")
    assert nodos["s"]["text"] == "s · hereda\nOrquesta\nskill"


def test_el_grupo_va_primero_y_envuelve_sus_cajas():
    nodos = a_canvas(MODELO)["nodes"]
    grupo = nodos[0]
    assert grupo["type"] == "group" and grupo["label"] == "Auditoría"
    for n in nodos[1:]:
        if n["id"] in ("s", "a", "b"):
            assert grupo["x"] <= n["x"] and n["x"] + n["width"] <= grupo["x"] + grupo["width"]
            assert grupo["y"] <= n["y"] and n["y"] + n["height"] <= grupo["y"] + grupo["height"]


def test_aristas_y_json_valido():
    canvas = a_canvas(MODELO)
    assert len(canvas["edges"]) == 4
    assert canvas["edges"][0] == {"id": "e0", "fromNode": "u", "fromSide": "bottom", "toNode": "s", "toSide": "top"}
    json.dumps(canvas)


def test_una_caja_ajena_no_queda_dentro_del_grupo():
    modelo = {"cajas": [_c("s", "skill"), _c("a", grupo="X"), _c("z"), _c("b", grupo="X")],
              "flechas": [_f("s", "a"), _f("s", "z"), _f("s", "b")]}
    nodos = {n["id"]: n for n in a_canvas(modelo)["nodes"]}
    g = next(n for n in a_canvas(modelo)["nodes"] if n["type"] == "group")
    dentro = lambda n: g["x"] <= n["x"] and n["x"] + n["width"] <= g["x"] + g["width"]
    assert dentro(nodos["a"]) and dentro(nodos["b"])
    assert not dentro(nodos["z"])


def test_un_modelo_de_15_cajas_sale_entero():
    modelo = {"cajas": [_c(f"s{i}", "script") for i in range(15)], "flechas": []}
    assert len([n for n in a_canvas(modelo)["nodes"] if n["type"] == "text"]) == 15


def test_un_devuelve_que_cierra_un_ciclo_no_sube_cajas():
    cajas = [_c("u", "persona"), _c("s", "skill"), _c("a")]
    flechas = [_f("u", "s"), _f("s", "a"), _f("a", "s", "devuelve")]
    assert capas(cajas, flechas) == {"u": 0, "s": 1, "a": 2}


def test_una_caja_deducida_lo_dice_en_su_texto():
    modelo = {"cajas": [_c("a", certeza="deducido", evidencia=[])], "flechas": []}
    [nodo] = a_canvas(modelo)["nodes"]
    assert nodo["text"].endswith("\n(deducido)")


def test_mas_en_el_canvas_es_ambar_y_no_dice_deducido():
    cajas = [{"id": f"s{i}", "tipo": "subagente", "nombre": f"s{i}", "certeza": "explicito", "evidencia": ["f:1"]}
             for i in range(15)]
    nodos = {n["id"]: n for n in a_canvas({"cajas": cajas, "flechas": []}, "agentes", {f"s{i}" for i in range(15)}, 12)["nodes"]}
    assert nodos["mas"]["color"] == "2" and "deducido" not in nodos["mas"]["text"]


def test_la_leyenda_del_canvas_va_a_la_izquierda_y_solo_con_lo_que_hay():
    canvas = a_canvas(MODELO, marcadas={"b"}, leyenda=True)
    ids = [n["id"] for n in canvas["nodes"]]
    grupo = next(n for n in canvas["nodes"] if n.get("label") == "Leyenda")
    tarjetas = [n for n in canvas["nodes"] if n["id"].startswith("leyenda-")]
    colores = {t["text"].split("\n")[0]: t.get("color") for t in tarjetas}
    assert colores == {"Nº · agente · modelo": "6", "Nº · skill · modelo": "6", "Persona": "1",
                       "Diferencia entre diseño y ejecución": "2"}
    diagrama = [n for n in canvas["nodes"] if n is not grupo and n not in tarjetas]
    for t in tarjetas:
        assert t["x"] + t["width"] < min(n["x"] for n in diagrama)
        assert grupo["x"] <= t["x"] and t["x"] + t["width"] <= grupo["x"] + grupo["width"]
        assert grupo["y"] <= t["y"] and t["y"] + t["height"] <= grupo["y"] + grupo["height"]
        assert ids.index(grupo["id"]) < ids.index(t["id"])
    assert not any(i.startswith("leyenda") for i in (n["id"] for n in a_canvas(MODELO)["nodes"]))
