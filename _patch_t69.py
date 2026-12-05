"""T69 (01/12): abertura rápida na volta (padrão navegação básica da TLH, item 5).
Medido: aparelho fraco demais para o 3D testava o cenário por ~4 s antes de cair no vídeo, e repetia o teste a cada F5
(3,7 s de espera de novo). Agora o site lembra por 3 dias que o 3D ficou lento naquele navegador e já abre no vídeo.
Marca 'ct-cena' no localStorage (só o modo e a data, nada que identifique; a privacidade já diz que o site guarda o
necessário no navegador). ?gl e ?completo continuam forçando o teste. A chegada do ônibus (abertura do artefato) fica igual.
Rodar depois do _patch_t68.py."""
f = "site/index.html"
s = open(f, encoding="utf-8").read()
assert "T69:" not in s, "já aplicado"
R = [
("""function toLoop(why) {
  if (root.classList.contains('no-gl')) return;
""", """function toLoop(why) {
  if (root.classList.contains('no-gl')) return;
  if (/^(lento|caiu)/.test(why)) { try { localStorage.setItem('ct-cena', JSON.stringify({ m: 'video', t: Date.now() })); } catch (e) { /* sem armazenamento */ } }   // T69
"""),
("""    if (window.CT_LEVE) throw new Error('modo leve');   // sem WebGL: imagem leve no lugar do cenário 3D
    worldOK = await World.init(""",
"""    if (window.CT_LEVE) throw new Error('modo leve');   // sem WebGL: imagem leve no lugar do cenário 3D
    if (!CENA && !/[?&](gl|completo)\\b/.test(location.search)) {   // T69: o 3D ficou lento aqui há pouco: abre direto no vídeo, sem testar de novo
      try { const m = JSON.parse(localStorage.getItem('ct-cena') || 'null'); if (m && m.m === 'video' && Date.now() - m.t < 3 * 864e5) { window.__lembrado = true; throw new Error('lembrado'); } } catch (e) { if (window.__lembrado) throw e; }
    }
    worldOK = await World.init("""),
("""    } else toLoop(window.__soft ? 'software' : 'sem-webgl');""",
 """    } else toLoop(window.__lembrado ? 'lembrado' : window.__soft ? 'software' : 'sem-webgl');"""),
]
for a, b in R:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
open(f, "w", encoding="utf-8", newline="\n").write(s)
print("ok T69")
