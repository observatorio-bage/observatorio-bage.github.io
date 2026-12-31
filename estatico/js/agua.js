const n = (v, c = 1) => v.toLocaleString('pt-BR', {minimumFractionDigits: c, maximumFractionDigits: c});
const balao = (titulo, linhas) => {
  const d = document.createElement('div'), b = document.createElement('b'); b.textContent = titulo; d.append(b);
  linhas.forEach(l => { const p = document.createElement('div'); p.textContent = l; d.append(p); }); return d;
};
const mapa = L.map('mapa', {scrollWheelZoom: false});
mapa.on('focus', () => mapa.scrollWheelZoom.enable()).on('blur', () => mapa.scrollWheelZoom.disable());
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 19, opacity: .5, attribution: '© colaboradores do <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(mapa);
const semNome = f => f.properties.arroio === 'Sem nome confirmado', porNome = {};
const estilo = f => ({color: semNome(f) ? '#6b7f8c' : '#1267b3', weight: 3.5});
const bacias = L.geoJSON(AGUA.bacias, {style: f => ({color: '#0f6b5c', weight: f.properties.nivel === 'bacia total' ? 2.5 : 1.5, dashArray: '6 5', fillColor: '#127a6b', fillOpacity: f.properties.nivel === 'bacia total' ? .04 : .08}),
  onEachFeature: (f, c) => c.bindPopup(balao((f.properties.nivel === 'bacia total' ? '' : 'Sub-bacia: ') + f.properties.bacia, [n(f.properties.area_km2) + ' km²', 'Contorno provisório']))}).addTo(mapa);
const arroios = L.geoJSON(AGUA.arroios, {style: estilo, onEachFeature: (f, c) => {
  porNome[f.properties.arroio] = c;
  c.bindPopup(balao(f.properties.arroio, semNome(f) ? ['Você sabe o nome? Escreva para nós.'] : [n(f.properties.extensao_km) + ' km mapeados, com os braços'])).bindTooltip(f.properties.arroio, {sticky: true});
}}).addTo(mapa);
const camadas = {arroios, bacias};
document.querySelectorAll('[data-camada]').forEach(i => { i.checked = true; i.addEventListener('change', () => {
  const c = camadas[i.dataset.camada];
  if (!i.checked) return c.remove();
  c.addTo(mapa); if (c === bacias) c.bringToBack();
}); });
document.querySelectorAll('[data-arroio]').forEach(b => b.addEventListener('click', () => {
  const caixa = document.querySelector('[data-camada=arroios]'); if (!caixa.checked) caixa.click();
  arroios.setStyle(estilo);
  document.querySelectorAll('[data-arroio]').forEach(o => o.setAttribute('aria-pressed', o === b));
  const c = porNome[b.dataset.arroio]; c.setStyle({color: '#c2570c', weight: 6}).bringToFront(); mapa.fitBounds(c.getBounds(), {padding: [30, 30]});
}));
mapa.fitBounds(bacias.getBounds());
