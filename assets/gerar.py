"""Gera as imagens do README do perfil.

  gh api graphql -F login=Matheus-santos7 -f query="$(cat assets/dados.graphql)" > assets/dados.json
  uv run --no-project --with fonttools --with brotli --with uharfbuzz python assets/gerar.py

O texto vira desenho (path), então nada depende de fonte instalada nem de serviço externo
na hora de abrir o perfil. Fonte: Archivo (OFL). Ícones: Simple Icons (CC0).
"""
import collections
import datetime
import io
import json
import pathlib
import re
import urllib.request

import uharfbuzz as hb
from fontTools.ttLib import TTFont

SAUDACAO = "Olá, eu sou o Matheus"
# Divisão real do tokenizador o200k_base, para mostrar as frases como um modelo as escreve.
FRASES = [
    ["Des", "envol", "vedor", " full", " stack", " foc", "ado", " em", " IA"],
    ["Cr", "io", " agentes", " de", " IA", " que", " execut", "am", " tarefas"],
    ["Inte", "gro", " lojas", " físicas", " e", " e", "-commerce"],
]
SEGUNDOS_POR_FRASE, SEGUNDOS_POR_TOKEN = 5, 0.16
EXPLICACAO = ["Cada bloco é um token, o pedaço de", "texto que a IA gera por vez."]
FUNDO, BRANCO, TINTA, SUAVE = "#18226A", "#FFFFFF", "#10153D", "#C3CCFF"
CORES_TOKEN = ["#3A4BB5", "#2B3994"]
ONDAS = [("#1E2A7E", 34, 0, 26), ("#253392", 20, 150, 19)]

# slug, nome, cor do quadro, cor do desenho
TECNOLOGIAS = [
    ("langgraph", "LangGraph", "#7FC8FF", TINTA), ("langchain", "LangChain", "#7FC8FF", TINTA),
    ("openrouter", "OpenRouter", "#94A3B8", TINTA), ("python", "Python", "#3776AB", BRANCO),
    ("typescript", "TypeScript", "#3178C6", BRANCO), ("react", "React", "#242938", "#61DAFB"),
    ("nextdotjs", "Next.js", "#242938", BRANCO), ("nodedotjs", "Node.js", "#3F7F33", BRANCO),
    ("nestjs", "NestJS", "#E0234E", BRANCO), ("fastify", "Fastify", "#242938", BRANCO),
    ("postgresql", "PostgreSQL", "#4169E1", BRANCO), ("docker", "Docker", "#1D63ED", BRANCO),
]
TEMAS = {
    "claro": dict(texto="#1F2328", apoio="#59636E", outras="#8B949E", linguas=["#3B50F0", "#E8590C"],
                  niveis=["#E9ECF4", "#B9C6FF", "#8297FF", "#4C62F2", "#2030BE"]),
    "escuro": dict(texto="#F0F6FC", apoio="#9198A1", outras="#6E7681", linguas=["#6F86FF", "#F0703A"],
                   niveis=["#1C2230", "#2A3796", "#4256E6", "#7C92FF", "#C0CCFF"]),
}
NIVEIS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
CDN = "https://cdn.jsdelivr.net/npm/"
AQUI = pathlib.Path(__file__).parent


def baixar(caminho):
    pedido = urllib.request.Request(CDN + caminho, headers={"User-Agent": "gerar.py"})
    return urllib.request.urlopen(pedido, timeout=30).read()


_f = TTFont(io.BytesIO(baixar("@fontsource-variable/archivo@5/files/archivo-latin-standard-normal.woff2")))
_f.flavor = None
_b = io.BytesIO()
_f.save(_b)
FACE = hb.Face(_b.getvalue())


