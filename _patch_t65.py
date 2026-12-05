"""T65 (01/12): imagem da prévia do link no modelo da TLH, gerada pelo servidor (Pillow).
Foto de fundo escurecida; no centro o nome publicado, "FRETAMENTO DE ÔNIBUS · DESDE <ano>", um traço e a cidade,
na Poppins e nas cores do site. Refeita sozinha quando o painel publica nome, ano ou foto de fundo (empresa.pub.og):
o nome do arquivo e a versão (?v=) vêm do conteúdo. Guardada em <dados>/og/ (fica as 4 últimas). Rodar depois do _patch_t64.py."""
f = "app/app.py"
s = open(f, encoding="utf-8").read()
assert "def gera_og" not in s, "já aplicado"
A = '''OG_PADRAO = SITE / "assets" / "og.jpg"


def og_atual():
    """(arquivo, versão) da imagem da prévia. A versão muda quando a imagem muda."""
    st = OG_PADRAO.stat()
    return OG_PADRAO, hashlib.sha256(f"{st.st_mtime_ns}:{st.st_size}".encode()).hexdigest()[:10]
'''
B = '''OG_PADRAO = SITE / "assets" / "og.jpg"          # reserva, se a geração falhar
OG_FUNDO = SITE / "assets" / "scene-static.webp"  # fundo padrão: o cenário do site (desenho da TLH)
OG_DIR = DATA / "og"; OG_DIR.mkdir(exist_ok=True)
OG_MODELO = "1"                                   # mudar quando mudar o desenho: gera de novo para todo mundo
OG_LOCK = threading.Lock()


def og_fundo(rel) -> pathlib.Path:
    """Foto de fundo escolhida no painel: só do próprio site (assets/...) ou das fotos enviadas (/midia/...)."""
    rel = str(rel or "")
    if re.fullmatch(r"assets/[a-z0-9_/-]{1,80}\\.(webp|jpg)", rel):
        p = (SITE / rel).resolve()
        if p.is_file() and SITE in p.parents:
            return p
    m = re.fullmatch(r"/midia/([A-Za-z0-9_-]{1,80}\\.(webp|jpg))", rel)
    if m and (MIDIA / m.group(1)).is_file():
        return MIDIA / m.group(1)
    return OG_FUNDO


def gera_og(fundo: pathlib.Path, nome: str, ano: int, dest: pathlib.Path):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    W, H = 1200, 630
    im = ImageOps.fit(Image.open(fundo).convert("RGB"), (W, H), Image.LANCZOS)
    veu = Image.new("L", (W, H))                    # véu quase preto: mais escuro no centro e embaixo
    px = veu.load()
    for y in range(H):
        for x in range(0, W, 4):
            dx, dy = (x - W / 2) / (W / 2), (y - H / 2) / (H / 2)
            a = int(150 + 55 * max(0.0, 1 - (dx * dx * .6 + dy * dy)) + 40 * (y / H))
            for k in range(4):
                px[x + k, y] = min(a, 235)
    im = Image.composite(Image.new("RGB", (W, H), (9, 14, 22)), im, veu)
    d = ImageDraw.Draw(im)
    F = lambda p, t: ImageFont.truetype(str(SITE / "fonts" / f"poppins-{p}-latin.woff2"), t)
    def centro(y, txt, fonte, cor, esp=0):
        larg = sum(d.textlength(c, font=fonte) for c in txt) + esp * (len(txt) - 1)
        x = (W - larg) / 2
        for c in txt:
            d.text((x, y), c, font=fonte, fill=cor)
            x += d.textlength(c, font=fonte) + esp
    nome = (nome or "Carlos Tur").strip()[:28]
    tam = 88
    while tam > 48 and d.textlength(nome, font=F("600", tam)) > 980:
        tam -= 4
    centro(178, nome, F("600", tam), (255, 254, 248))
    centro(318, f"FRETAMENTO DE ÔNIBUS · DESDE {ano}", F("500", 25), (138, 188, 216), esp=4)
    d.rounded_rectangle((W / 2 - 34, 382, W / 2 + 34, 385), radius=2, fill=(138, 188, 216))
    centro(414, "Santo Antônio da Patrulha · RS", F("400", 29), (238, 234, 224))
    tmp = dest.with_suffix(".tmp")
    im.save(tmp, "JPEG", quality=82, optimize=True, progressive=True)
    tmp.replace(dest)


def og_atual():
    """(arquivo, versão) da imagem da prévia. A versão vem do que vai na imagem: muda quando o painel publica outra coisa."""
    pub = ((estado()[0] or {}).get("empresa") or {}).get("pub") or {}
    fundo, ano, nome = og_fundo(pub.get("og")), ano_publicado(), str(pub.get("nome") or "Carlos Tur")
    return og_arquivo(fundo, nome, ano)


def og_arquivo(fundo, nome, ano):
    st = fundo.stat()
    v = hashlib.sha256(f"{OG_MODELO}|{fundo}|{st.st_mtime_ns}|{nome}|{ano}".encode()).hexdigest()[:10]
    dest = OG_DIR / f"og-{v}.jpg"
    if not dest.is_file():
        try:
            with OG_LOCK:
                if not dest.is_file():
                    gera_og(fundo, nome, ano, dest)
                    velhos = sorted(OG_DIR.glob("og-*.jpg"), key=lambda p: p.stat().st_mtime)[:-4]
                    for p in velhos:
                        p.unlink(missing_ok=True)
        except Exception as e:  # sem imagem nova a prévia continua com a reserva
            print("og: não gerou", type(e).__name__, e, file=sys.stderr)
            st = OG_PADRAO.stat()
            return OG_PADRAO, hashlib.sha256(f"{st.st_mtime_ns}:{st.st_size}".encode()).hexdigest()[:10]
    return dest, v
'''
assert s.count(A) == 1
s = s.replace(A, B)
open(f, "w", encoding="utf-8", newline="\n").write(s)
print("ok T65")
