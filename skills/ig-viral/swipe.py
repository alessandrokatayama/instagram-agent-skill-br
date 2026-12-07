#!/usr/bin/env python3
"""
swipe.py - ranqueia os reels que você coletou pelo quanto cada um superou a
própria conta, dá nome à fórmula de gancho de cada um e escreve o swipe file.

A ideia do script é uma correção só: view bruta não é evidência. Uma conta de
2 milhões de seguidores fazendo 400 mil views teve um dia fraco. Uma conta de
4 mil seguidores fazendo 400 mil views achou alguma coisa. O ranking é pelo
múltiplo sobre a base da própria conta, a única versão de "viralizou" que
ensina algo que dá pra copiar.

A entrada é um arquivo separado por TAB que você preenche enquanto navega, um
reel por linha, com uma linha de cabeçalho dizendo as colunas (em português ou
em inglês):

    conta     seguidores  mediana  views    gancho
    @alguem   48000       11000    412000   ninguém te conta que os 30 primeiros flopam

`mediana` é a média típica de views recentes daquela conta, a melhor base.
Se você só tem `seguidores`, deixe a mediana de fora e o script avisa.
`gancho` é a primeira frase do reel, falada ou na tela, nas palavras da pessoa.

Uso
  python3 swipe.py coletados.tsv
  python3 swipe.py coletados.tsv --conta lia      # grava no swipe.md da conta
  python3 swipe.py coletados.tsv --saida swipe.md
  python3 swipe.py coletados.tsv --json

Se o arquivo de saída já existir, o anterior vira backup
(`swipe.md.AAAAMMDD-HHMMSS.bak`), a menos que se passe `--sem-backup`.
Se a pasta ig-reel não estiver junto, a nota do gancho usa uma reserva
simplificada (só os 5 critérios) e avisa no stderr, em vez de sumir.
"""

import argparse
import json
import os
import re
import shutil
import statistics
import sys
import unicodedata
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
HOOKS = os.path.join(HERE, "..", "ig-reel", "ganchos.json")
WORD_RE = re.compile(r"(?:R\$\s?)?[\w%'’-]+")

COLS = {"conta": "account", "perfil": "account", "seguidores": "followers", "mediana": "median",
        "visualizacoes": "views", "visualizações": "views", "gancho": "hook"}

# --- Nota de gancho de reserva (só existe para o ig-viral copiado sozinho) ---
# Reproduz APENAS a nota geral de ig-reel/gancho.py, com os 5 critérios
# simplificados e léxicos reduzidos: média 0,6 + pior critério 0,4 - 15 por
# eliminatório, FORTE >= 70 com pior >= 55, OK >= 50. Não importa gancho.py
# e não tenta adivinhar o léxico completo dele (sem nomes próprios, sem a
# lista inteira de tensão): a nota de reserva é um filtro de gancho fraco,
# não a nota oficial. Se ig-reel estiver junto, este código nunca roda.
_SPOKEN_FALLBACK = {"zero", "dois", "duas", "três", "tres", "cinco", "dez",
                    "vinte", "trinta", "mil", "milhão", "milhões", "metade", "dobro"}
_MONEY_FALLBACK = {"reais", "real", "faturamento", "faturei", "lucro", "salário",
                   "prejuízo", "boleto", "pix"}
_STAKES_FALLBACK = {"pare", "nunca", "erro", "erros", "errei", "perdi", "perder",
                    "custa", "custou", "quebrei", "faliu", "ninguém", "desisti",
                    "demitido", "proibido", "ilegal", "pior", "odeio", "golpe",
                    "mentira", "segredo", "problema", "risco", "perigo", "cuidado",
                    "alerta", "multa", "calote", "bloqueado", "flopou", "flopar", "flop",
                    "dívida", "ganhei", "grátis"}
_IMPERATIVES_FALLBACK = {"pare", "para", "rouba", "copia", "apaga", "testa",
                         "assiste", "olha", "veja", "salva", "usa", "faz",
                         "escreve", "manda", "começa", "não", "confere",
                         "guarda", "anota", "corta", "cobra"}
_WEAK_FALLBACK = ("oi", "olá", "ola", "fala galera", "bom dia", "boa tarde",
                  "boa noite", "então", "hoje", "nesse vídeo", "você sabia")
