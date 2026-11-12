from a_mermaid import a_mermaid, etiqueta, recortar


def _c(id_, tipo="subagente", **k):
    return {"id": id_, "tipo": tipo, "nombre": k.pop("nombre", id_), "certeza": k.pop("certeza", "explicito"),
            "evidencia": ["f:1"], **k}


def test_etiqueta_con_modelo_y_ejecucion():
    c = _c("tec", nombre="seo-technical", modelo_declarado="sonnet",
           ejecucion={"modelo": "claude-sonnet-5", "duracion_s": 3729,
                      "tokens": {"entrada": 1000, "salida": 19695, "cache_lectura": 1080000, "cache_creacion": 1773}})
    assert etiqueta(c) == "seo-technical · Sonnet 5<br/>1,08 M · 20 k · 62 min"


def test_etiqueta_sin_ejecucion_usa_el_declarado_y_el_subtitulo():
    assert etiqueta(_c("r", nombre="revisor", modelo_declarado="haiku", subtitulo="Revisa")) == "revisor · Haiku<br/>Revisa"
    assert etiqueta(_c("p", tipo="script", nombre="Limpiar", subtitulo="Sin red")) == "Limpiar<br/>Sin red"


def test_flechas_paralelo_deducido_y_etiqueta():
    m = {"cajas": [_c("a", tipo="skill"), _c("b"), _c("c")],
         "flechas": [{"origen": "a", "destino": "b", "tipo": "en_paralelo", "certeza": "explicito", "evidencia": ["f:1"]},
                     {"origen": "a", "destino": "c", "tipo": "invoca", "certeza": "deducido", "etiqueta": "si falla"}]}
    texto = a_mermaid(m)
    assert texto.startswith("flowchart TD")
    assert "n_a ==> n_b" in texto
    assert 'n_a -. "si falla" .-> n_c' in texto


def test_formas_y_clases():
    m = {"cajas": [_c("g", tipo="compuerta", nombre="≥ 70"), _c("l", tipo="dato", nombre="Ledger"),
                   _c("u", tipo="persona", nombre="Ana")], "flechas": []}
    flujo = a_mermaid(m, "flujo")
    assert 'n_g{"≥ 70"}' in flujo and 'n_u(["Ana"])' in flujo
    assert "class n_u persona" in flujo
    assert 'n_l[("Ledger")]' in a_mermaid(m, "datos")


def test_recorta_a_doce_cajas():
    m = {"cajas": [_c(f"s{i}") for i in range(15)],
         "flechas": [{"origen": "s0", "destino": f"s{i}", "tipo": "delega", "certeza": "deducido"} for i in range(1, 15)]}
    cajas, flechas = recortar(m, "agentes")
    assert len(cajas) == 12 and cajas[-1]["nombre"] == "+4 más"
    assert len(flechas) == 11


def test_marcadas_en_ambar_y_deducidas_en_discontinua():
    m = {"cajas": [_c("a", tipo="skill"), _c("b", certeza="deducido", evidencia=[])], "flechas": []}
    texto = a_mermaid(m, marcadas={"a"})
    assert "class n_a diferencia" in texto
    assert "style n_b stroke-dasharray:4 3" in texto


def test_las_comillas_no_rompen_el_diagrama():
    assert '"' not in etiqueta(_c("x", tipo="script", nombre='dice "hola"'))


def test_un_paso_sale_morado_y_sin_modelo():
    m = {"cajas": [_c("p", tipo="paso", nombre="Lectura", subtitulo="Decide Claude")], "flechas": []}
    texto = a_mermaid(m, "flujo")
    assert 'n_p["Lectura<br/>Decide Claude"]' in texto
    assert "class n_p claude" in texto and "hereda" not in texto


def _quince_con_importantes():
    cajas = [_c(f"s{i}") for i in range(13)] + [_c("per", tipo="persona", nombre="Ana"), _c("mar")]
    return {"cajas": cajas, "flechas": []}


def test_el_recorte_no_esconde_personas_ni_marcadas():
    cajas, _ = recortar(_quince_con_importantes(), "flujo", marcadas={"mar"})
    ids = [c["id"] for c in cajas]
    assert len(cajas) == 12 and "per" in ids and "mar" in ids
    assert ids[-1] == "mas" and ids.index("per") < ids.index("mar")
    assert len(cajas[-1]["agrupa"]) == 4


def test_mas_sale_en_ambar_si_esconde_una_marcada():
    # con más de 11 marcadas no caben todas: alguna acaba dentro de «+N más»
    m = {"cajas": [_c(f"s{i}") for i in range(15)], "flechas": []}
    en_ambar = a_mermaid(m, "agentes", {f"s{i}" for i in range(15)}).split("class ")
    assert any(linea.endswith("n_mas diferencia") or ",n_mas diferencia" in linea for linea in en_ambar)
    assert not any("n_mas diferencia" in linea for linea in a_mermaid(m, "agentes", set()).split("class "))


