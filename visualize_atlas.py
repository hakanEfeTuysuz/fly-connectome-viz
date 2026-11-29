"""İnteraktif 3D beyin atlasını (brain_atlas.html) ve bağlantı matrisini (connectivity.html) üretir."""
import sys

from atlas_plot import (build_atlas_figure, build_connectivity_figure,
                        load_atlas, load_roi_meshes, load_skeletons)

neurons, edges = load_atlas()
skeletons = load_skeletons()
meshes = load_roi_meshes()

if skeletons is None or not meshes:
    print("UYARI: skeletons.csv veya roi_meshes.npz bulunamadı. "
          "Önce `python fetch_meshes.py` ve `python fetch_atlas.py` çalıştırın.")

atlas = build_atlas_figure(neurons, edges, skeletons, meshes)
atlas.write_html('brain_atlas.html', include_plotlyjs='cdn', full_html=True,
                 config={'displaylogo': False, 'scrollZoom': True})
print("brain_atlas.html oluşturuldu.")

conn = build_connectivity_figure(neurons, edges)
conn.write_html('connectivity.html', include_plotlyjs='cdn')
print("connectivity.html oluşturuldu.")

if '--no-show' not in sys.argv:
    atlas.show()
