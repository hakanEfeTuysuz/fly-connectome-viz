"""GitHub Pages için yayın sayfasını üretir: docs/index.html

Bölge yüzeyleri web için sadeleştirilir; böylece sayfa tarayıcıda hızlı açılır.
Kullanım: python make_site.py
"""
import base64
import hashlib
import os

from plotly.offline import get_plotlyjs, get_plotlyjs_version

from atlas_plot import (BG, MUTED, TEXT, build_atlas_figure, build_connectivity_figure,
                        load_atlas, load_roi_meshes, load_skeletons)
from regions import REGIONS, REGION_COLORS

MESH_CELL = 250  # yüzey sadeleştirme ızgarası (voksel; 1 voksel = 8 nm)
REPO = 'https://github.com/hakanEfeTuysuz/fly-connectome-viz'

# Alt kaynak bütünlüğü (SRI): Plotly CDN'den yüklenir; tarayıcı dosyanın SHA-384 özetini kontrol eder,
# CDN'deki dosya değişirse çalıştırmaz. Özet, kurulu plotly paketindeki aynı dosyadan hesaplanır
# (cdn.plot.ly/plotly-<sürüm>.min.js ile bayt bayt aynı), bu yüzden sürüm değişince kendiliğinden güncellenir.
PLOTLY_URL = f'https://cdn.plot.ly/plotly-{get_plotlyjs_version()}.min.js'
PLOTLY_SRI = 'sha384-' + base64.b64encode(hashlib.sha384(get_plotlyjs().encode()).digest()).decode()

neurons, edges = load_atlas()
skeletons = load_skeletons()

atlas = build_atlas_figure(neurons, edges, skeletons, load_roi_meshes(), mesh_cell=MESH_CELL)
atlas.update_layout(title=None, margin=dict(l=0, r=0, t=0, b=0), autosize=True)

conn = build_connectivity_figure(neurons, edges)
conn.update_layout(title=None, width=None, height=None, autosize=True,
                   margin=dict(l=150, r=30, t=20, b=120))

config = {'displaylogo': False, 'scrollZoom': True, 'responsive': True}
atlas_div = atlas.to_html(full_html=False, include_plotlyjs=False, div_id='atlas',
                          config=config, default_height='100%', default_width='100%')
conn_div = conn.to_html(full_html=False, include_plotlyjs=False, div_id='conn',
                        config=config, default_height='100%', default_width='100%')

legend_rows = '\n'.join(
    f'<li><span class="dot" style="background:{REGION_COLORS[name]}"></span>'
    f'<b>{name}</b> — {function}</li>'
    for name, function in REGIONS.values()
)

html = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Drosophila 3D Beyin Atlası</title>
<meta name="description" content="Meyve sineği beyninin 8 işlevsel bölgesi, gerçek nöron morfolojileri ve bölgeler arası bağlantılarla interaktif 3D atlası (FlyEM hemibrain).">
<script src="{PLOTLY_URL}" integrity="{PLOTLY_SRI}" crossorigin="anonymous" charset="utf-8"></script>
<style>
  :root {{ --bg: {BG}; --text: {TEXT}; --muted: {MUTED}; --line: #30363d; --panel: #0d1117; }}
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; background: var(--bg); color: var(--text);
    font-family: Inter, "Segoe UI", Helvetica, Arial, sans-serif; line-height: 1.5; }}
  a {{ color: #58a6ff; }}
  header {{ padding: 20px 24px 8px; display: flex; flex-wrap: wrap; gap: 8px 24px;
    align-items: baseline; justify-content: space-between; }}
  h1 {{ font-size: 1.5rem; margin: 0; }}
  h2 {{ font-size: 1.15rem; margin: 0 0 4px; }}
  .sub {{ color: var(--muted); margin: 2px 0 0; font-size: .92rem; }}
  #atlas-wrap {{ height: calc(100vh - 110px); min-height: 480px; }}
  #atlas-wrap > div, #conn-wrap > div {{ height: 100%; }}
  .hint {{ color: var(--muted); font-size: .85rem; padding: 0 24px; }}
  section {{ max-width: 1000px; margin: 40px auto; padding: 0 16px; }}
  .cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }}
  @media (max-width: 760px) {{ .cols {{ grid-template-columns: 1fr; }} #atlas-wrap {{ height: calc(100vw + 40px); min-height: 0; }} }}
  ul {{ padding-left: 0; list-style: none; margin: 8px 0; }}
  li {{ margin: 4px 0; }}
  .dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 8px; }}
  #conn-wrap {{ height: 640px; background: var(--panel); border: 1px solid var(--line);
    border-radius: 8px; margin-top: 12px; }}
  footer {{ color: var(--muted); font-size: .85rem; text-align: center; padding: 24px 16px 40px; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Drosophila Beyni — İşlevsel Bölge Atlası</h1>
    <p class="sub">FlyEM hemibrain v1.2.1 · 8 nöropil yüzeyi · {skeletons['bodyId'].nunique()} gerçek nöron morfolojisi</p>
  </div>
  <a href="{REPO}">Kaynak kod →</a>
</header>
<p class="hint">Sürükle: döndür · tekerlek: yakınlaştır · butonlar: hazır açılar ·
lejant: bölge gizle/göster · “Bölgeler arası bağlantı”: bağlantı yaylarını aç</p>
<div id="atlas-wrap">{atlas_div}</div>

<section class="cols">
  <div>
    <h2>Bölgeler</h2>
    <ul>{legend_rows}</ul>
  </div>
  <div>
    <h2>Ne görüyorsunuz?</h2>
    <p>Renkli yarı saydam yüzeyler, beyin bölgelerinin (nöropillerin) gerçek 3D şekilleridir.
    İçlerindeki çizgiler o bölgenin karakteristik nöronlarının iskeletleridir: örneğin
    Mushroom Body'de Kenyon hücreleri, Antennal Lobe'da koku bilgisini MB ve Lateral Horn'a
    taşıyan projeksiyon nöronları, Lobula'da lobula kolumnar nöronlar.</p>
    <p class="sub">Hemibrain optik lobun yalnızca bir kısmını kapsar; medulla bu yüzden kesiktir.</p>
  </div>
</section>

<section>
  <h2>Bölgeler arası bağlantı</h2>
  <p class="sub">Her nöron, sinapslarının en çok bulunduğu bölgeye atanır; bölge başına en güçlü
  300 nöron arasındaki sinapslar toplanır. Satır: gönderen, sütun: alan bölge.
  Koku yolağı (Antennal Lobe → Mushroom Body ve Lateral Horn) ve merkezi kompleks döngüsü
  (EB ↔ PB ↔ FB) açıkça görülür.</p>
  <div id="conn-wrap">{conn_div}</div>
</section>

<footer>
  Veri: <a href="https://www.janelia.org/project-team/flyem/hemibrain">Janelia FlyEM Hemibrain</a> (CC-BY) ·
  Scheffer et al. 2020, eLife 9:e57443 ·
  <a href="{REPO}">fly-connectome-viz</a>
</footer>
<script>
  // Dar ekranlarda lejantı gizle (bölge listesi sayfanın altında) ve butonları alta al
  function fitLegend() {{
    const narrow = window.innerWidth < 760;
    Plotly.relayout('atlas', {{
      'showlegend': !narrow,
      'updatemenus[0].font.size': narrow ? 10 : 12,
      'updatemenus[0].x': narrow ? 0.5 : 0.99,
      'updatemenus[0].xanchor': narrow ? 'center' : 'right',
      'updatemenus[0].y': narrow ? 0.01 : 0.99,
      'updatemenus[0].yanchor': narrow ? 'bottom' : 'top',
    }});
    if (narrow && !window._zoomedOut) {{  // dar ekranda beyin sığsın diye kamerayı uzaklaştır
      const eye = document.getElementById('atlas').layout.scene.camera.eye;
      Plotly.relayout('atlas', {{'scene.camera.eye': {{x: eye.x * 1.35, y: eye.y * 1.35, z: eye.z * 1.35}}}});
      window._zoomedOut = true;
    }}
  }}
  window.addEventListener('load', fitLegend);
  window.addEventListener('resize', fitLegend);
</script>
</body>
</html>
"""

os.makedirs('docs', exist_ok=True)
with open('docs/index.html', 'w', encoding='utf-8') as fh:
    fh.write(html)
open('docs/.nojekyll', 'w').close()  # GitHub Pages'in Jekyll işlemesini kapat
print(f"docs/index.html oluşturuldu ({os.path.getsize('docs/index.html') / 1e6:.1f} MB).")
