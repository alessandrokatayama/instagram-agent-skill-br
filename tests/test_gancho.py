"""Nota do gancho (ig-reel/gancho.py) e as 26 fórmulas (ig-reel/ganchos.json)."""

import json
import re

import pytest

from conftest import carregar, ler_json, rodar

gancho = carregar("ig-reel/gancho.py")
DADOS = ler_json("ig-reel/ganchos.json")


# ---------- ganchos.json ----------

def test_tem_26_formulas_com_ids_de_1_a_26():
    assert sorted(h["id"] for h in DADOS["hooks"]) == list(range(1, 27))


def test_ordem_de_classificacao_cobre_todas_uma_vez():
    assert sorted(DADOS["classify_order"]) == list(range(1, 27))


@pytest.mark.parametrize("campo", ["name", "template", "example", "on_screen", "best_for", "trap", "match"])
def test_toda_formula_tem_todos_os_campos(campo):
    for h in DADOS["hooks"]:
        assert h.get(campo, "").strip(), f"fórmula {h['id']} sem {campo}"


def test_toda_regex_compila():
    for h in DADOS["hooks"]:
        re.compile(h["match"], re.IGNORECASE)


def test_texto_de_tela_tem_no_maximo_seis_palavras():
    for h in DADOS["hooks"]:
        assert len(h["on_screen"].split()) <= 6, h["on_screen"]


def test_cada_exemplo_cai_na_propria_formula():
    """O exemplo de cada fórmula precisa ser reconhecido por ela, na ordem de classificação."""
    swipe = carregar("ig-viral/swipe.py")
    formulas = swipe.load_formulas(str(swipe.HOOKS))
    erros = []
    for h in DADOS["hooks"]:
        fid, nome = swipe.classify(h["example"], formulas)
        if fid != h["id"]:
            erros.append(f"#{h['id']} {h['name']} -> {fid} {nome}: {h['example']}")
    assert not erros, "\n".join(erros)


@pytest.mark.parametrize("frase,esperado", [
    ("Ninguém te conta que vender no Instagram é mais chato do que parece.", 3),
    ("Pare de postar todo dia.", 2),
    ("Rouba esse roteiro de três linhas.", 9),
    ("Carrossel x Reels: qual dá mais seguidor?", 17),
    ("Se você vende bolo de pote, presta atenção.", 10),
    ("Você não precisa de mil seguidores pra vender.", 20),
])
def test_frases_brasileiras_comuns_sao_reconhecidas(frase, esperado):
    swipe = carregar("ig-viral/swipe.py")
    fid, _ = swipe.classify(frase, swipe.load_formulas(str(swipe.HOOKS)))
    assert fid == esperado


# ---------- gancho.py ----------

def nota(frase):
    _, overall, veredito, flags = gancho.run(frase)
    return overall, veredito, flags


def test_gancho_forte_passa():
    overall, veredito, flags = nota("Ninguém te conta que seus primeiros 30 reels são feitos pra flopar.")
    assert veredito == "FORTE" and overall >= 70 and not flags


@pytest.mark.parametrize("frase,trecho", [
    ("Oi gente, hoje eu queria falar sobre estratégia de conteúdo", "Saudação"),
    ("Fala galera, tudo bem com vocês?", "Saudação"),
    ("Para de rolar o feed se você quer crescer", "para de rolar"),
    ("Nesse vídeo eu vou te mostrar como crescer", "Preâmbulo"),
    ("Perdi R$ 5 mil com isso #empreendedorismo", "Hashtag"),
    ("Perdi R$ 5 mil com isso 🔥", "Emoji"),
])
def test_eliminatorios(frase, trecho):
    _, veredito, flags = nota(frase)
    assert any(trecho in f for f in flags), flags
    assert veredito != "FORTE"


def test_gancho_concreto_vence_gancho_vago():
    concreto, _, _ = nota("Perdi R$ 18.000 por causa de uma cláusula no contrato.")
    vago, _, _ = nota("Algumas coisas sobre contratos que podem ajudar bastante.")
    assert concreto > vago + 20


