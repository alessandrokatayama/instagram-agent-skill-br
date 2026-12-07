#!/usr/bin/env python3
"""
anuncios.py - lê o gasto e os resultados por campanha exportados do Meta
Business Manager e calcula o que a /ig-anuncios precisa, sem inventar dado
nenhum: CPM, CPC, custo por resultado e ROAS (quando houver receita),
ranqueados por custo por resultado.

Formato esperado: CSV ou TSV exportado do Meta Business Manager
(Anúncios > Relatórios > Exportar), com linha de cabeçalho. Os nomes das
colunas podem estar em português ou inglês, com ou sem acento; o script
reconhece pelos sinônimos abaixo. Só gasto e campanha são obrigatórios —
as outras, quando faltam, ficam em branco e o script avisa.

  Colunas reconhecidas (qualquer uma das formas):
    campanha:            campanha, campaign, nome, name, conjunto, ad_set
    gasto:               gasto, spend, valor_gasto, custo, cost, valor_investido
    impressoes:          impressoes, impressões, impressions, exibicoes
    alcance:             alcance, reach, contas_alcancadas, contas alcançadas
    cliques:             cliques, clicks, cliques_no_link
    resultados:          resultados, results, conversoes, conversões, leads
    custo_por_resultado: custo_por_resultado, cost_per_result, custo_por_conversao
    receita:             receita, revenue, valor_receita, faturamento

Números são lidos como o Meta mostra: "R$ 18.000", "48 mil", "1,2 mi",
"0,45". A receita, quando existir no export, é a que o usuário declarou no
Meta — o script nunca estima receita nem ROAS sem ela.

O script só lê. As funções de proposta geram APENAS um JSON de
rascunho (status "rascunho — NÃO publicado, NÃO ativado") e nunca chamam
API de escrita: nada é impulsionado ou criado sem confirmação explícita
do usuário. O leitor opcional da Graph API fica em ler_insights_graph()
e só roda com IG_GRAPH_TOKEN no ambiente.

Uso
  python3 anuncios.py campanhas.tsv
  python3 anuncios.py campanhas.csv --json
  python3 anuncios.py campanhas.tsv --saida relatorio.json
  python3 anuncios.py propor-impulsionar --post "https://www.instagram.com/p/ABC123/" --verba 100
  python3 anuncios.py propor-campanha --campanha "Lançamento" --objetivo vendas --verba-total 500
  python3 anuncios.py insights-graph --conta-anuncios act_123   # exige IG_GRAPH_TOKEN
"""

import argparse
import csv
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.request

VERSAO = "1.3.0"
STATUS_RASCUNHO = "rascunho — NÃO publicado, NÃO ativado"

SINONIMOS = {
    "campanha": ("campanha", "campaign", "nome", "name", "conjunto", "ad_set"),
    "gasto": ("gasto", "spend", "valor_gasto", "custo", "cost", "valor_investido"),
    "impressoes": ("impressoes", "impressions", "exibicoes"),
    "alcance": ("alcance", "reach", "contas_alcancadas"),
    "cliques": ("cliques", "clicks", "cliques_no_link"),
    "resultados": ("resultados", "results", "conversoes", "leads"),
    "custo_por_resultado": ("custo_por_resultado", "cost_per_result",
                            "custo_por_conversao"),
    "receita": ("receita", "revenue", "valor_receita", "faturamento"),
}

GRAPH_BASE = "https://graph.facebook.com/v21.0"