_DEALBREAKERS_FALLBACK = [
    (re.compile(r"(?i)^\s*para (?:de )?(?:rolar|passar|pular)\b"),
     "Abre com \"para de rolar\". Pedir atenção prova que você ainda não conquistou."),
    (re.compile(r"(?i)\b(?:nesse (?:vídeo|video|reel)|hoje eu vou (?:te )?(?:mostrar|ensinar)|vou te (?:mostrar|ensinar) como)\b"),
     "Preâmbulo de vídeo. Apague e comece pelo resultado."),
    (re.compile(r"(?i)^\s*(?:oi|olá|ola|fala (?:galera|pessoal)|bom dia|boa tarde|boa noite|salve)\b"),
     "Saudação. Ninguém abre o feed pra ser cumprimentado."),
    (re.compile(r"(?:^|\s)#\w+"),
     "Hashtag no gancho. Hashtag vai no fim da legenda, se for em algum lugar."),
    (re.compile(r"[\U0001F300-\U0001FAFF☀-➿]"),
     "Emoji no gancho. Texto de tela no tamanho de gancho tem espaço para palavra ou para emoji, não os dois."),
]


def _score_hook_fallback(text):
    """Reserva de gancho.run(): devolve (resultados, nota, veredito, flags)
    no mesmo formato, com os 5 critérios simplificados (ver acima)."""
    def clamp(n):
        return max(0.0, min(100.0, n))

    w = WORD_RE.findall(text)
    n, chars = len(w), len(text.strip())
    if 5 <= n <= 10:
        tamanho = 100.0
    elif n < 5:
        tamanho = clamp(100 - (5 - n) * 20)
    else:
        tamanho = clamp(100 - (n - 10) * 11)
    if chars > 65:
        tamanho = clamp(tamanho - 12)

    low = [x.lower().strip("'’") for x in w]
    hits = len(re.findall(r"\d[\d.,]*", text)) + sum(
        1 for t in low if t in _SPOKEN_FALLBACK or t in _MONEY_FALLBACK)
    concreto = 15.0 if hits == 0 else clamp(
        45 + 25 * min(hits, 1) + 15 * min(max(hits - 1, 0), 1) + 8 * max(hits - 2, 0))

    marcadores = sorted({t for t in low if t in _STAKES_FALLBACK})
    if re.search(r"R\$\s?\d", text):
        marcadores.append("um preço")
    em_jogo = {0: 20.0, 1: 70.0}.get(len(marcadores), 100.0)

    payload = next((i for i, t in enumerate(low)
                    if t in _STAKES_FALLBACK or t in _SPOKEN_FALLBACK
                    or t in _MONEY_FALLBACK or re.fullmatch(r"\d[\d.,]*", w[i])), None)
    if payload is None:
        na_frente = 30.0
    elif payload <= 3:
        na_frente = 100.0
    elif payload <= 6:
        na_frente = 70.0
    else:
        na_frente = 40.0
    abertura = " ".join(low[:3])
    if any(abertura == f or abertura.startswith(f + " ") or low[0] == f
           for f in _WEAK_FALLBACK if low):
        na_frente = clamp(na_frente - 30)

    baixo = text.lower()
    if re.search(r"\b(você|voce|vc|cê|ce|seu|sua|seus|suas|te|ti|contigo|tu)\b", baixo):
        direcao = 100.0
    elif low and low[0] in _IMPERATIVES_FALLBACK:
        direcao = 90.0
    elif re.search(r"\b(eu|meu|minha|meus|minhas|me|mim|comigo|a gente)\b", baixo):
        direcao = 70.0
    else:
        direcao = 35.0

    results = {"TAMANHO": (tamanho, f"{n} palavras, {chars} caracteres (nota de reserva)"),
               "CONCRETO": (concreto, f"{hits} marcador(es) concreto(s) (nota de reserva)"),
               "EM JOGO": (em_jogo, f"{len(marcadores)} marcador(es) de tensão (nota de reserva)"),
               "NA FRENTE": (na_frente, "conteúdo na palavra "
                             f"{payload + 1}" if payload is not None else "nenhuma palavra de conteúdo (nota de reserva)"),
               "DIREÇÃO": (direcao, "nota de reserva")}
    flags = [msg for pattern, msg in _DEALBREAKERS_FALLBACK if pattern.search(text)]
    scores = [results[c][0] for c in ("TAMANHO", "CONCRETO", "EM JOGO", "NA FRENTE", "DIREÇÃO")]
    overall = clamp(statistics.mean(scores) * 0.6 + min(scores) * 0.4 - len(flags) * 15)
    verdict = "FORTE" if overall >= 70 and min(scores) >= 55 and not flags else (
        "OK" if overall >= 50 else "FRACO")
    return results, overall, verdict, flags


try:                                              # opcional: dar nota aos ganchos também
    sys.path.insert(0, os.path.join(HERE, "..", "ig-reel"))
    from gancho import run as score_hook          # noqa: E402
    HOOK_FALLBACK = False
