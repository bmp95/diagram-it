import json

import pytest

from nota import componer_nota, main, slug

MODELO = {
    "cajas": [
        {"id": "aud", "tipo": "skill", "nombre": "seo-audit", "certeza": "explicito", "evidencia": ["SKILL.md:1"]},
        {"id": "tec", "tipo": "subagente", "nombre": "seo-technical", "modelo_declarado": "sonnet",
         "certeza": "explicito", "evidencia": ["SKILL.md:21"]},
        {"id": "vis", "tipo": "subagente", "nombre": "seo-visual", "certeza": "explicito", "evidencia": ["SKILL.md:26"]},
    ],
    "flechas": [
        {"origen": "aud", "destino": "tec", "tipo": "en_paralelo", "certeza": "explicito", "evidencia": ["SKILL.md:20"]},
        {"origen": "aud", "destino": "vis", "tipo": "en_paralelo", "certeza": "explicito", "evidencia": ["SKILL.md:20"]},
    ],
    "no_se_sabe": ["Qué especialistas condicionales se lanzan depende del sitio"],
}
TRAZA = {
    "sesion": "s1", "desde": None, "hasta": None,
    "principal": {"modelo": "claude-opus-5", "esfuerzo": "high", "duracion_s": 60, "errores": 0,
                  "tokens": {"entrada": 1, "salida": 2, "cache_lectura": 0, "cache_creacion": 0}},
    "skills": [{"skill": "claude-seo:seo-audit", "ts": "t"}],
    "subagentes": [{"agent_id": "a1", "tipo": "claude-seo:seo-technical", "padre": "principal",
                    "modelo": "claude-sonnet-5", "esfuerzo": "high", "duracion_s": 3729, "errores": 0,
                    "tokens": {"entrada": 1000, "salida": 19695, "cache_lectura": 1080000, "cache_creacion": 1773}}],
}


def test_slug():
    assert slug("claude-seo:seo-audit") == "claude-seo-seo-audit"


def test_nota_completa():
    texto = componer_nota("seo-audit", "2026-11-11", MODELO, TRAZA, "## Resumen\nOrquestador con trabajadores.",
                          ["agentes"], "x.canvas")
    assert texto.startswith("---\ntipo: output\nfecha: 2026-11-11\n")
    assert "Pizarra: [[x.canvas]]" in texto
    assert "```mermaid\nflowchart TD" in texto
    assert "seo-technical · Sonnet 5<br/>1,08 M · 20 k · 62 min" in texto
    assert "| Diseñado y no ejecutado | seo-visual está en el diseño sin condición y no se lanzó |" in texto
    assert "| claude-seo:seo-technical | Sonnet 5 | high | 1,08 M | 20 k | 62 min | 0 |" in texto
    assert "- Qué especialistas condicionales se lanzan depende del sitio" in texto


def test_nota_sin_traza():
    texto = componer_nota("x", "2026-11-11", MODELO, None, "Resumen", ["agentes"])
    assert "sin sesión: solo diseño" in texto
    assert "## Ejecución por agente" not in texto
    assert "No consta: sin sesión no se puede comparar con la ejecución." in texto
    assert "No hay diferencias." not in texto


def _ficheros(tmp_path, modelo):
    (tmp_path / "m.json").write_text(json.dumps(modelo), encoding="utf-8")
    (tmp_path / "t.json").write_text(json.dumps(TRAZA), encoding="utf-8")
    (tmp_path / "a.md").write_text("Resumen", encoding="utf-8")


def test_main_escribe_nota_y_canvas(tmp_path):
    _ficheros(tmp_path, MODELO)
    main(["--objetivo", "seo-audit", "--modelo", str(tmp_path / "m.json"), "--traza", str(tmp_path / "t.json"),
          "--analisis", str(tmp_path / "a.md"), "--salida-dir", str(tmp_path), "--fecha", "2026-11-11"])
    assert (tmp_path / "2026-11-11-diagram-it-seo-audit.md").exists()
    canvas = json.loads((tmp_path / "2026-11-11-diagram-it-seo-audit.canvas").read_text(encoding="utf-8"))
    assert {n["id"] for n in canvas["nodes"]} >= {"aud", "tec", "vis"}


