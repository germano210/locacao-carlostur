"""T70 (05/12; pedido do John): na imagem da prévia do link, o logo CARLOSTUR do site no centro, no lugar do nome
escrito (o resto igual à T65: foto escurecida, "FRETAMENTO DE ÔNIBUS · DESDE ano", traço e cidade). Se o nome
publicado no painel for outro, volta a ser escrito. Ícone da aba: ônibus de frente (ferramentas/gera_icones.py gera
favicon.svg/.ico, apple-touch-icon.png e os PNG do logo). ?v=3 nos ícones para o navegador trocar (05/12: o ícone virou o G8 realista de frente, gerado no Runway da foto real).
Antes tentei o G8 grande no meio; o John não gostou (05/12). Rodar depois do _patch_t69.py."""
import re
f = "app/app.py"
s = open(f, encoding="utf-8").read()
assert "logo-carlostur.png" not in s, "já aplicado"
R = [
('OG_MODELO = "1"', 'OG_MODELO = "3"'),   # 2 foi a versão com o G8 (descartada): não reaproveitar o arquivo dela
('''    nome = (nome or "Carlos Tur").strip()[:28]
    tam = 88
    while tam > 48 and d.textlength(nome, font=F("600", tam)) > 980:
        tam -= 4
    centro(178, nome, F("600", tam), (255, 254, 248))''',
'''    nome = (nome or "Carlos Tur").strip()[:28]
    if nome.lower().replace(" ", "") == "carlostur":   # T70: o logo do site no lugar do nome escrito
        lg = Image.open(SITE / "assets" / "logo-carlostur.png").convert("RGBA")
        lw = 760
        lg = lg.resize((lw, round(lg.height * lw / lg.width)), Image.LANCZOS)
        base = im.convert("RGBA"); base.alpha_composite(lg, ((W - lw) // 2, 196)); im = base.convert("RGB"); d = ImageDraw.Draw(im)
    else:
        tam = 88
        while tam > 48 and d.textlength(nome, font=F("600", tam)) > 980:
            tam -= 4
        centro(178, nome, F("600", tam), (255, 254, 248))'''),
('''"logo": f"{URL_SITE}/apple-touch-icon.png",''', '''"logo": f"{URL_SITE}/assets/logo-carlostur-escuro.png",'''),
]
for a, b in R:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
open(f, "w", encoding="utf-8", newline="\n").write(s)
for f in ("site/index.html", "site/painel.html", "site/privacidade.html", "site/termos.html", "site/guia-painel.html", "site/tlh.html"):
    s = open(f, encoding="utf-8").read()
    n = len(re.findall(r'href="/(favicon\.ico|favicon\.svg|apple-touch-icon\.png)"', s))
    assert n, f
    s = re.sub(r'href="/(favicon\.ico|favicon\.svg|apple-touch-icon\.png)"', r'href="/\1?v=3"', s)
    open(f, "w", encoding="utf-8", newline="\n").write(s)
print("ok T70")
