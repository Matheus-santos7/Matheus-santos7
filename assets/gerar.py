"""Gera as imagens do README do perfil (tema claro e escuro, computador e celular).

Para mudar textos ou ferramentas, edite as constantes abaixo e rode:
  uv run --no-project --with fonttools --with brotli --with uharfbuzz python assets/gerar.py

O texto vira desenho (path), então as imagens não dependem de fonte instalada nem de
serviço externo. Fonte: Archivo (licença OFL). Ícones: Simple Icons (CC0).
"""
import io
import pathlib
import re
import urllib.request

import uharfbuzz as hb
from fontTools.ttLib import TTFont

NOME = "Matheus Santos"
PAPEL = "Desenvolvedor full stack"
ENDERECO = "github.com/Matheus-santos7"
NATUREZA = ["Sistemas fiscais, integração com marketplaces", "e agentes de IA"]
CAMPOS = [("Local de trabalho", "Nerus Software"), ("Cargo", "Analista Pleno"), ("Município", "Belo Horizonte"), ("UF", "MG")]
CARIMBO = "SEM VALOR FISCAL"
FERRAMENTAS = [
    ("typescript", "TypeScript"), ("react", "React"), ("nextdotjs", "Next.js"), ("tailwindcss", "Tailwind CSS"),
    ("nodedotjs", "Node.js"), ("nestjs", "NestJS"), ("fastify", "Fastify"), ("prisma", "Prisma"),
    ("postgresql", "PostgreSQL"), ("langgraph", "LangGraph"), ("python", "Python"), ("docker", "Docker"),
]
TEMAS = {
    "claro": dict(papel="#FFFFFF", tinta="#16181D", linha="#16181D", rotulo="#565C6B", carimbo="#3D3FB8"),
    "escuro": dict(papel="#22254A", tinta="#ECEDFA", linha="#8287CC", rotulo="#B4B8E6", carimbo="#FF9DB0"),
}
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


def texto(s, x, y, tam, cor, peso=500, larg=100, fim=False):
    """Devolve (path, largura) do texto com a linha de base em y; fim=True alinha à direita."""
    fonte = hb.Font(FACE)
    fonte.set_variations({"wght": peso, "wdth": larg})
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    hb.shape(fonte, buf)
    e = tam / FACE.upem
    total = sum(p.x_advance for p in buf.glyph_positions) * e
    cx = x - total if fim else x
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


# Code 128, conjunto B: larguras das barras e espaços de cada símbolo.
C128 = ("212222 222122 222221 121223 121322 131222 122213 122312 132212 221213 221312 231212 112232 122132 122231 113222 "
        "123122 123221 223211 221132 221231 213212 223112 312131 311222 321122 321221 312212 322112 322211 212123 212321 "
        "232121 111323 131123 131321 112313 132113 132311 211313 231113 231311 112133 112331 132131 113123 113321 133121 "
        "313121 211331 231131 213113 213311 213131 311123 311321 331121 312113 312311 332111 314111 221411 431111 111224 "
        "111422 121124 121421 141122 141221 112214 112412 122114 122411 142112 142211 241211 221114 413111 241112 134111 "
        "111242 121142 121241 114212 124112 124211 411212 421112 421211 212141 214121 412121 111143 111341 131141 114113 "
        "114311 411113 411311 113141 114131 311141 411131 211412 211214 211232 2331112").split()


def barras(s, x, y, larg, alt, c):
    """Barras sempre escuras sobre fundo claro, também no tema escuro: leitor não aceita invertido."""
    cor, placa = c["tinta"], ""
    if c["papel"] != "#FFFFFF":
        cor, placa = c["papel"], f'<rect x="{x}" y="{y}" width="{larg}" height="{alt}" rx="3" fill="{c["tinta"]}"/>'
        x, y, larg, alt = x + 12, y + 6, larg - 24, alt - 12
    cod = [104] + [ord(c) - 32 for c in s]
    cod += [(cod[0] + sum(i * c for i, c in enumerate(cod))) % 103, 106]
    padrao = "".join(C128[c] for c in cod)
    mod = larg / sum(map(int, padrao))
    d, cx = [], x
    for i, w in enumerate(padrao):
        w = int(w) * mod
        if i % 2 == 0:
            d.append(f"M{cx:.2f} {y}h{w:.2f}v{alt}h-{w:.2f}z")
        cx += w
    return f'{placa}<path fill="{cor}" d="{"".join(d)}"/>'


def folha(w, h, c, corpo, titulo, estilo=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
            f"<title>{titulo}</title>{estilo}"
            f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="5" fill="{c["papel"]}" stroke="{c["linha"]}" stroke-width="1.5"/>'
            f"{corpo}</svg>\n")


def linha(x1, y1, x2, y2, c):
    return f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{c["linha"]}" stroke-width="1.5"/>'


def campo(rotulo, valores, x, y, c, tam=20):
    s = texto(rotulo, x, y + 22, 13, c["rotulo"], 500, 92)[0]
    for i, v in enumerate(valores):
        s += texto(v, x, y + 47 + i * 26, tam, c["tinta"], 600, 98)[0]
    return s