def test_reais_e_mil_contam_como_concreto():
    # 2 marcadores -> 85; 3 marcadores -> 93 (retornos decrescentes, P1).
    for frase, esperado in (("Faturei R$ 18.000 em março.", 85),
                            ("Faturei dezoito mil em março.", 85),
                            ("Faturei 18 mil em março.", 93)):
        score, detalhe = gancho.check_specificity(frase)
        assert score == esperado, (frase, detalhe)


@pytest.mark.parametrize("frase,esperado", [
    ("Algumas coisas sobre contratos que podem ajudar bastante.", 15.0),  # 0 marcadores
    ("São 30 motivos.", 70),                                              # 1 marcador
    ("Perdi 30 reais ontem.", 85),                                         # 2 marcadores
    ("Perdi R$ 18.000 e cinco contratos com Maria.", 93),                  # 3 marcadores
    ("Perdi R$ 18.000 e cinco contratos com Maria em 2024.", 100.0),      # 4+ marcadores, teto
])
def test_especificidade_tem_retornos_decrescentes(frase, esperado):
    """Antes era 45 + hits*30 e saturava com 2 marcadores; agora o 1º vale
    +25 (70), o 2º +15 (85) e cada um depois +8, com teto em 100."""
    assert gancho.check_specificity(frase)[0] == esperado


@pytest.mark.parametrize("frase", [
    "Não sei, mas já vi isso antes.",          # não, mas, já, antes
    "Ainda não tem nada, sem primeira chance.",  # ainda, não, nada, sem, primeira
    "Zero motivos para continuar.",            # zero
])
def test_termos_genericos_nao_contam_como_tensao(frase):
    """Os termos genéricos removidos de STAKES (P1) não podem, sozinhos,
    tirar EM JOGO de 20. 'zero' é concreto (vai para CONCRETO), não tensão."""
    assert gancho.check_stakes(frase)[0] == 20.0, frase


def test_zero_conta_como_concreto_e_nao_como_tensao():
    assert gancho.check_specificity("Zero motivos para continuar.")[0] == 70
    assert gancho.check_stakes("Zero motivos para continuar.")[0] == 20.0


def test_nao_continua_como_imperativo_de_abertura():
    """'não' saiu de STAKES mas fica em IMPERATIVES: abrir com 'não...'
    ainda vale como direção."""
    assert "não" not in gancho.STAKES and "não" in gancho.IMPERATIVES
    assert gancho.check_address("Não passe esse vídeo.")[0] == 90.0


def test_inicio_de_frase_nao_conta_como_nome_proprio():
    _, detalhe = gancho.check_specificity("Proposta me tomava horas. Hoje leva pouco.")
    assert "Hoje" not in detalhe


def test_fala_com_o_espectador():
    for frase in ("Seu reel não engaja por isso.", "Cê tá errando o gancho.", "Vc não precisa disso."):
        assert gancho.check_address(frase)[0] == 100.0, frase


def test_gancho_longo_perde_ponto_de_tamanho():
    longo = " ".join(["palavra"] * 25)
    assert gancho.check_length(longo)[0] < 20


def test_cli_ranking_e_codigo_de_saida(arquivo):
    p = arquivo("Oi gente, tudo bem?\nNinguém te conta que seus primeiros 30 reels são feitos pra flopar.\n")
    r = rodar("ig-reel/gancho.py", p)
    assert r.returncode == 0, r.stderr
    assert "RANKING DE GANCHOS" in r.stdout
    assert r.stdout.index("Ninguém") < r.stdout.index("Oi gente")


def test_cli_so_ganchos_fracos_sai_com_1(arquivo):
    r = rodar("ig-reel/gancho.py", arquivo("Oi gente, tudo bem?\nBom dia pessoal\n"))
    assert r.returncode == 1


def test_cli_json():
    r = rodar("ig-reel/gancho.py", "--gancho", "Pare de postar todo dia.", "--json")
    dados = json.loads(r.stdout)
    assert set(dados["checks"]) == set(gancho.CHECKS)


def test_cli_entrada_vazia_sai_com_2(arquivo):
    assert rodar("ig-reel/gancho.py", arquivo("\n\n")).returncode == 2
