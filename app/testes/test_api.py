"""Testes da API. Rodar:  cd app && python -m pytest -q testes"""
import io, json, os, sys, tempfile, pathlib

TMP = tempfile.mkdtemp()
os.environ.update(CT_DATA=TMP, CT_HTTPS="0")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import app as A  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

LOGIN, NOVA = "carlos@exemplo.com", "onibus-grande-2026"


def cliente():
    return TestClient(A.app, base_url="http://localhost")


def cria(login=LOGIN):
    s = A.senha_temporaria()
    A.ex("delete from usuarios where login=?", login)
    A.ex("insert into usuarios(login,nome,senha_hash,temp,papel,criado) values(?,?,?,?,?,?)",
         login, "Carlos", A.hash_senha(s), 1, "empresa", 0)
    A.ex("delete from tentativas")
    return s


def h(c):
    return {"X-CT": c.cookies.get("ct_c") or ""}


def pronto():
    """Usuário com senha definitiva e termo aceito, já logado."""
    s = cria(); c = cliente()
    assert c.post("/api/entrar", json={"login": LOGIN, "senha": s}).status_code == 200
    assert c.post("/api/senha", json={"atual": s, "nova": NOVA}, headers=h(c)).status_code == 200
    assert c.post("/api/aceite", json={"versao": A.ACEITE_VERSAO, "aceito": True}, headers=h(c)).status_code == 200
    return c


def test_hash():
    g = A.hash_senha("abc-def-ghi-123")
    assert A.confere_senha("abc-def-ghi-123", g) and not A.confere_senha("errada", g)
    assert "abc-def" not in g


def test_senha_fraca():
    assert A.senha_fraca("curta")
    assert A.senha_fraca("1234567890")
    assert A.senha_fraca("carlos-2026-xx", "carlos@x.com")
    assert not A.senha_fraca(NOVA, LOGIN)


def test_primeira_entrada_e_bloqueios():
    s = cria(); c = cliente()
    r = c.post("/api/entrar", json={"login": LOGIN, "senha": s})
    assert r.status_code == 200 and r.json()["temp"] is True
    ck = r.headers.get_list("set-cookie")
    assert any("ct_s=" in x and "HttpOnly" in x and "SameSite=strict" in x for x in ck)
    assert c.get("/api/painel").status_code == 403                          # temp: só pode trocar a senha
    assert c.post("/api/senha", json={"atual": s, "nova": NOVA}).status_code == 403   # sem X-CT
    assert c.post("/api/senha", json={"atual": s, "nova": "fraca"}, headers=h(c)).status_code == 400
    assert c.post("/api/senha", json={"atual": s, "nova": NOVA}, headers=h(c)).json()["aceite"] is True
    assert c.get("/api/painel").status_code == 403                          # falta o aceite
    assert c.post("/api/aceite", json={"versao": "x", "aceito": True}, headers=h(c)).status_code == 400
    assert c.post("/api/aceite", json={"versao": A.ACEITE_VERSAO, "aceito": True}, headers=h(c)).status_code == 200
    assert c.get("/api/painel").status_code == 200


def test_cinco_erros_bloqueiam():
    cria(); c = cliente()
    for _ in range(5):
        assert c.post("/api/entrar", json={"login": LOGIN, "senha": "errada-123456"}).status_code == 401
    assert c.post("/api/entrar", json={"login": LOGIN, "senha": "errada-123456"}).status_code == 429
    A.ex("delete from tentativas")


def test_origem_de_fora():
    c = pronto()
    r = c.put("/api/painel", content=b"{}", headers={**h(c), "Origin": "https://malicioso.com"})
    assert r.status_code == 403


def test_estado_publico_e_conflito():
    c = pronto()
    v = c.get("/api/painel").json()["versao"]
    D = {"frota": [{"id": "g8", "nome": "G8", "pub": {"nome": "G8"}}, {"id": "nova", "nome": "rascunho"}],
         "ordemPub": ["g8"], "disp": {"g8": {"tot": 1, "livre": 1}}, "empresa": {"nome": "Carlos Tur", "pub": {"nome": "Carlos Tur"}},
         "acesso": {"temp": False}, "contatos": [{"x": 1}]}
    r = c.put("/api/painel", json={"dados": D, "versao": v}, headers=h(c))
    assert r.status_code == 200
    assert c.put("/api/painel", json={"dados": D, "versao": v}, headers=h(c)).status_code == 409
    salvo = c.get("/api/painel").json()["dados"]
    assert "acesso" not in salvo and "contatos" not in salvo
    pub = cliente().get("/api/site").json()
    assert [f["id"] for f in pub["frota"]] == ["g8"] and pub["frota"][0]["dados"]["nome"] == "G8" and pub["disp"]["g8"]["livre"] == 1
    js = cliente().get("/api/site.js").text
    assert js.startswith("window.CT_PUB=") and "rascunho" not in js


