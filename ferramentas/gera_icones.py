"""T70 (05/12): gera o ícone da aba (o G8 de frente, realista) e o logo CARLOSTUR em PNG a partir dos SVG desta pasta.
Precisa de:  pip install resvg-py pillow      Rodar na raiz do projeto:  python ferramentas/gera_icones.py"""
import io, pathlib
import resvg_py
from PIL import Image
F = pathlib.Path(__file__).resolve().parent; SITE = F.parent / "site"
def png(svg, w, h):
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=(F / svg).read_text(), width=w, height=h)))).convert("RGBA")
# Ícone da aba (05/12, pedido do John): o G8 realista de frente. favicon-g8-frente.webp foi gerada no Runway a partir da
# foto real (assets/g8-ext.webp) e da lateral (assets/bus/g8-spr.webp), com o fundo azul do site (#23668e).
# (os desenhos favicon-onibus.svg e apple-touch-onibus.svg ficaram como reserva)
import base64
from PIL import ImageChops, ImageDraw
g8 = Image.open(F / "favicon-g8-frente.webp").convert("RGB")
fundo = Image.new("RGB", g8.size, g8.getpixel((8, 8)))
x0, y0, x1, y1 = ImageChops.difference(g8, fundo).convert("L").point(lambda v: 255 if v > 40 else 0).getbbox()
lado = int(max(x1 - x0, y1 - y0) * 1.06); cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
quad = g8.crop((cx - lado // 2, cy - lado // 2, cx - lado // 2 + lado, cy - lado // 2 + lado))
def icone(n, canto=.22):
    im = quad.resize((n, n), Image.LANCZOS).convert("RGBA")
    if canto:
        m = Image.new("L", (n * 4, n * 4)); ImageDraw.Draw(m).rounded_rectangle((0, 0, n * 4 - 1, n * 4 - 1), radius=int(n * 4 * canto), fill=255)
        im.putalpha(m.resize((n, n), Image.LANCZOS))
    return im
ic = [icone(n) for n in (16, 32, 48)]
ic[2].save(SITE / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)], append_images=ic[:2])
icone(180, 0).convert("RGB").save(SITE / "apple-touch-icon.png", optimize=True)   # o iPhone arredonda sozinho
b64 = io.BytesIO(); icone(64).save(b64, "PNG", optimize=True)
(SITE / "favicon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 64 64">'
    '<image width="64" height="64" xlink:href="data:image/png;base64,' + base64.b64encode(b64.getvalue()).decode() + '"/></svg>', encoding="utf-8")
png("logo-branco.svg", 1600, 146).save(SITE / "assets" / "logo-carlostur.png", optimize=True)      # para a imagem da prévia
png("logo-escuro.svg", 1600, 146).save(SITE / "assets" / "logo-carlostur-escuro.png", optimize=True)  # para o Google (fundo claro)
print("ok ícones e logo")
