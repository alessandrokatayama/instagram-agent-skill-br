"""Correções da validação de 07/12/2026 (versão 1.3.1).

Cada teste aqui é um erro que existia na 1.3.0. Se um deles falhar, o erro voltou.
"""

import json
import re
import subprocess

import pytest

from conftest import RAIZ, SKILLS, carregar, rodar

anuncios = carregar("ig-anuncios/anuncios.py")
importar = carregar("ig-auditoria/importar.py")
exportar = carregar("ig-plano/exportar.py")

NUMEROS = [
    # brasileiro
    ("R$ 18.000", 18000), ("1.234,56", 1234.56), ("0,45", 0.45), ("18,2", 18.2),
    ("48 mil", 48000), ("1,2 mi", 1_200_000), ("1.500", 1500), ("0,452", 0.452),
    # inglês: antes saíam mil vezes menores
    ("1,234.56", 1234.56), ("1,234", 1234), ("12,500,000", 12_500_000),
    ("0.45", 0.45), ("1.5k", 1500), ("US$ 1,234.50", 1234.5),
]


@pytest.mark.parametrize("modulo", [anuncios, importar], ids=["anuncios", "importar"])
@pytest.mark.parametrize("texto,valor", NUMEROS)
def test_numeros_em_portugues_e_em_ingles(modulo, texto, valor):
    assert modulo.to_num(texto) == pytest.approx(valor)


def test_export_de_anuncios_em_ingles_da_os_mesmos_numeros(arquivo):
    """Compara campo a campo: na 1.3.0 gasto e impressões saíam mil vezes
    menores juntos e o CPM batia por coincidência."""
    br = arquivo("Campanha\tGasto\tImpressões\tCliques\tResultados\n"
                 "A\tR$ 1.234,56\t100.000\t1.000\t10\n", nome="br.tsv")
    en = arquivo('Campaign,Spend,Impressions,Clicks,Results\n'
                 'A,"1,234.56","100,000","1,000",10\n', nome="en.csv")
    a = anuncios.analisar(anuncios.ler_export(str(br))[0])[0]
    b = anuncios.analisar(anuncios.ler_export(str(en))[0])[0]
    for campo in ("gasto", "impressoes", "cliques", "cpm", "cpc", "custo_por_resultado"):
        assert a[campo] == pytest.approx(b[campo]), campo
    assert b["gasto"] == pytest.approx(1234.56)
    assert b["cpc"] == pytest.approx(1.23)


def test_insights_em_ingles_dao_as_views_certas(arquivo):
    p = arquivo('Post,Views,Reach,Shares\nA,"1,234",1000,12\nB,500,400,1\n', nome="i.csv")
    posts, _ = importar.ler(str(p))
    assert sorted(x["views"] for x in posts) == [500, 1234]


def test_coluna_seguidores_e_reconhecida():
    mapa = importar.mapear_colunas(["Post", "Visualizações", "Alcance", "Seguidores"])
    assert mapa.get("seguidores_ganhos") == 3


def test_taxas_saem_com_virgula(arquivo):
    p = arquivo("Post\tVisualizações\tAlcance\tCompartilhamentos\nA\t1000\t2000\t3\n", nome="t.tsv")
    r = rodar("ig-auditoria/importar.py", p)
    assert r.returncode == 0, r.stderr
    assert "0,0015" in r.stdout and "0.0015" not in r.stdout


# ---------- calendário ----------

def ics(titulo="Reel de teste"):
    itens = [exportar.normalizar({"data": "2026-12-24", "hora": "21:00", "formato": "REEL",
                                  "titulo": titulo}, 0)[0]]
    return exportar.para_ics({"conta": "@x"}, itens)


def test_ics_tem_vtimezone_para_o_tzid_usado():
    texto = ics()
    usados = set(re.findall(r";TZID=([^:;]+):", texto))
    definidos = set(re.findall(r"\r\nTZID:([^\r]+)", texto))
    assert usados and usados <= definidos
    assert "TZOFFSETTO:-0300" in texto


def test_ics_dobra_linhas_longas_sem_cortar_acento():
    titulo = "Um título bem comprido com acentuação çãõé " * 4
    bruto = ics(titulo).encode("utf-8")
    assert max(len(l) for l in bruto.split(b"\r\n")) <= 75
    desdobrado = bruto.decode("utf-8").replace("\r\n ", "")
    assert exportar.escapar_ics("REEL " + titulo.strip()) in desdobrado


def test_dobrar_linha_curta_nao_muda():
    assert exportar.dobrar("SUMMARY:curto") == "SUMMARY:curto"


# ---------- pacote ----------

def test_todos_os_scripts_sao_executaveis():
    saida = subprocess.run(["git", "ls-files", "-s", "skills"], cwd=RAIZ,
                           capture_output=True, text=True)
    if saida.returncode != 0:
        pytest.skip("fora de um repositório git")
    sem_exec = [l.split("\t")[1] for l in saida.stdout.splitlines()
                if l.endswith(".py") and not l.startswith("100755")]
    assert not sem_exec, f"sem permissão de execução: {sem_exec}"


def test_contagem_de_skills_bate_em_todo_lugar():
    n = len([p for p in SKILLS.iterdir() if p.is_dir()])
    por_extenso = {16: "Dezesseis"}[n]
    for arq in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
        texto = (RAIZ / arq).read_text(encoding="utf-8")
        assert por_extenso in texto, arq
        assert not re.search(r"(?i)\b(?:treze|catorze|quatorze)\b", texto), arq
    contas = (SKILLS / "ig-contas" / "SKILL.md").read_text(encoding="utf-8")
    assert f"outras {n - 1} skills" in contas


def test_versao_igual_no_plugin_e_no_pyproject():
    plugin = json.loads((RAIZ / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    pyproject = re.search(r'^version = "([^"]+)"', (RAIZ / "pyproject.toml").read_text(encoding="utf-8"), re.M)
    assert plugin == pyproject.group(1)
    assert f"## {plugin}" in (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8")
