const botao = document.querySelector('.menu-botao'), menu = document.getElementById('menu');
botao.addEventListener('click', () => botao.setAttribute('aria-expanded', menu.classList.toggle('aberto')));
document.addEventListener('keydown', ev => {
  if (ev.key !== 'Escape' || !menu.classList.contains('aberto')) return;
  menu.classList.remove('aberto'); botao.setAttribute('aria-expanded', 'false'); botao.focus();
});
document.querySelectorAll('.filtros').forEach(f => f.addEventListener('click', ev => {
  const b = ev.target.closest('button'); if (!b) return;
  f.querySelectorAll('button').forEach(o => o.setAttribute('aria-pressed', o === b));
  const chave = f.dataset.filtro;
  document.querySelectorAll(`[data-${chave}]`).forEach(i => {
    const v = i.dataset[chave];
    i.hidden = b.value && !(chave === 'eixo' ? v.split(' ').includes(b.value) : v === b.value);
  });
  document.querySelectorAll('.grupo').forEach(g => { g.hidden = !g.querySelector('.projeto:not([hidden])'); });
  document.querySelectorAll('.ano').forEach(a => { a.hidden = !a.querySelector('.pub:not([hidden])'); });
}));