def carimbo(cx, cy, tam, c):
    desenho, larg = texto(CARIMBO, 0, tam * 0.36, tam, c["carimbo"], 800, 96)
    pw, ph = larg + tam * 1.1, tam * 1.9
    return (f'<g transform="translate({cx} {cy}) rotate(-7)"><g class="carimbo">'
            f'<rect x="{-pw / 2:.1f}" y="{-ph / 2:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="4" fill="{c["papel"]}" '
            f'stroke="{c["carimbo"]}" stroke-width="3"/>'
            f'<g transform="translate({-larg / 2:.1f} 0)">{desenho}</g></g></g>')


ESTILO = ("<style>@media (prefers-reduced-motion:no-preference){.carimbo{animation:bater .32s cubic-bezier(.3,0,.2,1) .7s backwards}}"
          "@keyframes bater{from{opacity:0;transform:scale(1.7)}}</style>")


def cabecalho(c, celular):
    titulo = f"{NOME}, {PAPEL.lower()}"
    if celular:
        w = 440
        s = texto("Emitente", 18, 24, 13, c["rotulo"], 500, 92)[0] + texto(NOME, 17, 66, 40, c["tinta"], 800, 112)[0]
        s += texto(PAPEL, 18, 96, 20, c["tinta"], 500, 100)[0] + linha(1, 116, w - 1, 116, c)
        s += texto("Chave de acesso", 18, 138, 13, c["rotulo"], 500, 92)[0] + barras(ENDERECO, 18, 150, w - 36, 56, c)
        s += texto(ENDERECO, 18, 230, 19, c["tinta"], 600, 98)[0] + linha(1, 248, w - 1, 248, c)
        s += campo("Natureza da operação", NATUREZA, 18, 248, c, 18) + linha(1, 340, w - 1, 340, c)
        (a, b), (d, e), (f, g), (h, i) = CAMPOS
        s += campo(a, [b], 18, 340, c, 19) + campo(d, [e], 248, 340, c, 19) + linha(1, 402, w - 1, 402, c)
        s += campo(f, [g], 18, 402, c, 19) + campo(h, [i], 248, 402, c, 19) + linha(230, 340, 230, 465, c)
        return folha(w, 466, c, s + carimbo(362, 434, 12.5, c), titulo, ESTILO)
    w = 880
    s = texto("Emitente", 22, 26, 13, c["rotulo"], 500, 92)[0] + texto(NOME, 20, 82, 46, c["tinta"], 800, 112)[0]
    s += texto(PAPEL, 22, 122, 23, c["tinta"], 500, 100)[0] + linha(470, 1, 470, 148, c) + linha(1, 148, w - 1, 148, c)
    s += texto("Chave de acesso", 490, 26, 13, c["rotulo"], 500, 92)[0] + barras(ENDERECO, 490, 38, 370, 64, c)
    s += texto(ENDERECO, 490, 130, 19, c["tinta"], 600, 98)[0]
    s += campo("Natureza da operação", [" ".join(NATUREZA)], 22, 148, c) + linha(1, 214, w - 1, 214, c)
    for (rotulo, valor), x in zip(CAMPOS, (22, 292, 532, 792)):
        s += campo(rotulo, [valor], x, 214, c) + (linha(x - 20, 214, x - 20, 279, c) if x > 22 else "")
    return folha(w, 280, c, s + carimbo(744, 181, 21, c), titulo, ESTILO)


def ferramentas(c, celular, icones):
    colunas, w, alt = (3, 440, 84) if celular else (6, 880, 88)
    lc = w / colunas
    linhas = -(-len(FERRAMENTAS) // colunas)
    h = linhas * alt + 2
    s = "".join(linha(1, 1 + i * alt, w - 1, 1 + i * alt, c) for i in range(1, linhas))
    s += "".join(linha(round(i * lc, 1), 1, round(i * lc, 1), h - 1, c) for i in range(1, colunas))
    for i, (slug, nome) in enumerate(FERRAMENTAS):
        cx, y = (i % colunas + 0.5) * lc, 1 + (i // colunas) * alt
        s += f'<path fill="{c["tinta"]}" transform="translate({cx - 14:.1f} {y + 15}) scale({28 / 24:.4f})" d="{icones[slug]}"/>'
        meia = texto(nome, 0, 0, 16, c["tinta"], 600, 96)[1] / 2
        s += texto(nome, cx - meia, y + alt - 18, 16, c["tinta"], 600, 96)[0]
    return folha(w, h, c, s, "Ferramentas: " + ", ".join(n for _, n in FERRAMENTAS))


if __name__ == "__main__":
    icones = {}
    for slug, _ in FERRAMENTAS:
        svg = baixar(f"simple-icons@16/icons/{slug}.svg").decode()
        icones[slug] = re.search(r'<path d="([^"]+)"', svg).group(1)
    for tema, c in TEMAS.items():
        for celular in (False, True):
            sufixo = tema + ("-celular" if celular else "")
            (AQUI / f"cabecalho-{sufixo}.svg").write_text(cabecalho(c, celular), encoding="utf-8")
            (AQUI / f"ferramentas-{sufixo}.svg").write_text(ferramentas(c, celular, icones), encoding="utf-8")
    print("imagens geradas em", AQUI)
