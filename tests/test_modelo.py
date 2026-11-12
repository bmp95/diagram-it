from modelo import (entrada_total, familia_modelo, formatear_duracion, formatear_tokens,
                    mismo_modelo, nombre_modelo, validar)


def _caja(**k):
    base = {"id": "a", "tipo": "skill", "nombre": "demo", "certeza": "explicito", "evidencia": ["SKILL.md:1"]}
    base.update(k)
    return base


def test_modelo_valido_sin_errores():
    m = {"cajas": [_caja(), _caja(id="b", tipo="subagente", nombre="rev")],
         "flechas": [{"origen": "a", "destino": "b", "tipo": "delega", "certeza": "deducido"}]}
    assert validar(m) == []


def test_explicito_sin_evidencia_es_error():
    assert validar({"cajas": [_caja(evidencia=[])], "flechas": []}) == ["caja a: explicito sin evidencia"]


def test_tipo_desconocido_y_flecha_rota():
    errores = validar({"cajas": [_caja(tipo="robot")],
                       "flechas": [{"origen": "a", "destino": "x", "tipo": "invoca", "certeza": "deducido"}]})
    assert "caja a: tipo desconocido 'robot'" in errores
    assert "flecha 0: destino 'x' no existe" in errores


def test_id_repetido():
    assert "caja a: id repetido" in validar({"cajas": [_caja(), _caja()], "flechas": []})


def test_nombre_y_familia_de_modelo():
    assert nombre_modelo("claude-sonnet-5") == "Sonnet 5"
    assert nombre_modelo("claude-opus-5-5") == "Opus 5.5"
    assert nombre_modelo("claude-sonnet-4-5-20250929") == "Sonnet 4.5"
    assert nombre_modelo("haiku") == "Haiku"
    assert nombre_modelo(None) == "hereda"
    assert nombre_modelo("inherit") == "hereda"
    assert familia_modelo("claude-haiku-5-5") == "haiku"


def test_mismo_modelo_por_familia_y_herencia():
    assert mismo_modelo("sonnet", "claude-sonnet-5")
    assert not mismo_modelo("haiku", "claude-sonnet-5")
    assert mismo_modelo(None, "claude-opus-5", principal="claude-opus-5")
    assert not mismo_modelo("inherit", "claude-sonnet-5", principal="claude-opus-5")
    assert mismo_modelo("haiku", None)


def test_formatos():
    assert formatear_tokens(1_082_773) == "1,08 M"
    assert formatear_tokens(19_695) == "20 k"
    assert formatear_tokens(950) == "950"
    assert formatear_tokens(None) == "no consta"
    assert formatear_duracion(3729) == "62 min"
    assert formatear_duracion(45) == "45 s"
    assert formatear_duracion(9000) == "2 h 30 min"
    assert formatear_duracion(None) == "no consta"


def test_entrada_total_suma_cache():
    assert entrada_total({"entrada": 10, "salida": 5, "cache_lectura": 100, "cache_creacion": 1}) == 111
    assert entrada_total(None) is None


def test_una_caja_paso_es_valida():
    assert validar({"cajas": [_caja(tipo="paso", nombre="Lectura")], "flechas": []}) == []


def test_datos_mal_formados_dan_errores_y_no_excepciones():
    assert validar({"cajas": ["x"], "flechas": []}) == ["caja 0: debe ser un objeto"]
    assert validar({"cajas": "x", "flechas": 3}) == ["cajas debe ser una lista", "flechas debe ser una lista"]
    assert validar({"cajas": [_caja()], "flechas": ["y"]}) == ["flecha 0: debe ser un objeto"]
    errores = validar({"cajas": [_caja()], "flechas": [{"origen": ["a"], "destino": 3, "tipo": "invoca",
                                                       "certeza": "deducido"}]})
    assert "flecha 0: origen debe ser texto" in errores and "flecha 0: destino debe ser texto" in errores
    assert validar([]) == ["el modelo debe ser un objeto"]


def test_contradicciones_se_validan():
    ok = {"caja": "a", "detalle": "dice una cosa y hace otra", "diseno": ["SKILL.md:1"], "ejecucion": ["Bash ×2"]}
    assert validar({"cajas": [_caja()], "flechas": [], "contradicciones": [ok]}) == []
    sin_detalle = {"diseno": [], "ejecucion": []}
    assert validar({"cajas": [_caja()], "flechas": [], "contradicciones": [sin_detalle]}) == [
        "contradiccion 0: falta detalle"]
    mal = {"detalle": "x", "diseno": "SKILL.md:1", "caja": "zzz"}
    errores = validar({"cajas": [_caja()], "flechas": [], "contradicciones": ["x", mal]})
    assert "contradiccion 0: debe ser un objeto" in errores
    assert "contradiccion 1: diseno debe ser una lista" in errores
    assert "contradiccion 1: ejecucion debe ser una lista" in errores
    assert "contradiccion 1: caja 'zzz' no existe" in errores


def _f(o, d, tipo="invoca"):
    return {"origen": o, "destino": d, "tipo": tipo, "certeza": "deducido"}


def test_numerar_solo_agentes_en_orden_de_ejecucion():
    from modelo import numerar
    m = {"cajas": [_caja(id="skill", nombre="planificar"), _caja(id="disp", tipo="disparador", nombre="/planificar"),
                   _caja(id="orq", tipo="orquestador", nombre="Sesión principal"),
                   _caja(id="lee", tipo="paso", nombre="Lectura"), _caja(id="gate", tipo="compuerta", nombre="≥ 70"),
                   _caja(id="punt", tipo="paso", nombre="Puntuación"), _caja(id="sub", tipo="subagente", nombre="rev")],
         "flechas": [_f("disp", "orq"), _f("orq", "skill"), _f("orq", "lee"), _f("lee", "punt"),
                     _f("punt", "gate"), _f("gate", "sub"), _f("sub", "lee", "bucle")]}
    numeros = {c["id"]: c.get("numero") for c in numerar(m)["cajas"]}
    assert numeros == {"orq": 1, "skill": 2, "lee": 3, "punt": 4, "sub": 5, "disp": None, "gate": None}
    assert "numero" not in m["cajas"][0]  # no toca el original


def test_numerar_los_paralelos_van_seguidos_en_el_orden_del_modelo():
    from modelo import numerar
    m = {"cajas": [_caja(id="orq", tipo="orquestador"), _caja(id="b", tipo="subagente"), _caja(id="a", tipo="subagente")],
         "flechas": [_f("orq", "a", "en_paralelo"), _f("orq", "b", "en_paralelo")]}
    assert [c["numero"] for c in numerar(m)["cajas"]] == [1, 2, 3]


def test_un_nombre_no_lleva_numero_delante():
    errores = validar({"cajas": [_caja(id="e3", tipo="paso", nombre="3 · Lectura"),
                                 _caja(id="e1", tipo="paso", nombre="1-2 · Ingesta"),
                                 _caja(id="ok", tipo="paso", nombre="Lectura", subtitulo="etapa 3")], "flechas": []})
    aviso = "el número lo pone nota.py; la etapa del propio sistema va en el subtítulo"
    assert errores == [f"caja e3: {aviso}", f"caja e1: {aviso}"]
