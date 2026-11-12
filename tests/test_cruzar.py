from cruzar import anotar, coincide, diferencias


def _caja(id_, tipo, nombre, **k):
    return {"id": id_, "tipo": tipo, "nombre": nombre, "certeza": "explicito", "evidencia": [f"SKILL.md:{id_}"], **k}


MODELO = {"cajas": [
    _caja("orq", "orquestador", "principal"),
    _caja("aud", "skill", "seo-audit"),
    _caja("tec", "subagente", "seo-technical", modelo_declarado="sonnet"),
    _caja("vis", "subagente", "seo-visual", modelo_declarado="sonnet"),
    _caja("loc", "subagente", "seo-local", modelo_declarado="sonnet", condicion="negocio local"),
    _caja("geo", "subagente", "seo-geo", modelo_declarado="haiku"),
], "flechas": []}


def _sa(agent_id, tipo, duracion):
    return {"agent_id": agent_id, "tipo": f"claude-seo:{tipo}", "padre": "principal", "modelo": "claude-sonnet-5",
            "esfuerzo": "high", "duracion_s": duracion, "errores": 0,
            "tokens": {"entrada": 100, "salida": 10, "cache_lectura": 0, "cache_creacion": 0}}


TRAZA = {"sesion": "s1",
         "principal": {"modelo": "claude-opus-5", "esfuerzo": "high", "duracion_s": 4000, "errores": 0,
                       "tokens": {"entrada": 1, "salida": 1, "cache_lectura": 0, "cache_creacion": 0}},
         "skills": [{"skill": "claude-seo:seo-audit", "ts": "2026-08-19T09:17:38Z"}],
         "subagentes": [_sa("a1", "seo-technical", 3700), _sa("a2", "seo-geo", 400),
                        _sa("a3", "seo-sxo", 300), _sa("a4", "seo-content", 350)]}


def _de_tipo(difs, tipo):
    return [d for d in difs if d["tipo"] == tipo]


def test_coincide_con_prefijo_de_plugin():
    assert coincide("seo-technical", "claude-seo:seo-technical")
    assert coincide("claude-seo:seo-audit", "seo-audit")
    assert not coincide("seo-geo", "claude-seo:seo-geo-extra")
    assert not coincide("x", None)


def test_no_ejecutado_solo_si_no_tiene_condicion():
    assert [d["caja"] for d in _de_tipo(diferencias(MODELO, TRAZA), "no_ejecutado")] == ["vis"]


def test_modelo_distinto():
    [d] = _de_tipo(diferencias(MODELO, TRAZA), "modelo_distinto")
    assert d["caja"] == "geo" and d["detalle"] == "seo-geo: declara Haiku y usó Sonnet 5"


def test_no_disenado():
    detalles = [d["detalle"] for d in _de_tipo(diferencias(MODELO, TRAZA), "no_disenado")]
    assert detalles == ["se lanzó el subagente claude-seo:seo-sxo y no está en el diseño",
                        "se lanzó el subagente claude-seo:seo-content y no está en el diseño"]


def test_lento_frente_a_sus_hermanos():
    [d] = _de_tipo(diferencias(MODELO, TRAZA), "lento")
    assert d["caja"] == "tec"
    assert d["detalle"] == "claude-seo:seo-technical tardó 62 min; la mediana de los lanzados con él es 6 min"


def test_contradicciones_de_claude_entran_tal_cual():
    m = {**MODELO, "contradicciones": [{"caja": "aud", "detalle": "x", "diseno": ["a:1"], "ejecucion": ["b"]}]}
    assert _de_tipo(diferencias(m, None), "contradiccion") == [
        {"caja": "aud", "detalle": "x", "diseno": ["a:1"], "ejecucion": ["b"], "tipo": "contradiccion"}]


def test_sin_traza_no_hay_diferencias_mecanicas():
    assert diferencias(MODELO, None) == []


def test_anotar_pega_la_ejecucion():
    cajas = {c["id"]: c for c in anotar(MODELO, TRAZA)["cajas"]}
    assert cajas["tec"]["ejecucion"]["modelo"] == "claude-sonnet-5"
    assert cajas["tec"]["ejecucion"]["tokens"]["entrada"] == 100
    assert cajas["aud"]["ejecucion"] == {"veces": 1, "modelo": "claude-opus-5", "esfuerzo": "high"}
    assert cajas["orq"]["ejecucion"]["modelo"] == "claude-opus-5"
    assert "ejecucion" not in cajas["vis"]
    assert "ejecucion" not in MODELO["cajas"][2]


def test_solo_el_primer_orquestador_recibe_la_ejecucion_del_principal():
    m = {"cajas": [_caja("o1", "orquestador", "principal"), _caja("o2", "orquestador", "otro")], "flechas": []}
    cajas = {c["id"]: c for c in anotar(m, TRAZA)["cajas"]}
    assert cajas["o1"]["ejecucion"]["modelo"] == "claude-opus-5"
    assert "ejecucion" not in cajas["o2"]


def test_una_fila_por_skill_ajena_con_el_numero_de_llamadas():
    traza = {**TRAZA, "skills": [{"skill": "x:y", "ts": "t1"}, {"skill": "x:y", "ts": "t2"}]}
    ajenas = [d for d in _de_tipo(diferencias(MODELO, traza), "no_disenado") if "skill" in d["detalle"]]
    assert len(ajenas) == 1
    assert ajenas[0]["detalle"] == "se invocó la skill x:y y no está en el diseño (×2)"
    assert ajenas[0]["ejecucion"] == ["llamada t1", "llamada t2"]


def test_una_sola_llamada_ajena_no_lleva_contador():
    traza = {**TRAZA, "skills": [{"skill": "x:y", "ts": "t1"}]}
    [d] = [d for d in _de_tipo(diferencias(MODELO, traza), "no_disenado") if "skill" in d["detalle"]]
    assert d["detalle"] == "se invocó la skill x:y y no está en el diseño"


def test_anotar_marca_la_skill_no_invocada_si_hay_sesion():
    modelo = {**MODELO, "cajas": MODELO["cajas"] + [_caja("cand", "skill", "informe")]}
    cajas = {c["id"]: c for c in anotar(modelo, TRAZA)["cajas"]}
    assert cajas["cand"]["ejecucion"] == {"veces": 0}
    assert "ejecucion" not in {c["id"]: c for c in anotar(modelo, None)["cajas"]}["cand"]
