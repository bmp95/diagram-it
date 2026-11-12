import json

from extraer_ejecucion import dominios, extraer_ejecucion, main


def test_dominios_ignora_las_url_rotas():
    assert dominios("ver https://[roto y https://docs.example.com/guia/1") == {"docs.example.com"}


def test_principal_modelo_esfuerzo_y_sin_sinteticos(sesion_min):
    p = extraer_ejecucion(sesion_min)["principal"]
    assert (p["modelo"], p["esfuerzo"]) == ("claude-opus-5", "high")
    assert p["duracion_s"] == 3600


def test_tokens_separados(sesion_min):
    tokens = extraer_ejecucion(sesion_min)["principal"]["tokens"]
    assert tokens == {"entrada": 15, "salida": 25, "cache_lectura": 1000, "cache_creacion": 100}


def test_skill_invocada(sesion_min):
    skills = extraer_ejecucion(sesion_min)["skills"]
    assert [(s["skill"], s["ts"]) for s in skills] == [("demo", "2026-11-11T08:00:05.000Z")]


def test_subagente_enlazado_con_su_llamada(sesion_min):
    [a] = extraer_ejecucion(sesion_min)["subagentes"]
    assert (a["tipo"], a["padre"], a["profundidad"], a["modelo"], a["esfuerzo"]) == \
        ("revisor", "principal", 1, "claude-haiku-5-5", "low")
    assert a["duracion_s"] == 600
    assert a["tokens"]["entrada"] == 300 and a["herramientas"] == {"Read": 1}


def test_accesos_por_herramienta_y_dominio(sesion_min):
    accesos = extraer_ejecucion(sesion_min)["principal"]["accesos"]
    assert {"herramienta": "Bash", "dominio": "docs.example.com", "veces": 1} in accesos
    assert {"herramienta": "mcp__claude-in-chrome__navigate", "dominio": "docs.example.com", "veces": 1} in accesos


def test_errores_de_herramienta(sesion_min):
    assert extraer_ejecucion(sesion_min)["principal"]["errores"] == 1


def test_ventana_desde_deja_fuera_lo_anterior(sesion_min):
    t = extraer_ejecucion(sesion_min, desde="2026-11-11T08:00:30")
    assert t["skills"] == []
    assert len(t["subagentes"]) == 1


def test_ventana_hasta_deja_fuera_el_subagente_lanzado_despues(sesion_min):
    t = extraer_ejecucion(sesion_min, hasta="2026-11-11T08:00:30")
    assert t["subagentes"] == [] and t["fuera_de_ventana"] == 1


def test_tokens_una_vez_por_mensaje(tmp_path):
    sesion = tmp_path / "proyectos" / "G--demo" / "s2.jsonl"
    uso = {"input_tokens": 10, "output_tokens": 3}
    registros = [
        {"type": "assistant", "timestamp": "2026-11-11T08:00:00.000Z", "effort": "high",
         "message": {"id": "msg_1", "model": "claude-opus-5", "usage": uso,
                     "content": [{"type": "tool_use", "id": "toolu_1", "name": "Bash", "input": {}}]}},
        {"type": "assistant", "timestamp": "2026-11-11T08:00:01.000Z", "effort": "high",
         "message": {"id": "msg_1", "model": "claude-opus-5", "usage": uso,
                     "content": [{"type": "tool_use", "id": "toolu_2", "name": "Read", "input": {}}]}},
    ]
    sesion.parent.mkdir(parents=True)
    sesion.write_text("\n".join(json.dumps(r) for r in registros) + "\n", encoding="utf-8")
    p = extraer_ejecucion(sesion)["principal"]
    assert p["tokens"] == {"entrada": 10, "salida": 3, "cache_lectura": 0, "cache_creacion": 0}
    assert p["herramientas"] == {"Bash": 1, "Read": 1}


def test_usage_creciente_toma_el_maximo(tmp_path):
    sesion = tmp_path / "proyectos" / "G--demo" / "s3.jsonl"
    salidas = [4, 4, 415]
    registros = [
        {"type": "assistant", "timestamp": f"2026-11-11T08:00:0{i}.000Z", "effort": "high",
         "message": {"id": "msg_2", "model": "claude-opus-5",
                     "usage": {"input_tokens": 2, "output_tokens": s},
                     "content": [{"type": "tool_use", "id": f"toolu_{i}", "name": "Bash", "input": {}}]}}
        for i, s in enumerate(salidas)
    ]
    sesion.parent.mkdir(parents=True)
    sesion.write_text("\n".join(json.dumps(r) for r in registros) + "\n", encoding="utf-8")
    p = extraer_ejecucion(sesion)["principal"]
    assert p["tokens"] == {"entrada": 2, "salida": 415, "cache_lectura": 0, "cache_creacion": 0}


