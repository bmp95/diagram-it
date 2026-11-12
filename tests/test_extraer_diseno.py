from pathlib import Path

from extraer_diseno import extraer_diseno, leer_cabecera


def _home_vacio(tmp_path):
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    return home


def _skill_demo(proyecto_min):
    return {"tipo": "skill", "ruta": str(proyecto_min / ".claude" / "skills" / "demo"), "nombre": "demo",
            "plugin_raiz": None}


def test_cabecera_con_comillas_y_linea_del_cuerpo():
    campos, cuerpo = leer_cabecera('---\nname: x\ndescription: "Hola: mundo"\n---\ntexto')
    assert campos == {"name": "x", "description": "Hola: mundo"} and cuerpo == 5


def test_cabecera_con_lista_en_bloque():
    campos, _ = leer_cabecera("---\ntools:\n  - Read\n  - Bash\n---\n")
    assert campos["tools"] == "- Read - Bash"


def test_carpeta_recoge_todas_las_piezas(proyecto_min, tmp_path):
    d = extraer_diseno({"tipo": "carpeta", "ruta": str(proyecto_min), "nombre": "proyecto", "plugin_raiz": None},
                       _home_vacio(tmp_path))
    assert [(a["nombre"], a["modelo"], a["herramientas"]) for a in d["agentes"]] == [("revisor", "haiku", ["Read", "Grep"])]
    assert sorted(s["nombre"] for s in d["skills"]) == ["demo", "otra"]
    assert d["hooks"] == [{"evento": "PostToolUse", "matcher": "Edit|Write", "comando": "python check.py",
                           "fichero": str(proyecto_min / ".claude" / "settings.json")}]
    assert [m["nombre"] for m in d["mcp"]] == ["gmail"]
    assert sorted(Path(m).name for m in d["memoria"]) == ["AGENTS.md", "CLAUDE.md"]
    assert ("demo", "skill") in {(m["texto"], m["tipo"]) for m in d["menciones"]}


def test_skill_menciones_y_ficheros_citados(proyecto_min, tmp_path):
    d = extraer_diseno(_skill_demo(proyecto_min), _home_vacio(tmp_path))
    menciones = {(m["texto"], m["tipo"], m["linea"]) for m in d["menciones"]}
    assert ("revisor", "agente", 7) in menciones
    assert ("otra", "skill", 8) in menciones
    citas = {(c["ruta"], c["existe"], c["linea"]) for c in d["ficheros_citados"]}
    assert citas == {("scripts/limpiar.py", True, 6), ("referencias/guia.md", False, 9)}


def test_la_skill_no_se_menciona_a_si_misma(proyecto_min, tmp_path):
    d = extraer_diseno(_skill_demo(proyecto_min), _home_vacio(tmp_path))
    assert all(m["texto"] != "demo" for m in d["menciones"])


def _carpeta(proyecto_min):
    return {"tipo": "carpeta", "ruta": str(proyecto_min), "nombre": "proyecto", "plugin_raiz": None}


def test_una_cita_existe_si_esta_en_la_raiz_del_objetivo(proyecto_min, tmp_path):
    (proyecto_min / "scripts").mkdir()
    (proyecto_min / "scripts" / "x.py").write_text("", encoding="utf-8")
    agente = proyecto_min / ".claude" / "agents" / "revisor.md"
    agente.write_text(agente.read_text(encoding="utf-8") + "Ejecuta scripts/x.py y lee scripts/falta.py\n",
                      encoding="utf-8")
    d = extraer_diseno(_carpeta(proyecto_min), _home_vacio(tmp_path))
    citas = {(c["ruta"], c["existe"]) for c in d["ficheros_citados"] if c["fichero"] == str(agente)}
    assert citas == {("scripts/x.py", True), ("scripts/falta.py", False)}


def test_los_agentes_de_usuario_solo_salen_si_alguien_los_menciona(proyecto_min, tmp_path):
    home = _home_vacio(tmp_path)
    (home / "agents").mkdir()
    for nombre in ("ajeno", "citado"):
        (home / "agents" / f"{nombre}.md").write_text(f"---\nname: {nombre}\n---\n", encoding="utf-8")
    claude = proyecto_min / "CLAUDE.md"
    claude.write_text(claude.read_text(encoding="utf-8") + "Delega en citado.\n", encoding="utf-8")
    d = extraer_diseno(_carpeta(proyecto_min), home)
    assert sorted(a["nombre"] for a in d["agentes"]) == ["citado", "revisor"]
    assert ("citado", "agente") in {(m["texto"], m["tipo"]) for m in d["menciones"]}