except Exception:                                 # ig-viral copiado sozinho
    # Não deixa a nota em branco sem aviso: usa a reserva simplificada acima.
    score_hook = _score_hook_fallback
    HOOK_FALLBACK = True


def load_formulas(path):
    try:
        d = json.load(open(path, encoding="utf-8"))
    except Exception:
        return None
    by_id = {h["id"]: h for h in d["hooks"]}
    order = d.get("classify_order") or sorted(by_id)
    return [(by_id[i]["id"], by_id[i]["name"], re.compile(by_id[i]["match"], re.IGNORECASE))
            for i in order if i in by_id]


def classify(hook, formulas):
    for fid, name, pattern in formulas or []:
        if pattern.search(hook):
            return fid, name
    return None, "sem fórmula"


def to_int(value):
    v = (value or "").strip().lower().replace(" ", "")
    mult = 1
    if v.endswith(("mil", "k")):
        mult, v = 1000, re.sub(r"(mil|k)$", "", v)
    elif v.endswith(("mi", "m")):
        mult, v = 1_000_000, re.sub(r"(mi|m)$", "", v)
    if mult > 1 and re.fullmatch(r"\d+[.,]\d{1,2}", v):   # "1,2 mi", "1.5k"
        return int(float(v.replace(",", ".")) * mult)
    digits = re.sub(r"[^\d]", "", v)
    return int(digits) * mult if digits else None