def test_main_rechaza_un_modelo_sin_pruebas(tmp_path):
    malo = {"cajas": [{"id": "a", "tipo": "skill", "nombre": "x", "certeza": "explicito", "evidencia": []}], "flechas": []}
    _ficheros(tmp_path, malo)
    with pytest.raises(SystemExit) as salida:
        main(["--objetivo", "x", "--modelo", str(tmp_path / "m.json"), "--analisis", str(tmp_path / "a.md"),
              "--salida-dir", str(tmp_path)])
    assert salida.value.code == 1
    assert not list(tmp_path.glob("*diagram-it*"))


def test_main_rechaza_una_vista_que_no_existe(tmp_path):
    _ficheros(tmp_path, MODELO)
    with pytest.raises(SystemExit) as salida:
        main(["--objetivo", "x", "--modelo", str(tmp_path / "m.json"), "--analisis", str(tmp_path / "a.md"),
              "--vistas", "mapa", "--salida-dir", str(tmp_path)])
    assert salida.value.code == 2


def test_el_canvas_dibuja_el_sistema_completo_sea_cual_sea_la_vista(tmp_path):
    modelo = {**MODELO, "cajas": MODELO["cajas"] + [
        {"id": "scr", "tipo": "script", "nombre": "limpiar", "certeza": "explicito", "evidencia": ["SKILL.md:3"]}]}
    _ficheros(tmp_path, modelo)
    main(["--objetivo", "seo-audit", "--modelo", str(tmp_path / "m.json"), "--analisis", str(tmp_path / "a.md"),
          "--vistas", "agentes", "--salida-dir", str(tmp_path), "--fecha", "2026-11-11"])
    canvas = json.loads((tmp_path / "2026-11-11-diagram-it-seo-audit.canvas").read_text(encoding="utf-8"))
    assert "scr" in {n["id"] for n in canvas["nodes"]}


def test_la_cabecera_usa_hasta_efectivo_y_lo_explica():
    traza = {**TRAZA, "hasta": None, "hasta_efectivo": "2026-08-19T10:21:00Z"}
    texto = componer_nota("x", "2026-11-11", MODELO, traza, "Resumen", ["agentes"])
    assert "→ 2026-08-19T10:21:00Z, ventana cerrada en la primera pausa larga)" in texto
    assert "→ fin" not in texto


def test_la_cabecera_usa_desde_efectivo():
    traza = {**TRAZA, "desde": None, "desde_efectivo": "2026-08-19T10:00:00Z"}
    texto = componer_nota("x", "2026-11-11", MODELO, traza, "Resumen", ["agentes"])
    assert "(2026-08-19T10:00:00Z →" in texto


def test_la_nota_avisa_de_la_vista_recortada():
    cajas = [{"id": f"s{i}", "tipo": "subagente", "nombre": f"s{i}", "certeza": "explicito", "evidencia": ["f:1"]}
             for i in range(15)]
    texto = componer_nota("x", "2026-11-11", {"cajas": cajas, "flechas": []}, None, "R", ["agentes"])
    assert "> Vista recortada: 4 cajas agrupadas en «+4 más». Agrupa en el modelo para verlas todas." in texto
    assert "Vista recortada" not in componer_nota("x", "2026-11-11", MODELO, None, "R", ["agentes"])


def _lanzar(tmp_path, *extra, analisis=None):
    main(["--objetivo", "seo-audit", "--modelo", str(tmp_path / "m.json"), "--traza", str(tmp_path / "t.json"),
          "--analisis", str(analisis or tmp_path / "a.md"), "--salida-dir", str(tmp_path / "out"),
          "--fecha", "2026-11-11", *extra])


def test_repetir_el_mismo_dia_crea_el_siguiente_nombre_libre(tmp_path):
    _ficheros(tmp_path, MODELO)
    _lanzar(tmp_path)
    primera = tmp_path / "out" / "2026-11-11-diagram-it-seo-audit.canvas"
    primera.write_text("anotado a mano", encoding="utf-8")
    _lanzar(tmp_path)
    _lanzar(tmp_path)
    salida = tmp_path / "out"
    assert primera.read_text(encoding="utf-8") == "anotado a mano"
    for sufijo in ("-2", "-3"):
        assert (salida / f"2026-11-11-diagram-it-seo-audit{sufijo}.md").exists()
        assert (salida / f"2026-11-11-diagram-it-seo-audit{sufijo}.canvas").exists()
    assert "[[2026-11-11-diagram-it-seo-audit-2.canvas]]" in (
        salida / "2026-11-11-diagram-it-seo-audit-2.md").read_text(encoding="utf-8")


