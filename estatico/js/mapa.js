const NOMES = {asfalto: 'Asfalto', paralelepipedo: 'Paralelepípedo', intertravado: 'Bloco intertravado', sem_pavimento: 'Sem pavimento'};
const CORES = {asfalto: '#00907f', paralelepipedo: '#6d3fb0', intertravado: '#e8671b', sem_pavimento: '#8d7a62'};
const n = (v, c = 0) => v.toLocaleString('pt-BR', {minimumFractionDigits: c, maximumFractionDigits: c});
const balao = (titulo, linhas) => {
  const d = document.createElement('div'), b = document.createElement('b'); b.textContent = titulo; d.append(b);
  linhas.forEach(l => { const p = document.createElement('div'); p.textContent = l; d.append(p); }); return d;
};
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
    onEachFeature: (f, c) => c.bindPopup(balao(f.properties.via || 'Via sem nome', [NOMES[f.properties.pavimento], 'Trecho de ' + n(f.properties.trecho_km, 2) + ' km']))})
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