def test_etiqueta_lleva_el_numero_delante():
    assert etiqueta(_c("t", nombre="seo-technical", numero=3, modelo_declarado="sonnet")) == "3 · seo-technical · Sonnet"
    assert etiqueta(_c("p", tipo="paso", nombre="Lectura", numero=4, subtitulo="etapa 3")) == "4 · Lectura<br/>etapa 3"


def _flecha(o, d, tipo="invoca"):
    return {"origen": o, "destino": d, "tipo": tipo, "certeza": "explicito", "evidencia": ["f:1"]}


def test_leyenda_solo_con_lo_que_sale_en_las_vistas():
    from a_mermaid import leyenda
    m = {"cajas": [_c("o", tipo="orquestador", nombre="Sesión"), _c("g", tipo="compuerta", nombre="≥ 70"),
                   _c("u", tipo="persona", nombre="Ana"), _c("l", tipo="dato", nombre="Ledger"),
                   _c("x", tipo="script", nombre="limpiar", certeza="deducido", evidencia=[])],
         "flechas": [_flecha("o", "g", "en_paralelo")]}
    codigo, flechas = leyenda(m, ["flujo"], {"g"})
    assert codigo.startswith("flowchart LR")
    assert 'l_agente["Nº · agente · modelo"]' in codigo
    assert 'l_compuerta{"Compuerta: regla fija"}' in codigo
    assert 'l_persona(["Persona"])' in codigo
    assert "class l_diferencia diferencia" in codigo
    assert "style l_deducida stroke-dasharray:4 3" in codigo
    assert "l_dato" not in codigo  # el dato solo sale en la vista de datos
    assert "  l_agente ~~~ l_script ~~~ l_compuerta ~~~ l_persona" in codigo  # filas de cuatro
    assert flechas == ["gruesa, en paralelo"]


def test_leyenda_con_ejecucion_explica_la_segunda_linea():
    from a_mermaid import leyenda
    m = {"cajas": [_c("o", tipo="orquestador", ejecucion={"tokens": {"entrada": 1}})], "flechas": []}
    codigo, _ = leyenda(m, ["agentes"], set())
    assert 'l_agente["Nº · agente · modelo<br/>entrada · salida · duración"]' in codigo


def test_la_caja_gris_de_la_leyenda_nombra_solo_los_tipos_que_salen():
    from a_mermaid import leyenda
    m = {"cajas": [_c("m", tipo="mcp", nombre="Canva"), _c("d", tipo="disparador", nombre="/x")], "flechas": []}
    codigo, _ = leyenda(m, ["agentes"], set())
    assert 'l_script["MCP o disparador"]' in codigo


def test_una_skill_tiene_forma_propia_y_dice_si_se_invoco():
    m = {"cajas": [_c("s", tipo="skill", nombre="planificar", numero=2, ejecucion={"veces": 1, "modelo": "claude-opus-5-5"}),
                   _c("c", tipo="skill", nombre="informe", numero=5, subtitulo="etapa 5", ejecucion={"veces": 0}),
                   _c("r", tipo="skill", nombre="router")], "flechas": []}
    texto = a_mermaid(m, "agentes")
    assert 'n_s[["2 · planificar · Opus 5.5<br/>skill · invocada ×1"]]' in texto
    assert 'n_c[["5 · informe · hereda<br/>etapa 5<br/>skill · no invocada"]]' in texto
    assert 'n_r[["router · hereda<br/>skill"]]' in texto


def test_la_leyenda_explica_la_skill_con_su_forma():
    from a_mermaid import leyenda
    m = {"cajas": [_c("s", tipo="skill", nombre="x", ejecucion={"veces": 1})], "flechas": []}
    codigo, _ = leyenda(m, ["agentes"], set())
    assert 'l_skill[["Nº · skill · modelo<br/>skill · invocada ×N"]]' in codigo
    assert "class l_skill claude" in codigo
    assert "l_agente" not in codigo
    sin_sesion, _ = leyenda({"cajas": [_c("s", tipo="skill")], "flechas": []}, ["agentes"], set())
    assert 'l_skill[["Nº · skill · modelo<br/>skill"]]' in sin_sesion


def test_un_orquestador_sin_datos_no_dice_hereda():
    assert etiqueta(_c("o", tipo="orquestador", nombre="Sesión principal", subtitulo="coordina")) == "Sesión principal<br/>coordina"