def test_foto_sem_gps():
    from PIL import Image
    c = pronto()
    im = Image.new("RGB", (3000, 2000), (200, 100, 50))
    ex = Image.Exif(); ex[0x8825] = {2: (30.0, 1.0, 0.0)}; ex[0x010F] = "Camera"
    b = io.BytesIO(); im.save(b, "JPEG", exif=ex)
    assert Image.open(io.BytesIO(b.getvalue())).getexif()
    r = c.post("/api/midia", files={"arquivo": ("f.jpg", b.getvalue(), "image/jpeg")}, headers=h(c))
    assert r.status_code == 200, r.text
    out = Image.open(io.BytesIO(c.get(r.json()["url"]).content))
    assert max(out.size) == 1600 and not out.getexif() and not out.info.get("exif")
    assert c.post("/api/midia", files={"arquivo": ("x.txt", b"oi", "text/plain")}, headers=h(c)).status_code == 400


def test_video_em_partes():
    c = pronto()
    base = "/api/video?id=abc&total=2&tipo=video/mp4&veiculo=G8"
    assert c.post(base + "&parte=0", content=b"a" * 1000, headers=h(c)).json() == {"ok": True, "parte": 0}
    assert c.post(base + "&parte=1", content=b"b" * 10, headers=h(c)).json()["recebido"] is True
    vids = list((pathlib.Path(TMP) / "videos").glob("passeio-g8-*.mp4"))
    assert vids and vids[0].stat().st_size == 1010


def test_evento_anonimo_e_contatos():
    c = pronto()
    p = cliente()
    assert p.post("/api/evento", json={"tipo": "wa", "destino": "Gramado", "dados": {"o": "Porto Alegre", "p": 40, "b": "G8"}}).status_code == 204
    assert p.post("/api/evento", json={"tipo": "hack", "destino": "x"}).status_code == 204
    r = A.q1("select * from eventos order by id desc limit 1")
    assert r["destino"] == "Gramado" and "testclient" not in (r["dados"] or "")
    L = c.get("/api/contatos").json()["contatos"]
    assert L[0]["d"] == "Gramado" and L[0]["p"] == 40


def test_sair_e_cabecalhos():
    c = pronto()
    assert c.post("/api/sair", headers=h(c)).status_code == 200
    assert c.get("/api/painel").status_code == 401
    r = cliente().get("/")
    assert "frame-ancestors 'self'" in r.headers["content-security-policy"]   # painel v7: só o próprio site emoldura
    assert "frame-ancestors 'none'" in cliente().get("/painel").headers["content-security-policy"]
    assert cliente().get("/painel").headers["x-robots-tag"].startswith("noindex")
    assert "Disallow: /painel" in cliente().get("/robots.txt").text


def test_registro_marco_civil():
    A.ex("delete from registros")
    c = cliente()
    c.get("/", headers={"CF-Connecting-IP": "203.0.113.7"})
    c.get("/assets/map/vec23.json", headers={"CF-Connecting-IP": "203.0.113.7"})
    c.post("/api/evento", json={"tipo": "wa", "destino": "Torres"}, headers={"CF-Connecting-IP": "203.0.113.7"})
    rows = A.q("select ip,caminho from registros")
    assert [(r["ip"], r["caminho"]) for r in rows] == [("203.0.113.7", "/")]


