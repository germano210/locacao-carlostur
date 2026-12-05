"""T70 (05/12): gera o ícone da aba (ônibus de frente) e o logo CARLOSTUR em PNG a partir dos SVG desta pasta.
Precisa de:  pip install resvg-py pillow      Rodar na raiz do projeto:  python ferramentas/gera_icones.py"""
import io, pathlib
import resvg_py
from PIL import Image
F = pathlib.Path(__file__).resolve().parent; SITE = F.parent / "site"
def png(svg, w, h):
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=(F / svg).read_text(), width=w, height=h)))).convert("RGBA")
(SITE / "favicon.svg").write_text((F / "favicon-onibus.svg").read_text(), encoding="utf-8")
ic = [png("favicon-onibus.svg", n, n) for n in (16, 32, 48)]
ic[2].save(SITE / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)], append_images=ic[:2])
png("apple-touch-onibus.svg", 180, 180).convert("RGB").save(SITE / "apple-touch-icon.png", optimize=True)
png("logo-branco.svg", 1600, 146).save(SITE / "assets" / "logo-carlostur.png", optimize=True)      # para a imagem da prévia
png("logo-escuro.svg", 1600, 146).save(SITE / "assets" / "logo-carlostur-escuro.png", optimize=True)  # para o Google (fundo claro)
print("ok ícones e logo")
