"""T66 (01/12): painel → Empresa → "Prévia no WhatsApp". O Carlos escolhe a foto de fundo (cenário do site ou as fotos
dos veículos), vê como fica enviado pelo celular (cartão grande) e pelo computador (só o quadrado do meio) e publica
junto com "Publicar no site" (empresa.pub.og). Servidor: /api/og-previa (logado) gera a prévia sem publicar.
Rodar depois do _patch_t65.py."""
# ---------- app/app.py ----------
f = "app/app.py"
s = open(f, encoding="utf-8").read()
assert "/api/og-previa" not in s, "já aplicado"
R = [
('''def og_arquivo(fundo, nome, ano):
    st = fundo.stat()
    v = hashlib.sha256(f"{OG_MODELO}|{fundo}|{st.st_mtime_ns}|{nome}|{ano}".encode()).hexdigest()[:10]
    dest = OG_DIR / f"og-{v}.jpg"''',
'''def og_arquivo(fundo, nome, ano, pasta=OG_DIR, fica=4):
    st = fundo.stat()
    v = hashlib.sha256(f"{OG_MODELO}|{fundo}|{st.st_mtime_ns}|{nome}|{ano}".encode()).hexdigest()[:10]
    pasta.mkdir(exist_ok=True)
    dest = pasta / f"og-{v}.jpg"'''),
('''                    velhos = sorted(OG_DIR.glob("og-*.jpg"), key=lambda p: p.stat().st_mtime)[:-4]''',
 '''                    velhos = sorted(pasta.glob("og-*.jpg"), key=lambda p: p.stat().st_mtime)[:-fica]'''),
('''@app.api_route("/og.jpg", methods=["GET", "HEAD"])''',
'''@app.get("/api/og-previa")
def og_previa(req: Request):
    """T66: a prévia que o painel mostra antes de publicar (foto de fundo, nome e ano ainda não publicados)."""
    u, e = logado(req)
    if e:
        return e
    p = req.query_params
    try:
        ano = int(p.get("ano") or "")
        assert 1900 < ano <= time.gmtime().tm_year
    except (ValueError, AssertionError):
        ano = ano_publicado()
    nome = re.sub(r"\\s+", " ", str(p.get("nome") or "")).strip()[:28] or "Carlos Tur"
    f, _ = og_arquivo(og_fundo(p.get("og")), nome, ano, OG_DIR / "previa", 12)
    return FileResponse(f, media_type="image/jpeg")


@app.api_route("/og.jpg", methods=["GET", "HEAD"])'''),
]
for a, b in R:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
open(f, "w", encoding="utf-8", newline="\n").write(s)

