"""T68 (01/12): teclado no PC (padrão navegação básica da TLH).
- Com uma janela aberta ("Tudo o que tem a bordo", "Contato rápido", ficha de um item), ↑/↓ e PageUp/PageDown rolam a
  janela, não a página atrás (antes a página de trás andava e a janela ficava parada).
- Enter, sem nada em foco e sem janela, passeio ou mapa grande aberto, abre o "Contato rápido" (a ação principal).
Fica de fora: campos de texto, teclas com Ctrl/Alt/Shift/Cmd e o que outro código já tratou (defaultPrevented).
Rodar depois do _patch_t64.py."""
f = "site/index.html"
s = open(f, encoding="utf-8").read()
assert "T68:" not in s, "já aplicado"
A = "$('#stInside').addEventListener('click', enterBus);\n"
B = A + r"""/* T68: teclado no PC. Setas rolam a janela aberta; Enter sem foco abre o Contato rápido. */
document.addEventListener('keydown', e => {
  if (e.defaultPrevented || e.ctrlKey || e.altKey || e.metaKey || e.shiftKey || e.isComposing) return;
  const a = document.activeElement;
  if (a && a.matches('input, textarea, select, [contenteditable=""], [contenteditable="true"]')) return;
  const cp = $('#chipPop'), lb = $('#lightbox'), cpOn = cp && !cp.hidden;
  const passo = { ArrowDown: .2, ArrowUp: -.2, PageDown: .85, PageUp: -.85 }[e.key];
  if (passo) {
    const box = (cpOn && cp.querySelector('.cp-body')) || (openSheetEl && openSheetEl.querySelector('.sheet-body'));
    if (!box) return;                                   // sem janela: a página rola como sempre
    e.preventDefault();
    const suave = !matchMedia('(prefers-reduced-motion: reduce)').matches && !e.repeat;
    box.scrollBy({ top: passo * box.clientHeight, behavior: suave ? 'smooth' : 'auto' });
    return;
  }
  if (e.key !== 'Enter' || (a && a !== document.body && a !== document.documentElement)) return;
  const R = document.documentElement.classList;
  if (openSheetEl || cpOn || (lb && !lb.hidden) || ['in-tour', 'rm-full-on', 'pick-on', 'intro', 'incomp', 'cena'].some(c => R.contains(c))) return;
  const q = $('#heroQuote');
  if (q && q.offsetParent) { e.preventDefault(); q.click(); }
});
"""
assert s.count(A) == 1
s = s.replace(A, B)
open(f, "w", encoding="utf-8", newline="\n").write(s)
print("ok T68")