def test_cli_escribe_json(sesion_min, tmp_path):
    salida = tmp_path / "t.json"
    main([str(sesion_min), "-o", str(salida)])
    assert len(json.loads(salida.read_text(encoding="utf-8"))["subagentes"]) == 1


def _sesion_con_hueco(tmp_path):
    sesion = tmp_path / "proyectos" / "G--demo" / "s4.jsonl"
    registros = [
        {"type": "assistant", "timestamp": ts, "effort": "high",
         "message": {"id": f"msg_{i}", "model": "claude-opus-5", "usage": {"output_tokens": 100},
                     "content": []}}
        for i, ts in enumerate(["2026-11-11T08:00:00.000Z", "2026-11-11T08:10:00.000Z", "2026-11-11T11:00:00.000Z"])
    ]
    sesion.parent.mkdir(parents=True)
    sesion.write_text("\n".join(json.dumps(r) for r in registros) + "\n", encoding="utf-8")
    return sesion


def test_desde_sin_hasta_cierra_la_ventana_en_el_primer_hueco(tmp_path):
    t = extraer_ejecucion(_sesion_con_hueco(tmp_path), desde="2026-11-11T08:00:00")
    assert t["hasta"] is None and t["hasta_efectivo"] == "2026-11-11T08:10:00.000Z"
    assert t["principal"]["tokens"]["salida"] == 200
    assert t["principal"]["duracion_s"] == 600


def test_hueco_min_ajustable(tmp_path):
    t = extraer_ejecucion(_sesion_con_hueco(tmp_path), desde="2026-11-11T08:00:00", hueco_min=300)
    assert t["principal"]["tokens"]["salida"] == 300


def test_sin_desde_ni_hasta_toma_el_ultimo_tramo_continuo(tmp_path):
    t = extraer_ejecucion(_sesion_con_hueco(tmp_path))
    assert t["desde_efectivo"] == "2026-11-11T11:00:00.000Z" and t["hasta_efectivo"] is None
    assert t["principal"]["tokens"]["salida"] == 100


def test_entera_toma_toda_la_sesion(tmp_path):
    t = extraer_ejecucion(_sesion_con_hueco(tmp_path), entera=True)
    assert t["desde_efectivo"] is None and t["principal"]["tokens"]["salida"] == 300


def test_sin_salto_no_hay_desde_efectivo(sesion_min):
    t = extraer_ejecucion(sesion_min, hueco_min=600)
    assert t["desde_efectivo"] is None and t["principal"]["duracion_s"] == 3600


def test_con_desde_no_se_busca_el_ultimo_tramo(tmp_path):
    t = extraer_ejecucion(_sesion_con_hueco(tmp_path), desde="2026-11-11T08:00:00")
    assert t["desde_efectivo"] is None


def test_dominios_descarta_la_basura():
    texto = "https://$t/x https://(guia https://%1 https://docs.example.com/a http://localhost:3000/"
    assert dominios(texto) == {"docs.example.com", "localhost:3000"}


def test_las_herramientas_que_solo_escriben_no_cuentan_accesos(tmp_path):
    sesion = tmp_path / "proyectos" / "G--demo" / "s5.jsonl"
    escribir = {"type": "tool_use", "id": "toolu_W", "name": "Write",
                "input": {"file_path": "a.md", "content": "https://docs.example.com/guia/1"}}
    registro = {"type": "assistant", "timestamp": "2026-11-11T08:00:00.000Z",
                "message": {"model": "claude-opus-5", "usage": {}, "content": [escribir]}}
    sesion.parent.mkdir(parents=True)
    sesion.write_text(json.dumps(registro) + "\n", encoding="utf-8")
    p = extraer_ejecucion(sesion)["principal"]
    assert p["accesos"] == [] and p["herramientas"] == {"Write": 1}


def test_agent_y_skill_no_cuentan_accesos_por_las_url_del_prompt(tmp_path):
    sesion = tmp_path / "proyectos" / "G--demo" / "s6.jsonl"
    usos = [{"type": "tool_use", "id": "toolu_G", "name": "Agent",
             "input": {"subagent_type": "x", "prompt": "mira https://docs.example.com/guia/1"}},
            {"type": "tool_use", "id": "toolu_K", "name": "Skill", "input": {"skill": "s", "args": "https://a.io/x"}},
            {"type": "tool_use", "id": "toolu_B", "name": "Bash", "input": {"command": "curl https://a.io/x"}}]
    registro = {"type": "assistant", "timestamp": "2026-11-11T08:00:00.000Z",
                "message": {"model": "claude-opus-5", "usage": {}, "content": usos}}
    sesion.parent.mkdir(parents=True)
    sesion.write_text(json.dumps(registro) + "\n", encoding="utf-8")
    accesos = extraer_ejecucion(sesion)["principal"]["accesos"]
    assert accesos == [{"herramienta": "Bash", "dominio": "a.io", "veces": 1}]