def test_ano_sitemap_e_cli(capsys):
    c = pronto()
    assert "desde 2000" in cliente().get("/").text and "desde 2001" not in cliente().get("/").text
    v = c.get("/api/painel").json()["versao"]
    D = {"frota": [], "empresa": {"pub": {"desde": "1998", "wa": "(51) 99797-6191"}}}
    assert c.put("/api/painel", json={"dados": D, "versao": v}, headers=h(c)).status_code == 200
    assert "desde 1998" in cliente().get("/").text
    sm = cliente().get("/sitemap.xml")
    assert sm.headers["content-type"].startswith("application/xml") and "/termos.html</loc>" in sm.text
    assert "Sitemap: " in cliente().get("/robots.txt").text
    assert c.post("/api/sugestao", json={"texto": "Mostrar as viagens do mês"}, headers=h(c)).status_code == 200
    A._cli(["sugestoes"]); A._cli(["videos"])
    assert "Mostrar as viagens do mês" in capsys.readouterr().out


def test_tlh_nao_aceita_termo_da_carlos():
    s = A.senha_temporaria()
    A.ex("delete from usuarios where login='tlh@exemplo.com'")
    A.ex("insert into usuarios(login,nome,senha_hash,temp,papel,criado) values(?,?,?,?,?,?)",
         "tlh@exemplo.com", "TLH", A.hash_senha(s), 1, "tlh", 0)
    c = cliente()
    assert c.post("/api/entrar", json={"login": "tlh@exemplo.com", "senha": s}).status_code == 200
    r = c.post("/api/senha", json={"atual": s, "nova": "estrada-serra-2026"}, headers=h(c)).json()
    assert r["aceite"] is False and c.get("/api/painel").status_code == 200


def test_fila_da_tlh():
    c = pronto()   # usuário da empresa
    v = c.get("/api/painel").json()["versao"]
    D = {"frota": [{"id": "g8", "pub": {"nome": "G8"}}, {"id": "vnovo1", "pub": {"nome": "Micro novo", "lugares": 28, "fotos": [{"s": "/midia/x.webp"}]}}],
         "empresa": {"pub": {"logo": "/midia/logo.webp"}}}
    assert c.put("/api/painel", json={"dados": D, "versao": v}, headers=h(c)).status_code == 200
    assert c.get("/api/tlh/pedidos").status_code == 403          # empresa não vê a fila
    s = A.senha_temporaria()
    A.ex("delete from usuarios where login='fila@exemplo.com'")
    A.ex("insert into usuarios(login,nome,senha_hash,temp,papel,criado) values(?,?,?,?,?,?)", "fila@exemplo.com", "TLH", A.hash_senha(s), 0, "tlh", 0)
    t = cliente(); t.post("/api/entrar", json={"login": "fila@exemplo.com", "senha": s})
    it = t.get("/api/tlh/pedidos").json()["itens"]
    tipos = {i["tipo"] for i in it}
    assert {"modelo", "logo"} <= tipos and not any(i["chave"] == "modelo:g8" for i in it)
    assert t.post("/api/tlh/status", json={"chave": "modelo:vnovo1", "status": "producao", "nota": "fazendo sprite"}, headers=h(t)).status_code == 200
    assert t.post("/api/tlh/status", json={"chave": "x; drop", "status": "pronto"}, headers=h(t)).status_code == 400
    novo = [i for i in t.get("/api/tlh/pedidos").json()["itens"] if i["chave"] == "modelo:vnovo1"][0]
    assert novo["status"] == "producao" and novo["nota"] == "fazendo sprite"
    assert "cenario" in t.get("/api/eu").json() and "g8" in t.get("/api/eu").json()["cenario"]
    assert cliente().get("/tlh").status_code == 200 and "Disallow: /tlh" in cliente().get("/robots.txt").text


def test_site_recebe_dados_e_logo_so_aprovada():
    c = pronto()
    v = c.get("/api/painel").json()["versao"]
    D = {"frota": [{"id": "g8", "nome": "rascunho secreto", "pub": {"nome": "G8 Leito Novo", "lugares": 44, "pol": "leito", "tipo": "dd",
          "fotos": [{"s": "/midia/abc.webp", "l": "Salão"}, {"s": "javascript:alert(1)", "l": "x"}]}}],
         "empresa": {"pub": {"logo": "/midia/logo1.webp", "wa": "(51) 99797-6191"}}}
    assert c.put("/api/painel", json={"dados": D, "versao": v}, headers=h(c)).status_code == 200
    pub = cliente().get("/api/site").json()
    d = pub["frota"][0]["dados"]
    assert d["nome"] == "G8 Leito Novo" and d["lugares"] == 44 and d["fotos"] == [{"s": "/midia/abc.webp", "l": "Salão"}]
    assert "rascunho secreto" not in cliente().get("/api/site.js").text
    assert pub["empresa"]["logo"] == ""                                      # ainda não aprovada
    k = "logo:" + A.hashlib.sha256(b"/midia/logo1.webp").hexdigest()[:12]
    A.ex("insert into pedidos_status(chave,status) values(?, 'pronto') on conflict(chave) do update set status='pronto'", k)
    assert cliente().get("/api/site").json()["empresa"]["logo"] == "/midia/logo1.webp"