def test_sobrescribir_pisa_los_primeros(tmp_path):
    _ficheros(tmp_path, MODELO)
    _lanzar(tmp_path)
    primera = tmp_path / "out" / "2026-11-11-diagram-it-seo-audit.canvas"
    primera.write_text("anotado a mano", encoding="utf-8")
    _lanzar(tmp_path, "--sobrescribir")
    assert primera.read_text(encoding="utf-8") != "anotado a mano"
    assert len(list((tmp_path / "out").iterdir())) == 2


def test_un_analisis_que_no_existe_no_deja_ficheros(tmp_path):
    _ficheros(tmp_path, MODELO)
    with pytest.raises(FileNotFoundError):
        _lanzar(tmp_path, analisis=tmp_path / "no-existe.md")
    assert not (tmp_path / "out").exists() or not list((tmp_path / "out").iterdir())


def test_los_agentes_llevan_su_numero_en_vistas_y_tablas():
    texto = componer_nota("seo-audit", "2026-11-11", MODELO, TRAZA, "R", ["agentes"])
    assert 'n_aud[["1 · seo-audit · Opus 5<br/>skill · invocada ×1"]]' in texto
    assert "2 · seo-technical · Sonnet 5<br/>1,08 M" in texto
    assert "| Nº | Agente | Modelo | Esfuerzo | Entrada | Salida | Duración | Errores |" in texto
    assert "| — | principal | Opus 5 |" in texto  # el modelo no tiene caja de orquestador
    assert "| 2 | claude-seo:seo-technical | Sonnet 5 |" in texto
    assert "- **2 · seo-technical** (explicito): SKILL.md:21" in texto


def test_la_fila_principal_lleva_el_numero_del_orquestador():
    orq = {"id": "orq", "tipo": "orquestador", "nombre": "Sesión principal", "certeza": "explicito", "evidencia": ["f:1"]}
    modelo = {**MODELO, "cajas": [orq] + MODELO["cajas"],
              "flechas": [{"origen": "orq", "destino": "aud", "tipo": "invoca", "certeza": "deducido"}] + MODELO["flechas"]}
    texto = componer_nota("seo-audit", "2026-11-11", modelo, TRAZA, "R", ["agentes"])
    assert "| 1 | principal | Opus 5 |" in texto and "| 3 | claude-seo:seo-technical |" in texto


def test_el_canvas_lleva_los_mismos_numeros(tmp_path):
    _ficheros(tmp_path, MODELO)
    _lanzar(tmp_path)
    canvas = json.loads((tmp_path / "out" / "2026-11-11-diagram-it-seo-audit.canvas").read_text(encoding="utf-8"))
    textos = {n["id"]: n.get("text", "") for n in canvas["nodes"]}
    assert textos["aud"].startswith("1 · seo-audit") and textos["tec"].startswith("2 · seo-technical")


def test_la_nota_trae_la_leyenda_antes_de_las_vistas():
    texto = componer_nota("seo-audit", "2026-11-11", MODELO, TRAZA, "R", ["agentes"])
    assert texto.index("## Leyenda") < texto.index("## Vista de agentes")
    trozo = texto[texto.index("## Leyenda"):texto.index("## Vista de agentes")]
    assert "```mermaid\nflowchart LR" in trozo
    assert "Nº · agente · modelo<br/>entrada · salida · duración" in trozo
    assert "Diferencia entre diseño y ejecución" in trozo  # seo-visual no se lanzó
    assert "Persona" not in trozo
    assert "Flechas: gruesa, en paralelo." in trozo
    assert "El número es el orden de ejecución de cada agente" in trozo


def test_sin_salida_dir_escribe_en_diagram_it_del_directorio_actual(tmp_path, monkeypatch):
    _ficheros(tmp_path, MODELO)
    monkeypatch.chdir(tmp_path)
    main(["--objetivo", "seo-audit", "--modelo", "m.json", "--analisis", "a.md", "--fecha", "2026-11-11"])
    assert (tmp_path / "diagram-it" / "2026-11-11-diagram-it-seo-audit.md").exists()
