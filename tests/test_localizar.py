import pytest

from localizar import buscar_sesiones, carpeta_proyecto, localizar


def _skill(base, nombre):
    (base / nombre).mkdir(parents=True)
    (base / nombre / "SKILL.md").write_text(f"---\nname: {nombre}\n---\n", encoding="utf-8")


def _plugin(cache, nombre, version="1.0.0", skills=()):
    raiz = cache / "mercado" / nombre / version
    (raiz / ".claude-plugin").mkdir(parents=True)
    (raiz / ".claude-plugin" / "plugin.json").write_text('{"name": "%s"}' % nombre, encoding="utf-8")
    for s in skills:
        _skill(raiz / "skills", s)
    return raiz


@pytest.fixture
def raices(tmp_path):
    return {"skills": [tmp_path / "skills"], "plugins": tmp_path / "cache", "proyectos": tmp_path / "proyectos"}


def test_skill_en_una_raiz(raices):
    _skill(raices["skills"][0], "demo")
    r = localizar("demo", raices)
    assert (r["tipo"], r["nombre"], r["plugin_raiz"]) == ("skill", "demo", None)


def test_skill_de_plugin_con_prefijo(raices):
    raiz = _plugin(raices["plugins"], "miplug", skills=["aud"])
    r = localizar("miplug:aud", raices)
    assert (r["tipo"], r["ruta"], r["plugin_raiz"]) == ("skill", str(raiz / "skills" / "aud"), str(raiz))


def test_skill_de_plugin_sin_prefijo(raices):
    _plugin(raices["plugins"], "miplug", skills=["aud"])
    assert localizar("aud", raices)["nombre"] == "miplug:aud"


def test_plugin_entero(raices):
    raiz = _plugin(raices["plugins"], "miplug")
    assert localizar("miplug", raices) == {"tipo": "plugin", "ruta": str(raiz), "nombre": "miplug",
                                           "plugin_raiz": str(raiz)}


def test_carpeta(raices, tmp_path):
    assert localizar(str(tmp_path), raices)["tipo"] == "carpeta"


def test_no_encontrado(raices):
    with pytest.raises(FileNotFoundError):
        localizar("nada", raices)


def test_carpeta_proyecto():
    assert carpeta_proyecto(r"D:\Mis notas\Segundo cerebro") == "D--Mis-notas-Segundo-cerebro"
    assert carpeta_proyecto(r"C:\Users\ana\dev\mi-app") == "C--Users-ana-dev-mi-app"


def test_invocaciones_por_comando_y_por_skill(sesion_min):
    proyectos = sesion_min.parent.parent
    [r] = buscar_sesiones({"tipo": "skill", "nombre": "demo"}, proyectos)
    assert r["invocaciones"] == ["2026-11-11T08:00:00.000Z", "2026-11-11T08:00:05.000Z"]
    assert r["ultima"] == "2026-11-11T08:00:05.000Z"
    assert buscar_sesiones({"tipo": "skill", "nombre": "otra"}, proyectos) == []


def test_sesiones_de_una_carpeta(sesion_min):
    proyectos = sesion_min.parent.parent
    [r] = buscar_sesiones({"tipo": "carpeta", "nombre": "demo", "ruta": r"G:\demo"}, proyectos)
    assert r["sesion"] == str(sesion_min)


def test_por_defecto_busca_skills_solo_en_el_proyecto_y_en_claude_home():
    from pathlib import Path

    from localizar import CLAUDE_HOME, raices_por_defecto
    assert raices_por_defecto()["skills"] == [Path.cwd() / ".claude" / "skills", CLAUDE_HOME / "skills"]
