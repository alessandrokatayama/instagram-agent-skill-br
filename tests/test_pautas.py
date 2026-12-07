"""Caçador de pautas (ig-viral/pautas.py): TSV coletado e export.

O fluxo principal é o manual: reels achados no Inspiração/Edits, anotados
no TSV coletado (conta, seguidores, mediana, views, gancho) e ranqueados
pelo múltiplo sobre a mediana de cada conta. O export do Meta Business
Suite entra como segunda opção, detectado pelo cabeçalho.
"""

import datetime
import json

import pytest

from conftest import carregar, rodar

pautas = carregar("ig-viral/pautas.py")

HOJE = datetime.date.today()


def dia(dias_atras):
    return (HOJE - datetime.timedelta(days=dias_atras)).strftime("%d/%m/%Y")


# Export no formato do Meta Business Suite, com datas relativas a hoje:
# mediana 3.500; os dois últimos estouram (14,3x e 17,1x), um recente e um velho.
EXPORT = (
    "post\tvisualizacoes\talcance\tcompartilhamentos\tseguidores_ganhos\tretencao_3s\tformato\tdata_publicacao\n"
    f"Post antigo que explodiu\t60.000\t90.000\t10\t5\t30%\tReel\t{dia(60)}\n"
    f"Post recente que explodiu\t50.000\t80.000\t9\t4\t31%\tReel\t{dia(5)}\n"
    f"Post normal A\t4.000\t6.000\t2\t1\t32%\tCarrossel\t{dia(10)}\n"
    f"Post normal B\t3.000\t5.000\t2\t1\t33%\tReel\t{dia(20)}\n"
    f"Post normal C\t2.000\t4.000\t1\t0\t34%\tImagem\t{dia(40)}\n"
    f"Post normal D\t1.000\t2.000\t1\t0\t35%\tCarrossel\t{dia(70)}\n"
)


# ---------- fluxo principal: TSV coletado (a semente) ----------

def test_semente_ranqueia_pelo_multiplo_da_propria_conta():
    r = rodar("ig-viral/pautas.py", "--exemplo", "--json")
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["fonte"] == "coletados"
    assert d["total_posts"] == 10
    assert len(d["resultados"]) == 3                     # só os acima de 3x
    primeiro, segundo, terceiro = d["resultados"]
    assert primeiro["conta"] == "@doces_bia"             # 41 mil / 3 mil = 13,7x
    assert primeiro["multiplo"] == pytest.approx(41 / 3, rel=0.01)
    assert primeiro["mediana"] == 3000
    assert segundo["conta"] == "@bolo_da_nina"           # 26 mil / 2 mil = 13x
    assert terceiro["conta"] == "@confeitaria_ana"       # 96 mil / 11 mil = 8,7x
    assert terceiro["views"] == 96000                    # view bruta maior, múltiplo menor


def test_semente_nomeia_a_formula_do_gancho():
    r = rodar("ig-viral/pautas.py", "--exemplo", "--json")
    d = json.loads(r.stdout)
    formulas = {x["conta"]: x["formula"] for x in d["resultados"]}
    assert formulas["@doces_bia"] == "Confissão de Custo"
    assert formulas["@bolo_da_nina"] == "Rouba Isso"
    assert formulas["@confeitaria_ana"] == "Ninguém Te Conta"
    assert [n for n, _ in d["em_comum"]["formulas"]] == [
        "Confissão de Custo", "Rouba Isso", "Ninguém Te Conta"]


def test_min_multiplo_corta_e_amplia():
    r = rodar("ig-viral/pautas.py", "--exemplo", "--json", "--min-multiplo", "2")
    assert len(json.loads(r.stdout)["resultados"]) == 5   # entram os de 2,3x e 2,6x
    r = rodar("ig-viral/pautas.py", "--exemplo", "--json", "--min-multiplo", "20")
    assert json.loads(r.stdout)["resultados"] == []


def test_semente_rotulada_e_sem_veredito():
    r = rodar("ig-viral/pautas.py", "--exemplo")
    assert r.returncode == 0
    assert "SEMENTE — exemplo fictício, teste do pipeline, não medição" in r.stdout
    assert "veredito" not in r.stdout.lower()
    d = json.loads(rodar("ig-viral/pautas.py", "--exemplo", "--json").stdout)
    assert d["semente"] is True
    assert d["aviso_semente"] == "SEMENTE — exemplo fictício, teste do pipeline, não medição"


def test_dias_no_coletado_avisa_e_nao_filtra():
    r = rodar("ig-viral/pautas.py", "--exemplo", "--dias", "30")
    assert r.returncode == 0
    assert "sem datas parseáveis" in r.stdout
    assert "3 reel(s) acima de 3,0x" in r.stdout          # nada foi filtrado


def test_formato_no_coletado_avisa_e_ranqueia_tudo():
    r = rodar("ig-viral/pautas.py", "--exemplo", "--formato", "reel")
    assert r.returncode == 0
    assert "sem coluna de formato" in r.stdout
    assert "3 reel(s) acima de 3,0x" in r.stdout


def test_json_tem_a_forma_completa():
    d = json.loads(rodar("ig-viral/pautas.py", "--exemplo", "--json").stdout)
    assert set(d) == {"semente", "fonte", "arquivo", "conta", "mediana_views",
                      "min_multiplo", "formato", "dias", "total_posts",
                      "resultados", "em_comum", "avisos", "aviso_semente"}
    assert set(d["resultados"][0]) == {"conta", "titulo", "views", "mediana",
                                        "multiplo", "idade_dias", "data", "formato",
                                        "formula", "formula_id", "nota_gancho",
                                        "veredito_gancho"}
    assert set(d["em_comum"]) == {"formulas", "sem_formula"}


