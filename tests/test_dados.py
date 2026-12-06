"""Dados do pacote: rubrica, léxico, área segura, requires-python e install.sh."""

import os
import re

from conftest import RAIZ, SKILLS, ler_json

RUBRICA = ler_json("ig-perfil/rubrica.json")
LEX = ler_json("ig-humano/cliches.json")


# ---------- rubrica.json ----------

def test_rubrica_tem_12_itens_somando_100_com_pesos_positivos():
    assert len(RUBRICA["items"]) == 12
    assert RUBRICA["total"] == 100
    assert sum(item["points"] for item in RUBRICA["items"]) == 100
    assert all(item["points"] > 0 for item in RUBRICA["items"])
    assert len({item["id"] for item in RUBRICA["items"]}) == 12


# ---------- cliches.json ----------

def test_lexico_tem_192_termos_como_documentado():
    """words + phrases = 192. O README e o SKILL.md de ig-humano diziam
    'cerca de 190'; o número exato é 192 e a documentação foi corrigida
    para ele, não o contrário."""
    n = len(LEX["words"]) + len(LEX["phrases"])
    assert n == 192, n
    assert "192" in (RAIZ / "README.md").read_text(encoding="utf-8")
    assert "192" in (SKILLS / "ig-humano" / "SKILL.md").read_text(encoding="utf-8")


def test_lexico_contagens_secundarias_batem_com_a_documentacao():
    assert len(LEX["invisible"]) == 18
    assert len(LEX["typographic"]) == 11
    assert len(LEX["structures"]) == 16
    skill = " ".join((SKILLS / "ig-humano" / "SKILL.md").read_text(encoding="utf-8").split())
    assert "18 classes de caractere invisível" in skill
    assert "11 trocas tipográficas" in skill
    assert "16 vícios de estrutura" in skill


# ---------- área segura ----------

def numeros_area_segura(texto):
    """Os quatro números que definem a área segura de texto em 1080x1920."""
    return {
        "y_topo": re.search(r"y=(\d+)", texto).group(1),
        "y_base": re.search(r"y=\d+ e y=(\d+)", texto).group(1),
        "laterais": re.search(r"(\d+) pixels livres de cada lado", texto).group(1),
        "direita_baixo": re.search(r"(\d+) pixels da\s+direita", texto).group(1),
    }


def test_area_segura_e_a_mesma_em_reel_e_stories():
    """y=269..1248, 65px laterais e 130px na direita inferior, idênticos
    nas duas skills. O ig-stories já citava os três primeiros e omitia os
    130px; a omissão foi corrigida no SKILL.md, não no teste."""
    reel = numeros_area_segura((SKILLS / "ig-reel" / "SKILL.md").read_text(encoding="utf-8"))
    stories = numeros_area_segura((SKILLS / "ig-stories" / "SKILL.md").read_text(encoding="utf-8"))
    assert reel == {"y_topo": "269", "y_base": "1248", "laterais": "65", "direita_baixo": "130"}
    assert stories == reel


# ---------- requires-python e install.sh ----------

def test_pyproject_exige_python_3_10_ou_mais():
    texto = (RAIZ / "pyproject.toml").read_text(encoding="utf-8")
    assert 'requires-python = ">=3.10"' in texto
    assert "pytest" in texto


def test_requires_python_declarado_no_readme_e_no_workflow():
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    assert "requires-python" in readme and "Python 3.10" in readme
    workflow = (RAIZ / ".github" / "workflows" / "testes.yml").read_text(encoding="utf-8")
    assert "requires-python" in workflow and "3, 10" in workflow


def test_install_sh_existe_e_e_executavel():
    caminho = RAIZ / "install.sh"
    assert caminho.is_file()
    assert os.access(caminho, os.X_OK)
    texto = caminho.read_text(encoding="utf-8")
    assert "3, 10" in texto and "pytest" in texto and "SKILL.md" in texto