def test_veiculo_novo_vai_ao_site_com_itens():
    """T39: veículo publicado sem cenário da TLH sai em /api/site com fotos, itens a bordo ligados e extras; rascunho nunca."""
    c = pronto()
    b = c.get("/api/painel").json(); v = b["versao"]
    pub = {"nome": "Van Sprinter", "lugares": 15, "pol": "exec", "tipo": "van",
           "bordo": {"ar": {"on": True, "t": "Ar-condicionado"}, "tv": {"on": False, "t": "Monitores"},
                     "x y": {"on": True, "t": "chave inválida"}, "usb": {"on": True, "t": "  "}},
           "extras": [{"n": "Porta-copos", "o": "no meio"}, {"n": ""}],
           "fotos": [{"s": "/midia/abc123.webp", "l": "Van"}, {"s": "http://fora/x.webp", "l": "x"}]}
    D = {"frota": [{"id": "vnova1", "nome": "RASCUNHO", "pub": pub}, {"id": "vrasc", "nome": "Só rascunho", "pub": None}],
         "ordemPub": ["vnova1"], "disp": {}}
    assert c.put("/api/painel", json={"dados": D, "versao": v}, headers=h(c)).status_code == 200
    assert cliente().get("/api/site").json()["frota"] == []      # T39b: sem a TLH pôr no padrão, não vai ao site
    assert "Van Sprinter" not in cliente().get("/api/site.js").text
    orig = A.cenario_ids; A.cenario_ids = lambda: orig() + ["vnova1"]   # como se a TLH tivesse feito o cenário
    try:
        fr = cliente().get("/api/site").json()["frota"]
    finally:
        A.cenario_ids = orig
    assert [f["id"] for f in fr] == ["vnova1"]
    d = fr[0]["dados"]
    assert d["nome"] == "Van Sprinter" and d["lugares"] == 15 and d["tipo"] == "van"
    assert d["bordo"] == [["ar", "Ar-condicionado"]] and d["extras"] == ["Porta-copos"]
    assert d["fotos"] == [{"s": "/midia/abc123.webp", "l": "Van"}]
    assert "vnova1" not in A.cenario_ids() and {"g8", "b2501"} <= set(A.cenario_ids())


def test_roteiros_do_painel_e_site_emoldurado():
    """Painel v7: roteiros ligados vão ao site (só os ligados, com foto do próprio site); o site pode ser emoldurado só pelo
    mesmo endereço (site ao vivo no painel); painel e API continuam proibidos em quadro."""
    c = pronto()
    v = c.get("/api/painel").json()["versao"]
    D = {"frota": [], "roteiros": [
        {"id": "r1", "titulo": "Gramado", "dest": "Gramado", "destKey": "gramado", "dur": "1 dia", "inclui": ["a", "b", "c", "d", "e"],
         "src": "assets/dest/gramado.webp", "cred": "Autor, CC BY", "site": True},
        {"id": "r2", "titulo": "Fora", "site": False},
        {"id": "r3", "titulo": "Foto de fora", "src": "https://x.y/z.webp", "cred": "?", "site": True}]}
    assert c.put("/api/painel", json={"dados": D, "versao": v}, headers=h(c)).status_code == 200
    R = cliente().get("/api/site").json()["roteiros"]
    assert [r["titulo"] for r in R] == ["Gramado", "Foto de fora"]
    assert R[0]["inclui"] == ["a", "b", "c", "d"] and R[0]["src"] == "assets/dest/gramado.webp" and R[0]["kind"] == "serra"
    assert R[1]["src"] == "" and R[1]["cred"] == ""
    p = cliente()
    assert p.get("/").headers["x-frame-options"] == "SAMEORIGIN" and "frame-ancestors 'self'" in p.get("/").headers["content-security-policy"]
    for u in ("/painel", "/api/site"):
        r = p.get(u)
        assert r.headers["x-frame-options"] == "DENY" and "frame-ancestors 'none'" in r.headers["content-security-policy"]