def test_erro_sem_arquivo_explica_os_dois_fluxos():
    r = rodar("ig-viral/pautas.py")
    assert r.returncode == 2
    assert "Meta Business Suite" in r.stderr
    assert "--exemplo" in r.stderr
    assert "Inspiração" in r.stderr


def test_detectar_pelo_cabecalho(arquivo):
    coletado = arquivo("conta\tseguidores\tmediana\tviews\tgancho\n@a\t1 mil\t100\t500\tx\n",
                       nome="c.tsv")
    assert pautas.detectar(str(coletado)) == "coletados"
    export = arquivo("post\tvisualizacoes\nA\t1000\n", nome="e.tsv")
    assert pautas.detectar(str(export)) == "export"
    estranho = arquivo("nome\tvalor\nA\t1\n", nome="x.tsv")
    assert pautas.detectar(str(estranho)) is None


def test_sem_ig_reel_a_formula_some_com_aviso(tmp_path):
    assert pautas.carregar_formulas(str(tmp_path / "ganchos.json")) is None
    assert pautas.classificar("Ninguém te conta nada", None) == (None, "sem fórmula")


def test_reserva_minima_sem_swipe(arquivo):
    linhas = pautas.ler_coletados_minimo(
        str(arquivo("conta\tseguidores\tmediana\tviews\tgancho\n@a\t1 mil\t100\t500\tx\n",
                    nome="min.tsv")))
    assert len(linhas) == 1 and linhas[0]["views"] == 500 and linhas[0]["median"] == 100


# ---------- entrada secundária: export do Meta Business Suite ----------

def test_export_usa_a_mediana_da_propria_conta(arquivo):
    p = arquivo(EXPORT, nome="insights.tsv")
    d = json.loads(rodar("ig-viral/pautas.py", "--de", str(p), "--json").stdout)
    assert d["fonte"] == "export"
    assert d["mediana_views"] == 3500
    assert len(d["resultados"]) == 2
    assert d["resultados"][0]["multiplo"] == pytest.approx(60000 / 3500, rel=0.01)
    assert d["resultados"][1]["multiplo"] == pytest.approx(50000 / 3500, rel=0.01)


def test_export_filtra_por_dias(arquivo):
    p = arquivo(EXPORT, nome="insights2.tsv")
    d = json.loads(rodar("ig-viral/pautas.py", "--de", str(p), "--dias", "30", "--json").stdout)
    assert len(d["resultados"]) == 1
    assert d["resultados"][0]["titulo"] == "Post recente que explodiu"
    assert d["resultados"][0]["idade_dias"] == 5


def test_export_filtra_por_formato(arquivo):
    p = arquivo(EXPORT, nome="insights3.tsv")
    d = json.loads(rodar("ig-viral/pautas.py", "--de", str(p), "--formato", "carrossel",
                         "--min-multiplo", "0.2", "--json").stdout)
    assert len(d["resultados"]) == 2
    assert {x["formato"] for x in d["resultados"]} == {"carrossel"}


def test_export_sem_coluna_de_formato_avisa(arquivo):
    sem_formato = EXPORT.replace("\tformato\t", "\t").replace("\tReel\t", "\t").replace(
        "\tCarrossel\t", "\t").replace("\tImagem\t", "\t")
    p = arquivo(sem_formato, nome="insights4.tsv")
    r = rodar("ig-viral/pautas.py", "--de", str(p), "--formato", "reel")
    assert "sem coluna de formato" in r.stdout
    assert "2 reel(s) acima de 3,0x" in r.stdout


def test_export_sem_datas_nao_filtra_por_idade(arquivo):
    sem_data = "\n".join(l.split("\t")[0] + "\t" + "\t".join(l.split("\t")[1:-1])
                         for l in EXPORT.strip().split("\n"))
    p = arquivo(sem_data + "\n", nome="insights5.tsv")
    r = rodar("ig-viral/pautas.py", "--de", str(p), "--dias", "30")
    assert "sem datas parseáveis" in r.stdout
    assert "2 reel(s) acima de 3,0x" in r.stdout


# ---------- --conta e --saida ----------

def test_conta_grava_pautas_md(base_contas):
    r = rodar("ig-contas/contas.py", "criar", "lia", "--arroba", "@lia",
              env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    r = rodar("ig-viral/pautas.py", "--exemplo", "--conta", "lia",
              env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    md = base_contas / "contas" / "lia" / "pautas.md"
    assert md.exists()
    texto = md.read_text(encoding="utf-8")
    assert "SEMENTE — exemplo fictício, teste do pipeline, não medição" in texto
    assert "13,7x" in texto and "@doces_bia" in texto


def test_conta_inexistente_e_erro(base_contas):
    r = rodar("ig-viral/pautas.py", "--exemplo", "--conta", "nao-existe",
              env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 2
    assert "não encontrada" in r.stderr


def test_sem_conta_nao_grava_nada(base_contas, tmp_path):
    r = rodar("ig-viral/pautas.py", "--exemplo", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0
    assert not list(base_contas.rglob("pautas.md"))


def test_saida_grava_o_mesmo_que_imprime(tmp_path):
    destino = tmp_path / "saida.txt"
    r = rodar("ig-viral/pautas.py", "--exemplo", "--saida", str(destino))
    assert r.returncode == 0
    assert "SEMENTE — exemplo fictício" in destino.read_text(encoding="utf-8")
    assert "13,7x" in destino.read_text(encoding="utf-8")