# ---------- site/painel.html ----------
f = "site/painel.html"
s = open(f, encoding="utf-8").read()
OGSEC = r'''function ogSec(E,P){const L=[["","Cenário do site","assets/scene-static.webp"]],vis=new Set([""]);(D.frota||[]).forEach((v=>(v.fotos||[]).forEach((f=>{const s=String(f&&f.s||"");if(!vis.has(s)&&/^(assets\/[A-Za-z0-9_\/-]+|\/midia\/[A-Za-z0-9_-]+)\.(webp|jpg)$/.test(s)){vis.add(s);L.push([s,(f.l||"").trim()||nomeOf(v),s])}}))));const cur=E.og||"",nome=(E.nome||"").trim()||"Carlos Tur",ano=String(E.desde||"").trim()||"2000",src=SRV.on?"api/og-previa?og="+encodeURIComponent(cur)+"&nome="+encodeURIComponent(nome)+"&ano="+encodeURIComponent(ano):"",tt="Carlos Tur · Fretamento de ônibus em Santo Antônio da Patrulha",ds="Fretamento de ônibus para excursões e turismo em grupo, de Santo Antônio da Patrulha (RS). Veja o ônibus por dentro e peça o orçamento no WhatsApp.",dm=esc(location.hostname||"carlostur.com.br"),tx="<b>"+tt+"</b><span>"+ds+"</span><em>"+dm+"</em>";return'<section class="ep1-sec ct-og'+(cur!==(P.og||"")?" ct-chg":"")+'"><h5>Prévia no WhatsApp<small>É o que aparece quando alguém manda o link do site numa conversa. Escolha a foto de fundo; o nome, o ano e a cidade vão por cima. Vai ao ar com o botão "Publicar no site" acima.</small></h5><div class="ct-ogf" role="group" aria-label="Foto de fundo da prévia">'+L.slice(0,24).map((([s,l,im])=>'<button type="button" aria-pressed="'+(s===cur)+'" data-og="'+esc(s)+'"><img src="'+esc(im)+'" alt="'+esc(l)+'" loading="lazy"></button>')).join("")+"</div>"+(src?'<div class="ct-ogp"><figure><figcaption>Enviado pelo celular</figcaption><div class="ct-wm"><img src="'+src+'" alt="Prévia: '+esc(nome)+', fretamento de ônibus desde '+esc(ano)+', Santo Antônio da Patrulha">'+tx+'</div></figure><figure><figcaption>Enviado pelo computador</figcaption><div class="ct-wd"><i aria-hidden="true" style="background-image:url(&quot;'+src+'&quot;)"></i><div>'+tx+'</div></div></figure></div><small class="ep1-h">No computador o WhatsApp mostra só o quadrado do meio da imagem. Quem já recebeu o link continua vendo a prévia antiga; os envios novos pegam a nova.</small>':'<small class="ep1-h">A prévia aparece com o painel no servidor.</small>')+"</section>"}'''
CSS = ('<style>/* T66: prévia no WhatsApp */.ct-ogf{display:grid;grid-template-columns:repeat(auto-fill,minmax(84px,1fr));gap:8px}'
       '.ct-ogf button{padding:0;border:2px solid transparent;border-radius:10px;overflow:hidden;aspect-ratio:4/3;background:var(--surf2);cursor:pointer;min-height:44px}'
       '.ct-ogf img{width:100%;height:100%;object-fit:cover;display:block}.ct-ogf [aria-pressed=true]{border-color:var(--acc);box-shadow:0 0 0 2px var(--acc)}'
       '.ct-ogf button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}'
       '.ct-ogp{display:grid;gap:14px;grid-template-columns:minmax(0,1fr)}@container (min-width:620px){.ct-ogp{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}'
       '.ct-ogp figure{margin:0;display:grid;gap:6px;align-content:start;min-width:0}.ct-ogp figcaption{font:600 12.5px var(--f-b);color:var(--mut)}'
       '.ct-wm,.ct-wd{background:#d9fdd3;border-radius:10px;padding:4px;color:#111b21;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;max-width:360px;min-width:0}'
       '.ct-wm{display:grid}.ct-wm img{width:100%;aspect-ratio:1200/630;object-fit:cover;border-radius:7px 7px 0 0;display:block}'
       '.ct-wm b,.ct-wd b{font-size:13.5px;line-height:1.3;padding:5px 8px 1px;display:block;font-weight:600}'
       '.ct-wm span,.ct-wd span{font-size:12.5px;line-height:1.35;color:#3b4a54;padding:0 8px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}'
       '.ct-wm em,.ct-wd em{font-style:normal;font-size:12px;color:#54656f;padding:2px 8px 6px;display:block}'
       '.ct-wd{display:flex;gap:4px;align-items:center}.ct-wd>i{flex:0 0 88px;height:88px;border-radius:7px;background-size:auto 100%;background-position:center;background-repeat:no-repeat}'
       '.ct-wd>div{min-width:0;display:grid}.ct-wd span{-webkit-line-clamp:1}</style>\n</head>')
R = [
('function conf(){const E=D.empresa,P=E.pub||{},ch=k=>(E[k]||"")!==(P[k]||""),mud=["nome","desde","wa","logo"].some(ch);',
 OGSEC + 'function conf(){const E=D.empresa,P=E.pub||{},ch=k=>(E[k]||"")!==(P[k]||""),mud=["nome","desde","wa","logo","og"].some(ch);'),
('</div></section>\'+\'<section class="ep1-sec"><h5>Senha do painel</h5>',
 '</div></section>\'+ogSec(E,P)+\'<section class="ep1-sec"><h5>Senha do painel</h5>'),
('E.pub={nome:E.nome,desde:E.desde,wa:E.wa,logo:E.logo}', 'E.pub={nome:E.nome,desde:E.desde,wa:E.wa,logo:E.logo,og:E.og||""}'),
('Object.assign(E,{nome:P.nome,desde:P.desde,wa:P.wa,logo:P.logo})', 'Object.assign(E,{nome:P.nome,desde:P.desde,wa:P.wa,logo:P.logo,og:P.og||""})'),
('qq("[data-e]",body).forEach((i=>i.onchange=()=>conf()));',
 'qq("[data-e]",body).forEach((i=>i.onchange=()=>conf()));qq("[data-og]",body).forEach((b=>b.onclick=()=>{E.og=b.dataset.og;save(true);conf();const n=q(\'[data-og="\'+CSS.escape(E.og)+\'"]\',body);if(n)n.focus()}));'),
('</head>', CSS),
]
assert "function ogSec" not in s, "já aplicado"
for a, b in R:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
open(f, "w", encoding="utf-8", newline="\n").write(s)
print("ok T66")
