import re
from pathlib import Path

from extraer_diseno import leer_cabecera

RAIZ = Path(__file__).resolve().parents[1]


def test_cabecera_de_la_skill():
    campos, _ = leer_cabecera((RAIZ / "SKILL.md").read_text(encoding="utf-8"))
    assert campos["name"] == "diagram-it"
    assert 100 < len(campos["description"]) <= 1024


def test_todo_lo_que_cita_existe():
    texto = (RAIZ / "SKILL.md").read_text(encoding="utf-8")
    citados = set(re.findall(r"(?:scripts|referencias)/[\w-]+\.(?:py|md)", texto))
    assert len(citados) >= 7
    assert [c for c in citados if not (RAIZ / c).exists()] == []
