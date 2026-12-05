"""T71 (05/12; pedido do John): título da página só "CarlosTur"; descrição com o carro-chefe da empresa, o fretamento
de vans para transporte de funcionários (eles fretam mais vans que ônibus). Muda o <title>, a description, as
etiquetas da prévia (og), a ficha do Google (JSON-LD) e a simulação da prévia no painel. Rodar depois do _patch_t70.py."""
TIT = "CarlosTur"
DESC = "Fretamento de vans e de ônibus para excursões, turismo e transporte de funcionários, com sede em Santo Antônio da Patrulha (RS). Orçamento no WhatsApp."
assert len(DESC) <= 160
DESC_V = "Fretamento de ônibus para excursões e turismo em grupo, de Santo Antônio da Patrulha (RS). Veja o ônibus por dentro e peça o orçamento no WhatsApp."
f = "site/index.html"
s = open(f, encoding="utf-8").read()
R = [
("<title>Carlos Tur · Fretamento de ônibus e turismo | Santo Antônio da Patrulha, RS</title>", f"<title>{TIT}</title>"),
(f'<meta name="description" content="{DESC_V}">', f'<meta name="description" content="{DESC}">'),
(f'<meta property="og:description" content="{DESC_V}">', f'<meta property="og:description" content="{DESC}">'),
('<meta property="og:site_name" content="Carlos Tur · Fretamento de ônibus">', f'<meta property="og:site_name" content="{TIT}">'),
('<meta property="og:title" content="Carlos Tur · Fretamento de ônibus em Santo Antônio da Patrulha">', f'<meta property="og:title" content="{TIT}">'),
('<meta property="og:image:alt" content="Carlos Tur, fretamento de ônibus desde 2001, Santo Antônio da Patrulha">',
 '<meta property="og:image:alt" content="CarlosTur, fretamento de vans e ônibus desde 2001, Santo Antônio da Patrulha">'),
]
for a, b in R:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
open(f, "w", encoding="utf-8", newline="\n").write(s)
f = "app/app.py"
s = open(f, encoding="utf-8").read()
a = '"description": "Fretamento de ônibus para excursões e turismo em grupo.",'
assert s.count(a) == 1
s = s.replace(a, '"description": "Fretamento de vans e de ônibus para excursões, turismo e transporte de funcionários.",')
open(f, "w", encoding="utf-8", newline="\n").write(s)
f = "site/painel.html"
s = open(f, encoding="utf-8").read()
a = f'tt="Carlos Tur · Fretamento de ônibus em Santo Antônio da Patrulha",ds="{DESC_V}"'
assert s.count(a) == 1
s = s.replace(a, f'tt="{TIT}",ds="{DESC}"')
open(f, "w", encoding="utf-8", newline="\n").write(s)
print("ok T71")
