const NOMES = {asfalto: 'Asfalto', paralelepipedo: 'Paralelepípedo', intertravado: 'Bloco intertravado', sem_pavimento: 'Sem pavimento'};
const CORES = {asfalto: '#00907f', paralelepipedo: '#6d3fb0', intertravado: '#e8671b', sem_pavimento: '#8d7a62'};
const n = (v, c = 0) => v.toLocaleString('pt-BR', {minimumFractionDigits: c, maximumFractionDigits: c});
const balao = (titulo, linhas) => {
  const d = document.createElement('div'), b = document.createElement('b'); b.textContent = titulo; d.append(b);
  linhas.forEach(l => { const p = document.createElement('div'); p.textContent = l; d.append(p); }); return d;
};
// Os nomes vêm da base com maiúscula em todas as palavras: "Rua Dos Ferroviários".
const nomeVia = v => !v || v === 'Sem Nome' ? 'Via sem nome' : v.replace(/ (De|Da|Do|Das|Dos|E)(?= )/g, m => m.toLowerCase());
const mapa = L.map('mapa', {preferCanvas: true, scrollWheelZoom: false});
mapa.on('focus', () => mapa.scrollWheelZoom.enable()).on('blur', () => mapa.scrollWheelZoom.disable());
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 19, opacity: .55, attribution: '© colaboradores do <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(mapa);
// Uma só tela para todas as camadas: com duas, a de cima bloqueia o clique na de baixo.
const tela = L.canvas({tolerance: 5});
const camadas = {
  limite: L.geoJSON(CAMADAS.limite, {renderer: tela, interactive: false, style: {color: '#12264a', weight: 3, fill: false}}),
  distritos: L.geoJSON(CAMADAS.distritos, {renderer: tela, style: {color: '#12264a', weight: 1.2, dashArray: '5 4', fillColor: '#127a6b', fillOpacity: .06},
    onEachFeature: (f, c) => c.bindPopup(balao('Distrito de ' + f.properties.distrito, [n(f.properties.populacao_2022) + ' habitantes em 2022', n(f.properties.area_km2, 1) + ' km²']))}),
  vias: L.geoJSON(CAMADAS.vias, {renderer: tela, style: f => ({color: CORES[f.properties.pavimento], weight: 2.4}),
    onEachFeature: (f, c) => c.bindPopup(balao(nomeVia(f.properties.via), [NOMES[f.properties.pavimento], 'Trecho de ' + n(f.properties.trecho_km, 2) + ' km']))})
};
['distritos', 'limite', 'vias'].forEach(c => camadas[c].addTo(mapa));
document.querySelectorAll('[data-camada]').forEach(i => { i.checked = true; i.addEventListener('change', () => {
  const c = camadas[i.dataset.camada];
  if (!i.checked) return c.remove();
  c.addTo(mapa); if (i.dataset.camada === 'distritos') c.bringToBack();
}); });
const ver = {cidade: () => mapa.setView([-31.331, -54.107], 13), municipio: () => mapa.fitBounds(camadas.limite.getBounds())};
document.querySelectorAll('[data-ver]').forEach(b => b.addEventListener('click', ver[b.dataset.ver]));
ver.cidade();

// Busca de rua: ignora acentos e aceita abreviações e números por extenso.
const IGUAIS = {av: 'avenida', r: 'rua', trav: 'travessa', tv: 'travessa', gen: 'general', gal: 'general', cel: 'coronel', mal: 'marechal', dr: 'doutor', pres: 'presidente', prof: 'professor', cap: 'capitao', ten: 'tenente', sgt: 'sargento', pe: 'padre', sta: 'santa', sto: 'santo', sen: 'senador', eng: 'engenheiro',
  um: '1', dois: '2', tres: '3', quatro: '4', cinco: '5', seis: '6', sete: '7', oito: '8', nove: '9', dez: '10', onze: '11', doze: '12', treze: '13', quatorze: '14', quinze: '15', vinte: '20'};
const palavras = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().split(/[^a-z0-9]+/).filter(Boolean)
  .map(p => IGUAIS[p] || p.replace(/^0+(?=\d)/, '')).filter(p => !['de', 'da', 'do', 'das', 'dos', 'e'].includes(p));