def read_rows(path):
    raw = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
    lines = [l for l in raw.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    if not lines:
        return []
    head = [COLS.get(c.strip().lower(), c.strip().lower()) for c in lines[0].split("\t")]
    if "views" in head and "hook" in head:
        cols, body = head, lines[1:]
    else:
        cols, body = ["account", "followers", "views", "hook"], lines
    rows = []
    for line in body:
        cells = line.split("\t")
        cells += [""] * (len(cols) - len(cells))
        r = dict(zip(cols, [c.strip() for c in cells]))
        r["views"] = to_int(r.get("views")) or 0
        for k in ("followers", "median"):
            r[k] = to_int(r.get(k))
        if r["views"] and r.get("hook"):
            rows.append(r)
    return rows


def analyse(rows, formulas):
    used_median = any(r.get("median") for r in rows)
    for r in rows:
        base = r.get("median") or r.get("followers") or 0
        r["baseline"] = base
        r["outlier"] = round(r["views"] / base, 2) if base else None
        r["formula_id"], r["formula"] = classify(r["hook"], formulas)
        r["words"] = len(WORD_RE.findall(r["hook"]))
        # score_hook é gancho.run() quando ig-reel está junto, e a reserva
        # simplificada _score_hook_fallback quando ig-viral foi copiado
        # sozinho. Nunca fica None: a nota nunca some em silêncio.
        _, overall, verdict, _ = score_hook(r["hook"])
        r["hook_score"], r["hook_verdict"] = round(overall, 1), verdict
    ranked = sorted(rows, key=lambda r: -(r["outlier"] or 0))
    third = max(1, len(ranked) // 3)
    top, bottom = ranked[:third], ranked[-third:]

    def med(items, key):
        vals = [i[key] for i in items if i.get(key) is not None]
        return round(statistics.median(vals), 1) if vals else None

    counts = {}
    for r in top:
        counts[r["formula"]] = counts.get(r["formula"], 0) + 1
    return {"baseline": "mediana da conta" if used_median else "número de seguidores",
            "n": len(ranked), "accounts": len({r.get("account", "") for r in ranked}),
            "reels": ranked, "top_formulas": sorted(counts.items(), key=lambda kv: -kv[1]),
            "top_hook_score": med(top, "hook_score"), "bottom_hook_score": med(bottom, "hook_score"),
            "top_words": med(top, "words"), "bottom_words": med(bottom, "words"),
            "unclassified": sum(1 for r in ranked if r["formula"] == "sem fórmula")}


def br(n):
    return f"{n:,}".replace(",", ".")


def backup(path):
    """Copia o arquivo existente para `<caminho>.AAAAMMDD-HHMMSS.bak` e
    devolve o caminho do backup (None se não havia arquivo). É o que impede
    `--conta` / `--saida` de apagar um swipe file antigo sem deixar rastro."""
    if not os.path.exists(path):
        return None
    destino = f"{path}.{datetime.now().strftime('%Y%m%d-%H%M%S')}.bak"
    shutil.copy2(path, destino)
    return destino


def render(a, out=sys.stdout):
    head = f"SWIPE FILE  ·  {a['n']} reels  ·  {a['accounts']} contas  ·  base: {a['baseline']}"
    print("\n" + head, file=out)
    print("=" * max(len(head), 78), file=out)
    for r in a["reels"]:
        mult = f"{r['outlier']:.1f}x" if r["outlier"] else "   ?"
        score = f"{r['hook_score']:.0f}" if r["hook_score"] is not None else " -"
        fid = f"#{r['formula_id']:<2}" if r["formula_id"] else "-  "
        print(f"  {mult:>7}  nota {score:>3}  {fid} {r['formula'][:24]:<24} "
              f"{r.get('account', '')[:16]:<16} {br(r['views']):>11}", file=out)
        print(f"           \"{r['hook'][:96]}\"", file=out)
    print("-" * max(len(head), 78), file=out)
    print("O QUE ESTÁ FUNCIONANDO NESTE LOTE", file=out)
    if a["top_formulas"]:
        print("  terço de cima:         " + ", ".join(f"{n} x{c}" for n, c in a["top_formulas"][:4]), file=out)
    if a["top_hook_score"] is not None:
        print(f"  nota mediana:          cima {a['top_hook_score']:.0f}  x  baixo {a['bottom_hook_score']:.0f}", file=out)
    print(f"  tamanho mediano:       cima {a['top_words']} palavras  x  baixo {a['bottom_words']} palavras", file=out)
    print(f"  sem fórmula:           {a['unclassified']} de {a['n']}. Leia esses na mão: é ali que se "
          "esconde a fórmula que você ainda não tem.", file=out)
    print("\n  Lote coletado na mão é evidência, não prova. Doze reels não mostram nada;\n"
          "  quarenta em seis contas mostram alguma coisa. Colete mais antes de acreditar.\n", file=out)


def to_markdown(a):
    lines = ["# Swipe file", "", f"{a['n']} reels em {a['accounts']} contas. Ranqueado pelo múltiplo sobre {a['baseline']}.", ""]
    for r in a["reels"]:
        mult = f"{r['outlier']:.1f}x" if r["outlier"] else "?"
        lines += [f"## {mult}  {r['formula']}  ({r.get('account', '')})",
                  f"- views: {br(r['views'])}  base: {br(r['baseline'])}",
                  f"- nota do gancho: {r['hook_score']}  palavras: {r['words']}",
                  f"- gancho: \"{r['hook']}\"", ""]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Ranqueia reels coletados pelo múltiplo sobre a própria conta.")
    ap.add_argument("input", nargs="?", default="-", help="arquivo TSV, ou - para stdin")
    ap.add_argument("--ganchos", default=HOOKS, help="caminho do ig-reel/ganchos.json")
    ap.add_argument("--conta", help="grava o swipe file na pasta desta conta (ver /ig-contas)")
    ap.add_argument("--saida", help="grava o swipe file em markdown neste caminho")
    ap.add_argument("--sem-backup", action="store_true",
                    help="sobrescreve o arquivo existente sem guardar backup (.bak)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    rows = read_rows(args.input)
    if not rows:
        print("nenhuma linha usável. Precisa de um arquivo separado por TAB com pelo menos views e gancho.",
              file=sys.stderr)
        sys.exit(2)
    formulas = load_formulas(args.ganchos)
    a = analyse(rows, formulas)
    if not formulas:
        print("aviso: ganchos.json não encontrado, fórmulas sem nome. Use --ganchos.", file=sys.stderr)
    if HOOK_FALLBACK:
        print("aviso: gancho.py não pôde ser importado; usando a nota simplificada "
              "de reserva (só os 5 critérios, sem o léxico completo do ig-reel). "
              "Copie a pasta ig-reel junto para a nota oficial.", file=sys.stderr)

    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a)
    path = None
    if args.conta:
        base = os.path.expanduser(os.environ.get("IG_BR_DIR", "~/.claude/instagram-br"))
        nome = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFD", args.conta.lstrip("@"))
                      .encode("ascii", "ignore").decode().lower()).strip("-")
        try:                                      # aceita também o @ da conta
            sys.path.insert(0, os.path.join(HERE, "..", "ig-contas"))
            import contas                         # noqa: E402
            nome = contas.resolver(args.conta) or nome
        except Exception:
            pass
        pasta = os.path.join(base, "contas", nome)
        if not os.path.isdir(pasta):
            print(f"conta \"{args.conta}\" não existe. Crie com: contas.py criar {nome}", file=sys.stderr)
            sys.exit(2)
        path = os.path.join(pasta, "swipe.md")
    elif args.saida:
        path = os.path.expanduser(args.saida)
    if path:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        if not args.sem_backup:
            feito = backup(path)
            if feito:
                print(f"backup do arquivo anterior em {feito}", file=sys.stderr)
        open(path, "w", encoding="utf-8").write(to_markdown(a))
        print(f"gravado em {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