def normalizar(s):
    s = unicodedata.normalize("NFD", (s or "").strip().lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def _separadores(v, mult):
    """Decide qual é o separador decimal e devolve o número como texto com ponto.

    Regras, na ordem:
    - com vírgula e ponto: o que vier por último é o decimal
      ("1.234,56" brasileiro e "1,234.56" inglês dão 1234.56);
    - só vírgula: "1,234" e "12,500,000" (grupos de 3, sem zero à esquerda,
      sem sufixo) são milhar inglês; o resto ("0,45", "18,2", "1,2 mi") é
      decimal brasileiro;
    - só ponto: "1.234" e "1.500.000" (grupos de 3, sem sufixo) são milhar
      brasileiro; o resto ("0.45", "1.5k") é decimal.
    O caso ambíguo "1.500" fica como milhar, que é o formato do Meta em
    português. Um export em inglês sempre traz vírgula de milhar.
    """
    if "," in v and "." in v:
        if v.rfind(",") > v.rfind("."):
            return v.replace(".", "").replace(",", ".")
        return v.replace(",", "")
    if "," in v:
        if mult == 1 and re.fullmatch(r"[1-9]\d{0,2}(,\d{3})+", v):
            return v.replace(",", "")
        return v.replace(",", ".")
    if "." in v and mult == 1 and re.fullmatch(r"\d{1,3}(\.\d{3})+", v):
        return v.replace(".", "")
    return v


def to_num(value):
    """Número como o Meta mostra, em português ou inglês: 'R$ 18.000',
    '1.234,56', '1,234.56', '48 mil', '1,2 mi', '0,45'."""
    if isinstance(value, (int, float)):
        return float(value)
    v = (value or "").strip().lower().replace(" ", "").replace("\u00a0", "")
    if not v:
        return None
    v = v.replace("us$", "").replace("r$", "").replace("$", "")
    mult = 1
    for suf, m in (("mil", 1000), ("mi", 1_000_000), ("k", 1000), ("m", 1_000_000)):
        if v.endswith(suf):
            mult, v = m, v[: -len(suf)]
            break
    v = _separadores(v, mult)
    try:
        return float(v) * mult
    except ValueError:
        return None


def _mapear_colunas(cabecalho):
    """Devolve {campo: indice} para as colunas reconhecidas."""
    mapa = {}
    for i, col in enumerate(cabecalho):
        n = normalizar(col)
        for campo, sinonimos in SINONIMOS.items():
            if n in sinonimos and campo not in mapa:
                mapa[campo] = i
    return mapa


def ler_export(caminho):
    """Lê o CSV/TSV exportado e devolve (campanhas, avisos)."""
    with open(caminho, encoding="utf-8-sig", newline="") as fh:
        primeira = fh.readline()
        if not primeira.strip():
            raise ValueError("arquivo vazio")
        delimitador = "\t" if "\t" in primeira else ","
        fh.seek(0)
        linhas = list(csv.reader(fh, delimiter=delimitador))
    if not linhas:
        raise ValueError("arquivo vazio")
    mapa = _mapear_colunas(linhas[0])
    if "campanha" not in mapa or "gasto" not in mapa:
        raise ValueError(
            "não achei as colunas 'campanha' e 'gasto' no cabeçalho; "
            "exporte do Meta Business Manager (Anúncios > Relatórios > Exportar)"
        )
    campanhas, avisos = [], []
    for n, linha in enumerate(linhas[1:], start=2):
        if not any(c.strip() for c in linha):
            continue
        def pega(campo):
            i = mapa.get(campo)
            return to_num(linha[i]) if i is not None and i < len(linha) else None
        campanha = linha[mapa["campanha"]].strip() if mapa["campanha"] < len(linha) else ""
        if not campanha:
            avisos.append(f"linha {n}: sem nome de campanha, ignorada")
            continue
        gasto = pega("gasto")
        if gasto is None:
            avisos.append(f"linha {n} ({campanha}): gasto ilegível, ignorada")
            continue
        campanhas.append({
            "campanha": campanha,
            "gasto": gasto,
            "impressoes": pega("impressoes"),
            "alcance": pega("alcance"),
            "cliques": pega("cliques"),
            "resultados": pega("resultados"),
            "custo_por_resultado_coluna": pega("custo_por_resultado"),
            "receita": pega("receita"),
        })
    if not campanhas:
        raise ValueError("nenhuma campanha legível no arquivo")
    faltando = [c for c in ("impressoes", "cliques", "resultados")
                if c not in mapa]
    if faltando:
        avisos.append("colunas ausentes no export: " + ", ".join(faltando)
                      + " — as métricas que dependem delas ficam em branco")
    if "receita" not in mapa:
        avisos.append("sem coluna de receita: ROAS não calculado "
                      "(o script nunca estima receita)")
    return campanhas, avisos


def metricas(c):
    """Calcula CPM, CPC, custo por resultado e ROAS de uma campanha."""
    m = dict(c)
    imp, cliques, res = c["impressoes"], c["cliques"], c["resultados"]
    m["cpm"] = round(c["gasto"] / imp * 1000, 2) if imp else None
    m["cpc"] = round(c["gasto"] / cliques, 2) if cliques else None
    if res:
        m["custo_por_resultado"] = round(c["gasto"] / res, 2)
    elif c["custo_por_resultado_coluna"] is not None:
        m["custo_por_resultado"] = round(c["custo_por_resultado_coluna"], 2)
    else:
        m["custo_por_resultado"] = None
    m["roas"] = (round(c["receita"] / c["gasto"], 2)
                 if c["receita"] is not None and c["gasto"] else None)
    return m


def analisar(campanhas):
    """Calcula as métricas e ranqueia por custo por resultado (menor primeiro).

    Campanhas sem resultado vão para o fim, na ordem de gasto. O ranque é
    por custo por resultado, não por gasto: gastar mais não é performar mais.
    """
    calculadas = [metricas(c) for c in campanhas]
    com_resultado = [c for c in calculadas if c["custo_por_resultado"] is not None]
    sem_resultado = [c for c in calculadas if c["custo_por_resultado"] is None]
    com_resultado.sort(key=lambda c: c["custo_por_resultado"])
    sem_resultado.sort(key=lambda c: -c["gasto"])
    for i, c in enumerate(com_resultado, start=1):
        c["posicao"] = i
    for i, c in enumerate(sem_resultado, start=len(com_resultado) + 1):
        c["posicao"] = i
    return com_resultado + sem_resultado


def propor_impulsionar(post, verba, objetivo="alcance", dias=None):
    """Rascunho de impulsionamento de um post existente. Só um dicionário:
    nada é impulsionado, publicado ou ativado por esta função."""
    if not post or not str(post).strip():
        raise ValueError("diga qual post impulsionar (link ou id)")
    original = verba
    verba = to_num(verba)
    if verba is None:
        raise ValueError(f"verba ilegível: {original!r}")
    if verba <= 0:
        raise ValueError("a verba precisa ser maior que zero")
    proposta = {
        "tipo": "impulsionar_post",
        "status": STATUS_RASCUNHO,
        "post": str(post).strip(),
        "objetivo": objetivo,
        "verba_total_rs": round(verba, 2),
        "dias": dias,
        "aviso": ("Nada foi impulsionado. Revise e confirme com o usuário "
                  "antes de criar qualquer coisa no Meta Business Manager."),
    }
    return proposta


def propor_campanha(campanha, objetivo, verba_diaria=None, verba_total=None,
                    publico=None, criativo=None, data_inicio=None,
                    data_fim=None):
    """Rascunho de campanha nova (pausada). Só um dicionário: nada é criado,
    publicado ou ativado por esta função."""
    if not campanha or not str(campanha).strip():
        raise ValueError("diga o nome da campanha")
    if not objetivo or not str(objetivo).strip():
        raise ValueError("diga o objetivo (ex.: vendas, leads, alcance)")
    if verba_diaria is None and verba_total is None:
        raise ValueError("diga a verba diária ou a verba total")
    def _verba(v, nome):
        if v is None:
            return None
        original = v
        v = to_num(v)
        if v is None:
            raise ValueError(f"{nome} ilegível: {original!r}")
        if v <= 0:
            raise ValueError(f"{nome} precisa ser maior que zero")
        return round(v, 2)
    proposta = {
        "tipo": "campanha",
        "status": STATUS_RASCUNHO,
        "campanha": str(campanha).strip(),
        "objetivo": str(objetivo).strip(),
        "verba_diaria_rs": _verba(verba_diaria, "verba diária"),
        "verba_total_rs": _verba(verba_total, "verba total"),
        "publico": publico,
        "criativo": criativo,
        "data_inicio": data_inicio,
        "data_fim": data_fim,
        "estado_ao_criar": "pausada",
        "aviso": ("Nada foi criado. Revise e confirme com o usuário antes "
                  "de criar qualquer coisa no Meta Business Manager."),
    }
    return proposta


def ler_insights_graph(conta_anuncios=None, token=None, campos=None):
    """Leitura opcional via Graph API (só leitura, nunca escrita).

    Só roda com token: passe IG_GRAPH_TOKEN no ambiente ou o argumento
    token. Sem token, falha com erro claro e não faz nenhuma requisição.
    O token nunca é gravado em arquivo nem impresso. Veja docs/anuncios.md
    para criar o app Meta e o token com a permissão ads_read.
    """
    token = token or os.environ.get("IG_GRAPH_TOKEN")
    if not token:
        raise RuntimeError(
            "sem token da Graph API: defina IG_GRAPH_TOKEN no ambiente "
            "(veja docs/anuncios.md). Nada foi lido nem enviado."
        )
    conta_anuncios = conta_anuncios or os.environ.get("IG_AD_ACCOUNT_ID")
    if not conta_anuncios:
        raise RuntimeError(
            "sem conta de anúncios: passe --conta-anuncios act_<id> ou "
            "defina IG_AD_ACCOUNT_ID. O id aparece no Meta Business Manager, "
            "em Configurações da conta de anúncios."
        )
    conta_anuncios = conta_anuncios if conta_anuncios.startswith("act_") \
        else f"act_{conta_anuncios}"
    campos = campos or ("campaign_name", "spend", "impressions", "reach",
                        "clicks", "actions")
    url = (f"{GRAPH_BASE}/{conta_anuncios}/insights"
           f"?fields={','.join(campos)}&access_token={token}")
    requisicao = urllib.request.Request(url, headers={"User-Agent": "instagram-agent-br/1.3.1"})
    try:
        with urllib.request.urlopen(requisicao, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        corpo = e.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(
            f"a Graph API respondeu HTTP {e.code}: {corpo}. "
            "Confira o token (permissão ads_read) e o id da conta."
        ) from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"não consegui alcançar graph.facebook.com: {e.reason}") from None


def _fmt(valor, casas=2):
    if valor is None:
        return "-"
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def render(relatorio, avisos):
    linhas = ["ANÚNCIOS · por custo por resultado (menor primeiro)\n"]
    for c in relatorio:
        linhas.append(
            f"{c['posicao']:>2}. {c['campanha']}\n"
            f"    gasto R$ {_fmt(c['gasto'])}  ·  CPM R$ {_fmt(c['cpm'])}  ·  "
            f"CPC R$ {_fmt(c['cpc'])}  ·  custo/resultado R$ {_fmt(c['custo_por_resultado'])}"
            + (f"  ·  ROAS {_fmt(c['roas'])}" if c["roas"] is not None else "")
            + (f"  ·  alcance {_fmt(c['alcance'], 0)}" if c["alcance"] is not None else "")
        )
    if avisos:
        linhas.append("\nAvisos:")
        linhas.extend(f"  - {a}" for a in avisos)
    linhas.append("\nNúmeros do export do Meta Business Manager. "
                 "Nada aqui foi publicado nem ativado.")
    return "\n".join(linhas)


def main(argv=None):
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(
        description="Lê campanhas do Meta Business Manager e calcula CPM, "
                    "CPC, custo por resultado e ROAS. Só lê; nada é publicado.")
    sub = ap.add_subparsers(dest="cmd")

    a = sub.add_parser("analisar", help="analisa o CSV/TSV exportado (padrão)")
    a.add_argument("arquivo", help="CSV ou TSV do Meta Business Manager")
    a.add_argument("--json", action="store_true")
    a.add_argument("--saida", help="grava o relatório em JSON UTF-8")

    p = sub.add_parser("propor-impulsionar",
                       help="gera o JSON de rascunho de um impulsionamento")
    p.add_argument("--post", required=True, help="link ou id do post")
    p.add_argument("--verba", required=True, help="verba total em R$")
    p.add_argument("--objetivo", default="alcance")
    p.add_argument("--dias", type=int, default=None)

    c = sub.add_parser("propor-campanha",
                       help="gera o JSON de rascunho de uma campanha pausada")
    c.add_argument("--campanha", required=True)
    c.add_argument("--objetivo", required=True,
                   help="ex.: vendas, leads, alcance")
    c.add_argument("--verba-diaria", default=None)
    c.add_argument("--verba-total", default=None)
    c.add_argument("--publico", default=None)
    c.add_argument("--criativo", default=None)
    c.add_argument("--data-inicio", default=None)
    c.add_argument("--data-fim", default=None)

    g = sub.add_parser("insights-graph",
                       help="lê insights pela Graph API (exige IG_GRAPH_TOKEN)")
    g.add_argument("--conta-anuncios", default=None)

    argv = list(sys.argv[1:] if argv is None else argv)
    subcmds = ("analisar", "propor-impulsionar", "propor-campanha",
               "insights-graph")
    if argv and argv[0] not in subcmds + ("-h", "--help"):
        # uso direto: anuncios.py campanhas.tsv [--json] [--saida ...]
        argv = ["analisar"] + argv
    args = ap.parse_args(argv)
    if args.cmd is None:
        ap.print_help(sys.stderr)
        return 2
    try:
        if args.cmd == "analisar":
            campanhas, avisos = ler_export(args.arquivo)
            relatorio = analisar(campanhas)
            if args.saida:
                with open(args.saida, "w", encoding="utf-8") as fh:
                    json.dump({"campanhas": relatorio, "avisos": avisos},
                              fh, indent=2, ensure_ascii=False)
                print(f"gravado em {args.saida}", file=sys.stderr)
            if args.json:
                print(json.dumps({"campanhas": relatorio, "avisos": avisos},
                                 indent=2, ensure_ascii=False))
            else:
                print(render(relatorio, avisos))
        elif args.cmd == "propor-impulsionar":
            print(json.dumps(propor_impulsionar(args.post, args.verba,
                                                args.objetivo, args.dias),
                             indent=2, ensure_ascii=False))
        elif args.cmd == "propor-campanha":
            print(json.dumps(propor_campanha(
                args.campanha, args.objetivo, args.verba_diaria,
                args.verba_total, args.publico, args.criativo,
                args.data_inicio, args.data_fim), indent=2, ensure_ascii=False))
        elif args.cmd == "insights-graph":
            print(json.dumps(ler_insights_graph(args.conta_anuncios),
                             indent=2, ensure_ascii=False))
    except (ValueError, RuntimeError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