const ruas = new Map();
CAMADAS.vias.features.forEach(f => {
  if (!f.properties.via || f.properties.via === 'Sem Nome') return;
  const p = palavras(f.properties.via), chave = p.join(' ');
  const rua = ruas.get(chave) || {nome: '', p, chave, trechos: [], km: {}};
  const nome = nomeVia(f.properties.via), acentos = t => t.normalize('NFD').length;
  if (acentos(nome) > acentos(rua.nome)) rua.nome = nome;
  rua.trechos.push(f); rua.km[f.properties.pavimento] = (rua.km[f.properties.pavimento] || 0) + f.properties.trecho_km;
  ruas.set(chave, rua);
});
const TIPOS = ['rua', 'avenida', 'travessa', 'estrada', 'viela', 'beco', 'alameda', 'corredor'];
const procurar = texto => {
  const q = palavras(texto); if (!q.length) return [];
  const nota = r => { const p = TIPOS.includes(r.p[0]) && !TIPOS.includes(q[0]) ? r.p.slice(1) : r.p; return p.join(' ') === q.join(' ') ? 0 : q.every((x, i) => p[i] && p[i].startsWith(x)) ? 1 : 2; };
  return [...ruas.values()].filter(r => q.every(x => r.p.some(y => y.startsWith(x)))).map(r => [nota(r), r])
    .sort((a, b) => a[0] - b[0] || a[1].nome.localeCompare(b[1].nome, 'pt-BR', {numeric: true}));
};
const campo = document.getElementById('rua'), lista = document.getElementById('sugestoes'), resultado = document.getElementById('resultado');
let realce, achadas = [], atual = -1;
const el = (tag, texto, classe) => { const e = document.createElement(tag); if (texto) e.textContent = texto; if (classe) e.className = classe; return e; };
const fechar = () => { lista.hidden = true; atual = -1; campo.setAttribute('aria-expanded', 'false'); campo.removeAttribute('aria-activedescendant'); };
const tipos = r => Object.keys(r.km).sort((a, b) => r.km[b] - r.km[a]);
function mostrar(r) {
  fechar(); campo.value = r.nome; resultado.className = 'resultado cheio';
  const total = Object.values(r.km).reduce((a, b) => a + b, 0), semPav = r.km.sem_pavimento || 0;
  const frase = !semPav ? 'Tem pavimento em toda a extensão mapeada.' : semPav === total ? 'Não tem pavimento.' : 'Tem pavimento em parte da extensão.';
  const ul = el('ul');
  tipos(r).forEach(t => { const li = el('li'), i = el('i'); i.style.background = CORES[t]; li.append(i, NOMES[t] + ': ' + (r.km[t] < .01 ? 'menos de 0,01' : n(r.km[t], 2)) + ' km'); ul.append(li); });
  const aviso = el('p', 'Dados do GeoVias, atualizados no final de 2025. Obras mais recentes podem não aparecer. Ruas com o mesmo nome aparecem juntas. ', 'nota'), a = el('a', 'Avise se algo estiver errado');
  a.href = 'contato.html'; aviso.append(a, '.');
  resultado.replaceChildren(el('h2', r.nome), el('p', frase, 'frase'), ul, aviso);
  if (realce) realce.remove();
  const fc = {type: 'FeatureCollection', features: r.trechos};
  realce = L.layerGroup([L.geoJSON(fc, {renderer: tela, interactive: false, style: {color: '#12264a', weight: 11}}), L.geoJSON(fc, {renderer: tela, interactive: false, style: {color: '#ffd84d', weight: 7}}), L.geoJSON(fc, {renderer: tela, interactive: false, style: f => ({color: CORES[f.properties.pavimento], weight: 3})})]).addTo(mapa);
  mapa.fitBounds(L.geoJSON(fc).getBounds(), {maxZoom: 16, padding: [40, 40]});
  history.replaceState(null, '', '?rua=' + encodeURIComponent(r.nome));
}
function sugerir() {
  achadas = procurar(campo.value).slice(0, 8).map(x => x[1]); atual = -1; campo.removeAttribute('aria-activedescendant');
  lista.replaceChildren(...achadas.map((r, i) => { const li = el('li', r.nome); li.id = 'rua-' + i; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', 'false');
    li.append(el('small', tipos(r).map(t => NOMES[t]).join(', '))); li.addEventListener('mousedown', ev => ev.preventDefault()); li.addEventListener('click', () => mostrar(r)); return li; }));
  lista.hidden = !achadas.length; campo.setAttribute('aria-expanded', String(!!achadas.length));
}
function buscar(texto) {
  const a = procurar(texto);
  if (a.length && (a.length === 1 || (a[0][0] === 0 && a[1][0] > 0))) return mostrar(a[0][1]);
  if (realce) { realce.remove(); realce = null; }
  resultado.className = 'resultado cheio';
  if (!a.length) { fechar(); return resultado.replaceChildren(el('h2', 'Nenhuma rua encontrada'), el('p', 'Tente só uma parte do nome, sem "Rua" ou "Avenida". O mapa cobre a área urbana, e algumas vias ainda estão sem nome na base.')); }
  const ul = el('ul', '', 'opcoes');
  a.slice(0, 12).forEach(([, r]) => { const li = el('li'), b = el('button', r.nome); b.type = 'button'; b.addEventListener('click', () => mostrar(r)); li.append(b); ul.append(li); });
  fechar(); resultado.replaceChildren(el('h2', 'Qual destas ruas?'), ul, ...(a.length > 12 ? [el('p', 'Há mais ' + (a.length - 12) + '. Escreva um pouco mais do nome.', 'nota')] : []));
}
campo.addEventListener('input', sugerir);
campo.addEventListener('blur', fechar);
campo.addEventListener('keydown', ev => {
  if (ev.key === 'Escape' && !lista.hidden) { ev.preventDefault(); return fechar(); }
  if (!['ArrowDown', 'ArrowUp'].includes(ev.key) || !achadas.length) return;
  ev.preventDefault(); lista.hidden = false; campo.setAttribute('aria-expanded', 'true');
  atual = (atual + (ev.key === 'ArrowDown' ? 1 : atual < 0 ? 0 : -1) + achadas.length) % achadas.length;
  [...lista.children].forEach((li, i) => li.setAttribute('aria-selected', String(i === atual)));
  campo.setAttribute('aria-activedescendant', 'rua-' + atual); lista.children[atual].scrollIntoView({block: 'nearest'});
});
document.getElementById('busca').addEventListener('submit', ev => { ev.preventDefault(); if (atual >= 0) mostrar(achadas[atual]); else if (campo.value.trim()) buscar(campo.value); });
const pedida = new URLSearchParams(location.search).get('rua');
if (pedida) { campo.value = pedida; buscar(pedida); }