def test_ficha_do_google():  # T57
    import json as J, re as R
    c = pronto()
    def ficha():
        t = cliente().get("/").text
        m = R.search(r'<script type="application/ld\+json">(.*?)</script>', t, R.S)
        assert m and t.index(m.group(0)) < t.index("</head>")
        return {g["@type"]: g for g in J.loads(m.group(1))["@graph"]}
    g = ficha()
    assert g["TravelAgency"]["telephone"] == "+55 51 99797-6191" and g["TravelAgency"]["foundingDate"] == "2000"
    assert g["TravelAgency"]["address"]["addressLocality"] == "Santo Antônio da Patrulha" and g["WebSite"]["name"] == "Carlos Tur"
    v = c.get("/api/painel").json()["versao"]
    D = {"frota": [], "empresa": {"pub": {"desde": "2001", "wa": "(51) 3662-1234"}}}
    assert c.put("/api/painel", json={"dados": D, "versao": v}, headers=h(c)).status_code == 200
    g = ficha()
    assert g["TravelAgency"]["telephone"] == "+55 51 3662-1234" and g["TravelAgency"]["foundingDate"] == "2001"
    assert "<lastmod>" in cliente().get("/sitemap.xml").text


def test_previa_do_link():  # T64
    import re as R
    from PIL import Image
    def og(**hd):
        t = cliente().get("/", headers=hd).text
        return dict(R.findall(r'<meta property="og:(image|url|title)" content="([^"]*)"', t)), t
    m, t = og(host="carlostur.com.br", **{"x-forwarded-proto": "https"})
    assert R.fullmatch(r"https://carlostur\.com\.br/og\.jpg\?v=[0-9a-f]{10}", m["image"]) and m["url"] == "https://carlostur.com.br/"
    assert "{{" not in t and m["title"] == "CarlosTur"
    m2, _ = og(host="evil.example", **{"x-forwarded-proto": "https"})          # Host estranho não entra na página
    assert m2["image"].startswith("https://carlostur.com.br/og.jpg?v=")
    m3, _ = og(host='x"><script>', )
    assert m3["url"] == "https://carlostur.com.br/"
    m4, _ = og()                                                                # teste local
    assert m4["url"] == "http://localhost/"
    v = m["image"].split("v=")[1]
    r = cliente().get("/og.jpg?v=" + v)
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and "immutable" in r.headers["cache-control"]
    assert len(r.content) < 300_000 and Image.open(io.BytesIO(r.content)).size == (1200, 630)
    assert "immutable" not in cliente().get("/og.jpg").headers["cache-control"]


def test_imagem_da_previa_muda_com_o_painel():  # T65
    import re as R
    c = pronto()
    v0 = R.search(r"og\.jpg\?v=([0-9a-f]{10})", cliente().get("/").text).group(1)
    def publica(pub):
        v = c.get("/api/painel").json()["versao"]
        assert c.put("/api/painel", json={"dados": {"frota": [], "empresa": {"pub": pub}}, "versao": v}, headers=h(c)).status_code == 200
        return R.search(r"og\.jpg\?v=([0-9a-f]{10})", cliente().get("/").text).group(1)
    v1 = publica({"desde": "1999", "og": "assets/g8-ext.webp"})
    assert v1 != v0 and cliente().get("/og.jpg?v=" + v1).headers["cache-control"].endswith("immutable")
    assert (A.OG_DIR / f"og-{v1}.jpg").is_file()
    for ruim in ("assets/../../app/app.py", "/midia/../carlostur.sqlite3", "https://evil.example/x.jpg"):
        assert A.og_fundo(ruim) == A.OG_FUNDO
    assert publica({"desde": "1999", "og": "assets/../../app/app.py"}) == publica({"desde": "1999"})


def test_previa_no_painel():  # T66
    c = pronto()
    assert cliente().get("/api/og-previa").status_code == 401
    r = c.get("/api/og-previa", params={"og": "assets/g8-ext.webp", "nome": "Carlos  Tur", "ano": "1998"})
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and r.headers["cache-control"] == "no-store"
    assert c.get("/api/og-previa", params={"og": "../../etc/passwd", "ano": "abc"}).status_code == 200
    assert len(list((A.OG_DIR / "previa").glob("og-*.jpg"))) >= 1
