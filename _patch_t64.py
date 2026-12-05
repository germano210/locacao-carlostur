"""T64 (01/12): prévia do link (WhatsApp, Facebook, Instagram, Telegram) no padrão da TLH (doc padroes/navegacao-basica.md).
- O HTML leva {{ORIGEM}} e {{OGV}}; o servidor troca pelo domínio de quem pediu (só domínios conhecidos: CT_ORIGENS,
  localhost e, no compose de teste, *.trycloudflare.com; o resto cai em carlostur.com.br) e pela versão da imagem.
- A imagem sai em /og.jpg?v=<versão>: trocar a imagem = versão nova = o WhatsApp busca de novo.
- Título "nome · profissão em cidade", descrição até 160 caracteres, og:image:type/alt, og:site_name.
Rodar depois do _patch_t58.py (site) e do _patch_t57.py (app)."""
import re
# ---------- site/index.html ----------
f = "site/index.html"
s = open(f, encoding="utf-8").read()
assert "{{ORIGEM}}" not in s, "já aplicado"
DESC = "Fretamento de ônibus para excursões e turismo em grupo, de Santo Antônio da Patrulha (RS). Veja o ônibus por dentro e peça o orçamento no WhatsApp."
assert len(DESC) <= 160, len(DESC)
i, j = s.index('<meta name="description"'), s.index('<meta name="twitter:card" content="summary_large_image">')
novo = (f'<meta name="description" content="{DESC}">\n'
        '<meta property="og:type" content="website">\n<meta property="og:locale" content="pt_BR">\n'
        '<meta property="og:site_name" content="Carlos Tur · Fretamento de ônibus">\n'
        '<meta property="og:title" content="Carlos Tur · Fretamento de ônibus em Santo Antônio da Patrulha">\n'
        f'<meta property="og:description" content="{DESC}">\n'
        '<meta property="og:url" content="{{ORIGEM}}/">\n'
        '<meta property="og:image" content="{{ORIGEM}}/og.jpg?v={{OGV}}">\n'
        '<meta property="og:image:type" content="image/jpeg">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
        '<meta property="og:image:alt" content="Carlos Tur, fretamento de ônibus desde 2001, Santo Antônio da Patrulha">\n')
s = s[:i] + novo + s[j:]
open(f, "w", encoding="utf-8", newline="\n").write(s)

# ---------- app/app.py ----------
f = "app/app.py"
s = open(f, encoding="utf-8").read()
R = [
('''    ano = ano_publicado()
    return HTMLResponse(_IDX["t"].replace("desde 2001", f"desde {ano}").replace("</head>", ficha_google(ano) + "\\n</head>", 1))''',
'''    ano = ano_publicado()
    _, v = og_atual()
    t = _IDX["t"].replace("desde 2001", f"desde {ano}").replace("</head>", ficha_google(ano) + "\\n</head>", 1)
    return HTMLResponse(t.replace("{{ORIGEM}}", origem_publica(req)).replace("{{OGV}}", v))


# ---------------- T64 · prévia do link ----------------
RE_HOST = re.compile(r"[a-z0-9.-]{1,253}(:\\d{1,5})?")


def origem_publica(req: Request) -> str:
    """https://domínio de quem pediu a página, para a prévia do link (as redes exigem endereço completo).
    Só domínios conhecidos; Host estranho cai no domínio oficial (nada de fora entra na página)."""
    host = (req.headers.get("host") or "").strip().lower()
    nome = host.split(":")[0]
    conhecido = RE_HOST.fullmatch(host) and (
        any(o.split("://", 1)[-1].lower() == host for o in ORIGENS) or nome in ("localhost", "127.0.0.1")
        or (TUNEL_TESTE and re.fullmatch(r"[a-z0-9-]+\\.trycloudflare\\.com", host)))
    if not conhecido:
        return URL_SITE
    https = req.headers.get("x-forwarded-proto", "").split(",")[0].strip() == "https" or (HTTPS and nome not in ("localhost", "127.0.0.1"))
    return ("https://" if https else "http://") + host


OG_PADRAO = SITE / "assets" / "og.jpg"


def og_atual():
    """(arquivo, versão) da imagem da prévia. A versão muda quando a imagem muda."""
    st = OG_PADRAO.stat()
    return OG_PADRAO, hashlib.sha256(f"{st.st_mtime_ns}:{st.st_size}".encode()).hexdigest()[:10]


@app.api_route("/og.jpg", methods=["GET", "HEAD"])
def og_imagem(req: Request):
    f, v = og_atual()
    longo = req.query_params.get("v") == v   # endereço com a versão certa nunca muda
    return FileResponse(f, media_type="image/jpeg",
                        headers={"Cache-Control": "public, max-age=31536000, immutable" if longo else "public, max-age=300"})'''),
('''def inicio():
    f = SITE / "index.html"''', '''def inicio(req: Request):
    f = SITE / "index.html"'''),
('''"image": f"{URL_SITE}/assets/og.jpg",''', '''"image": f"{URL_SITE}/og.jpg",'''),
]
assert "def origem_publica" not in s, "já aplicado"
for a, b in R:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
open(f, "w", encoding="utf-8", newline="\n").write(s)
print("ok T64")