def texto(s, x, y, tam, cor, peso=500, larg=100, alinhar="inicio"):
    """Devolve (path, largura) do texto com a linha de base em y."""
    fonte = hb.Font(FACE)
    fonte.set_variations({"wght": peso, "wdth": larg})
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    hb.shape(fonte, buf)
    e = tam / FACE.upem
    total = sum(p.x_advance for p in buf.glyph_positions) * e
    cx = x - {"inicio": 0, "meio": total / 2, "fim": total}[alinhar]
    d = []
    n = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        ox, oy = cx + pos.x_offset * e, y - pos.y_offset * e
        pt = lambda a, b: f"{n(ox + a * e)} {n(oy - b * e)}"
        f = hb.DrawFuncs()
        f.set_move_to_func(lambda a, b, _: d.append("M" + pt(a, b)))
        f.set_line_to_func(lambda a, b, _: d.append("L" + pt(a, b)))
        f.set_quadratic_to_func(lambda a, b, c, g, _: d.append(f"Q{pt(a, b)} {pt(c, g)}"))
        f.set_cubic_to_func(lambda a, b, c, g, h, i, _: d.append(f"C{pt(a, b)} {pt(c, g)} {pt(h, i)}"))
        f.set_close_path_func(lambda _: d.append("Z"))
        fonte.draw_glyph(info.codepoint, f, None)
        cx += pos.x_advance * e
    return f'<path fill="{cor}" d="{"".join(d)}"/>', total


def svg(w, h, titulo, corpo, css=""):
    # Sem movimento para quem pede menos animação: aí vale o estado parado de cada elemento.
    estilo = f"<style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>" if css else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
            f"<title>{titulo}</title>{estilo}{corpo}</svg>\n")


def cabecalho(w, h, margem, tam_nome, tam_frase, tam_apoio, y_nome, base, y_conta, linhas):
    """linhas: (x, y, texto) da explicação dos tokens."""
    ciclo = SEGUNDOS_POR_FRASE * len(FRASES)
    pct = lambda s: f"{100 * s / ciclo:.2f}%"
    alto, topo = tam_frase * 1.55, base - tam_frase * 1.12
    css, corpo, cursor, contagem = [], "", [], []
    for i, frase in enumerate(FRASES):
        x, inicio = margem, i * SEGUNDOS_POR_FRASE + 0.3
        fim = (i + 1) * SEGUNDOS_POR_FRASE - 0.1
        cursor.append((i * SEGUNDOS_POR_FRASE, x))
        contagem.append((i * SEGUNDOS_POR_FRASE, 0))
        for j, token in enumerate(frase):
            quando = inicio + j * SEGUNDOS_POR_TOKEN
            # O espaço faz parte do token, como no tokenizador; o desenho começa depois dele.
            _, larg = texto(token, 0, 0, tam_frase, BRANCO, 600, 100)
            larg = round(larg + tam_frase * 0.16)
            desenho, _ = texto(token, x + tam_frase * 0.08, base, tam_frase, BRANCO, 600, 100)
            corpo += (f'<g class="k{i}_{j}"{"" if i == 0 else " opacity=\"0\""}><rect x="{x:.1f}" y="{topo:.1f}" width="{larg:.1f}" '
                      f'height="{alto:.1f}" fill="{CORES_TOKEN[j % len(CORES_TOKEN)]}"/>{desenho}</g>')
            css.append(f"@keyframes k{i}_{j}{{0%{{opacity:0}}{pct(quando)}{{opacity:1}}{pct(fim)}{{opacity:0}}100%{{opacity:0}}}}"
                       f".k{i}_{j}{{animation:k{i}_{j} {ciclo}s step-end infinite}}")
            x += larg
            cursor.append((quando, x))
            contagem.append((quando, j + 1))
        assert x + tam_frase < w - margem / 2, f"frase {i} não cabe em {w}px"
        if i == 0:
            parado = x
    passos = "".join(f"{pct(t)}{{transform:translateX({cx - parado:.1f}px)}}" for t, cx in cursor)
    css.append(f"@keyframes cursor{{{passos}100%{{transform:translateX({margem - parado:.1f}px)}}}}"
               f".cursor{{animation:cursor {ciclo}s step-end infinite}}")
    corpo += (f'<rect class="cursor" x="{parado + 5:.1f}" y="{topo:.1f}" width="{tam_frase * 0.5:.1f}" '
              f'height="{alto:.1f}" fill="{BRANCO}"/>')
    # Um desenho por número; cada um só aparece enquanto é a contagem da vez.
    for k in range(max(map(len, FRASES)) + 1):
        passos = "".join(f"{pct(q)}{{opacity:{int(n == k)}}}" for q, n in contagem)
        css.append(f"@keyframes n{k}{{{passos}100%{{opacity:0}}}}.n{k}{{animation:n{k} {ciclo}s step-end infinite}}")
        numero = texto(f"{k} token" + ("" if k == 1 else "s"), margem, y_conta, tam_apoio, BRANCO, 700)[0]
        corpo += f'<g class="n{k}"{"" if k == len(FRASES[0]) else " opacity=\"0\""}>{numero}</g>'
    corpo += "".join(texto(t, x, y, tam_apoio, SUAVE, 500)[0] for x, y, t in linhas)
    ondas, p = "", 440
    for n, (cor, altura, desloca, seg) in enumerate(ONDAS):
        y, d = h - altura - 12, f"M{-p - desloca} {h - altura - 12}"
        for _ in range((w + 2 * p + desloca) // p + 1):
            d += f"q{p / 4} -22 {p / 2} 0t{p / 2} 0"
        ondas += f'<path class="o{n}" fill="{cor}" d="{d}V{h}H{-p - desloca}Z"/>'
        css.append(f".o{n}{{animation:onda {seg}s linear infinite}}")
    css.append(f"@keyframes onda{{to{{transform:translateX({p}px)}}}}")
    nome = texto(SAUDACAO, margem - 2, y_nome, tam_nome, BRANCO, 800, 108)[0]
    fundo = (f'<clipPath id="c"><rect width="{w}" height="{h}" rx="14"/></clipPath><g clip-path="url(#c)">'
             f'<rect width="{w}" height="{h}" fill="{FUNDO}"/>{ondas}{nome}{corpo}</g>')
    return svg(w, h, f"{SAUDACAO}. " + ". ".join("".join(f) for f in FRASES) + ". " + " ".join(EXPLICACAO), fundo, "".join(css))


def tecnologias(c, w, colunas, icones):
    lc, alt, lado = w / colunas, 104, 56
    linhas = -(-len(TECNOLOGIAS) // colunas)
    s = ""
    for i, (slug, nome, quadro, cor) in enumerate(TECNOLOGIAS):
        cx, y = (i % colunas + 0.5) * lc, (i // colunas) * alt + 4
        s += f'<rect x="{cx - lado / 2:.1f}" y="{y}" width="{lado}" height="{lado}" rx="14" fill="{quadro}"/>'
        s += f'<path fill="{cor}" transform="translate({cx - 16:.1f} {y + 12}) scale({32 / 24:.4f})" d="{icones[slug]}"/>'
        s += texto(nome, cx, y + lado + 22, 15, c["texto"], 550, 98, "meio")[0]
    return svg(w, linhas * alt - 8, "Tecnologias: " + ", ".join(t[1] for t in TECNOLOGIAS), s)


def linguagens(repositorios):
    soma = collections.Counter()
    for r in repositorios:
        for e in r["languages"]["edges"]:
            soma[e["node"]["name"]] += e["size"]
    total = sum(soma.values())
    partes = [(nome, 100 * v / total) for nome, v in soma.most_common(2)]
    return partes + [("Outras", 100 - sum(p for _, p in partes))]


def atividade(c, dados, w, por_faixa):
    calendario = dados["contributionsCollection"]["contributionCalendar"]
    semanas, total = calendario["weeks"], calendario["totalContributions"]
    numero = f"{total:,}".replace(",", ".")
    dia = datetime.date.fromisoformat(semanas[-1]["contributionDays"][-1]["date"])
    desenho, larg = texto(numero, 0, 40, 44, c["texto"], 800, 108)
    s = desenho + texto("contribuições no último ano", larg + 12, 40, 18, c["texto"], 500)[0]
    faixas = [semanas[i:i + por_faixa] for i in range(0, len(semanas), por_faixa)]
    passo, y, css = w / por_faixa, 84, []
    lado = passo - 3
    for f, faixa in enumerate(faixas):
        ultimo_mes = None
        for i, semana in enumerate(faixa):
            x, dias = i * passo, semana["contributionDays"]
            mes = int(dias[0]["date"][5:7])
            # Só marca o mês quando sobra espaço para o nome antes da borda.
            if mes != ultimo_mes and (i > 0 or int(dias[0]["date"][8:]) <= 14) and i < len(faixa) - 1:
                s += texto(MESES[mes - 1], x, y - 8, 13, c["apoio"], 500)[0]
            ultimo_mes = mes
            n = f * por_faixa + i
            s += f'<g class="s" style="animation-delay:{n * 0.05:.2f}s">' + "".join(
                f'<rect x="{x:.1f}" y="{y + d["weekday"] * passo:.1f}" width="{lado:.1f}" height="{lado:.1f}" rx="3" '
                f'fill="{c["niveis"][NIVEIS.index(d["contributionLevel"])]}"/>' for d in dias) + "</g>"
        y += 7 * passo + 30
    css.append("@keyframes passa{0%,8%,100%{opacity:1}4%{opacity:.25}}.s{animation:passa 9s ease-in-out infinite}")
    y += 8
    s += texto("Linguagens dos projetos públicos ativos", 0, y, 15, c["texto"], 600)[0]
    partes, x, y = linguagens(dados["repositories"]["nodes"]), 0, y + 14
    cores = [*c["linguas"], c["outras"]]
    util = w - 2 * (len(partes) - 1)
    s += f'<clipPath id="b"><rect y="{y}" width="{w}" height="12" rx="4"/></clipPath><g clip-path="url(#b)">'
    for (_, p), cor in zip(partes, cores):
        s += f'<rect x="{x:.1f}" y="{y}" width="{util * p / 100:.1f}" height="12" fill="{cor}"/>'
        x += util * p / 100 + 2
    s, x, y = s + "</g>", 0, y + 36
    porcento = lambda p: f"{p:.1f}%".replace(".", ",")
    for (nome, p), cor in zip(partes, cores):
        desenho, larg = texto(f"{nome} {porcento(p)}", x + 17, y, 14, c["texto"], 500)
        s += f'<circle cx="{x + 5:.1f}" cy="{y - 5}" r="5" fill="{cor}"/>' + desenho
        x += larg + 40
    s += texto(f"Atualizado em {dia:%d/%m/%Y}", 0, y + 28, 13, c["apoio"], 500)[0]
    titulo = f"{numero} contribuições no último ano. " + ", ".join(f"{n} {porcento(p)}" for n, p in partes)
    return svg(w, round(y + 36), titulo, s, "".join(css))


if __name__ == "__main__":
    dados = json.loads((AQUI / "dados.json").read_text())["data"]["user"]
    icones = {t[0]: re.search(r'<path d="([^"]+)"', baixar(f"simple-icons@16/icons/{t[0]}.svg").decode()).group(1)
              for t in TECNOLOGIAS}
    saida = {"cabecalho.svg": cabecalho(880, 300, 44, 52, 30, 18, 94, 160, 212, [(134, 212, " ".join(EXPLICACAO))]),
             "cabecalho-celular.svg": cabecalho(440, 276, 24, 32, 19, 15.5, 62, 105, 146,
                                                [(24, 171 + 21 * i, t) for i, t in enumerate(EXPLICACAO)])}
    for tema, c in TEMAS.items():
        saida[f"tecnologias-{tema}.svg"] = tecnologias(c, 880, 6, icones)
        saida[f"tecnologias-{tema}-celular.svg"] = tecnologias(c, 440, 4, icones)
        saida[f"atividade-{tema}.svg"] = atividade(c, dados, 880, 53)
        saida[f"atividade-{tema}-celular.svg"] = atividade(c, dados, 440, 27)
    for nome, conteudo in saida.items():
        (AQUI / nome).write_text(conteudo, encoding="utf-8")
    print(len(saida), "imagens geradas")
