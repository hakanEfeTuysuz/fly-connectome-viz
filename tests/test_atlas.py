"""Atlas kodunun testleri. neuPrint'e bağlanmaz, jeton gerektirmez; küçük yapay verilerle çalışır.

Çalıştır: python -m unittest discover -s tests -v
"""
import os
import re
import sys
import unittest

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from atlas_plot import (CAMERA_PRESETS, build_atlas_figure, build_connectivity_figure,  # noqa: E402
                        decimate_mesh, face_indices, region_matrix, skeleton_paths, to_anatomical)
from fetch_atlas import prune_twigs, simplify_skeleton  # noqa: E402
from regions import REGION_COLORS, REGIONS, ROI_BY_NAME, SIGNATURE_TYPES  # noqa: E402


def grid_mesh(n=40, size=1000.0):
    """n×n köşeli, üçgenlenmiş düz bir yüzey (sadeleştirme testleri için)."""
    xs = np.linspace(0, size, n)
    xx, yy = np.meshgrid(xs, xs)
    v = np.column_stack([xx.ravel(), yy.ravel(), np.zeros(n * n)]).astype(np.float32)
    idx = np.arange(n * n).reshape(n, n)
    a, b, c, d = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel()
    f = np.vstack([np.column_stack([a, b, d]), np.column_stack([a, d, c])]).astype(np.int32)
    return v, f


def skeleton(rows):
    """rows: (node, parent, x, y, z)"""
    return pd.DataFrame(rows, columns=['node', 'parent', 'x', 'y', 'z'])


def branched_skeleton():
    """Kök 1'den +x yönünde 30 düğümlük ana gövde; 10. düğümde 2 düğümlük kısa bir diken
    (≈ 200 voksel) ve 15. düğümde 10 düğümlük uzun bir yan dal (≈ 1000 voksel).
    Gövdenin son dallanmadan sonraki ucu da (15 → 30, 1500 voksel) diken sayılmayacak kadar uzundur."""
    rows = [(1, -1, 0, 0, 0)]
    rows += [(i, i - 1, (i - 1) * 100, 0, 0) for i in range(2, 31)]
    rows += [(101, 10, 900, 100, 0), (102, 101, 900, 200, 0)]
    rows += [(200 + k, 15 if k == 1 else 199 + k, 1400, 100 * k, 0) for k in range(1, 11)]
    return skeleton(rows)


class Koordinatlar(unittest.TestCase):
    def test_anatomik_eksenler_ve_kiralite(self):
        p = to_anatomical([[1, 2, 3]])
        np.testing.assert_array_equal(p, [[-1, 2, -3]])   # (sol→sağ, arka→ön, alt→üst)
        # y ekseni etrafında 180° dönme: aynalama değil, sağ-sol korunur
        M = np.diag([-1, 1, -1])
        self.assertEqual(round(np.linalg.det(M)), 1)

    def test_kamera_on_yan_ust(self):
        eye = {k: np.array([c['eye']['x'], c['eye']['y'], c['eye']['z']]) for k, c in CAMERA_PRESETS.items()}
        self.assertGreater(eye['Önden'][1], 0.99 * np.linalg.norm(eye['Önden']))       # +y: ön
        self.assertLess(eye['Arkadan'][1], -0.99 * np.linalg.norm(eye['Arkadan']))     # −y: arka
        self.assertGreater(eye['Yandan'][0], 0.99 * np.linalg.norm(eye['Yandan']))     # +x: sineğin sağı
        self.assertGreater(eye['Üstten'][2], 0.99 * np.linalg.norm(eye['Üstten']))     # +z: üst
        for c in CAMERA_PRESETS.values():
            self.assertEqual(c['up'], dict(x=0, y=0, z=1))


class Yuzeyler(unittest.TestCase):
    def test_sadelestirme_gecerli_bir_yuzey_uretir(self):
        v, f = grid_mesh()
        nv, nf = decimate_mesh(v, f, cell=100)
        self.assertLess(len(nv), len(v) / 3)
        self.assertTrue(len(nf) > 0 and nf.min() >= 0 and nf.max() < len(nv))
        self.assertTrue(np.all((nf[:, 0] != nf[:, 1]) & (nf[:, 1] != nf[:, 2]) & (nf[:, 0] != nf[:, 2])),
                        'bozuk (iki köşesi aynı) üçgen kaldı')
        self.assertEqual(len(np.unique(np.sort(nf, axis=1), axis=0)), len(nf), 'tekrarlı üçgen kaldı')
        self.assertTrue(np.all(nv.min(axis=0) >= v.min(axis=0) - 1e-3) and np.all(nv.max(axis=0) <= v.max(axis=0) + 1e-3))

    def test_yuz_indeksleri_kucuk_yuzeyde_uint16(self):
        f = np.array([[0, 1, 2], [2, 3, 65535]])
        out = face_indices(f)
        self.assertEqual(out['i'].dtype, np.uint16)
        np.testing.assert_array_equal(np.column_stack([out['i'], out['j'], out['k']]), f)
        self.assertEqual(face_indices(np.array([[0, 1, 70000]]))['k'].dtype, np.int32)


class Iskeletler(unittest.TestCase):
    def test_kisa_diken_budanir_uzun_dal_kalir(self):
        sk = branched_skeleton()
        kept = set(prune_twigs(sk, min_len=800)['node'])
        self.assertFalse({101, 102} & kept, 'kısa diken budanmadı')
        self.assertTrue(set(range(201, 211)) <= kept, 'uzun yan dal budandı')
        self.assertTrue(set(range(1, 31)) <= kept, 'ana gövde budandı')

    def test_tek_dalli_noron_budanmaz(self):
        sk = skeleton([(1, -1, 0, 0, 0), (2, 1, 10, 0, 0), (3, 2, 20, 0, 0)])
        self.assertEqual(len(prune_twigs(sk, min_len=800)), 3)

    def test_sadelestirme_kok_uc_ve_dallanmayi_korur(self):
        sk = branched_skeleton()
        out = simplify_skeleton(sk, min_dist=300, min_twig=800)
        nodes = set(out['node'])
        self.assertTrue({1, 15, 30, 210} <= nodes, f'kök/dallanma/uç düğümü kayboldu: {sorted(nodes)}')
        self.assertLess(len(out), len(sk) / 2)
        self.assertTrue(set(out['parent']) - {-1} <= nodes, 'ebeveyni silinmiş düğüm var')
        self.assertEqual((out['parent'] == -1).sum(), 1)

    def test_iskelet_cizgisi_her_dugumu_bir_kez_ve_dallari_ayri_cizer(self):
        sk = branched_skeleton()
        pts = skeleton_paths(sk)
        breaks = np.isnan(pts[:, 0])
        self.assertEqual(breaks.sum(), 3, 'ana gövde + 2 yan dal = 3 parça olmalı')
        coords = {tuple(p) for p in pts[~breaks]}
        self.assertEqual(coords, {tuple(r) for r in sk[['x', 'y', 'z']].to_numpy(dtype=np.float32)})


def toy_atlas():
    names = list(REGION_COLORS)
    neurons = pd.DataFrame({'bodyId': [1, 2, 3, 4], 'region': [names[0], names[0], names[1], names[4]],
                            'type': ['KC', 'MBON01', 'EPG', 'DA1_lPN']})
    edges = pd.DataFrame({'bodyId_pre': [1, 2, 3, 4, 4], 'bodyId_post': [2, 3, 1, 1, 2],
                          'weight': [50, 200, 5, 120, 30]})
    v, f = grid_mesh(10, 100)
    meshes = {ROI_BY_NAME[n]: (v + 1000 * i, f) for i, n in enumerate(names[:5])}
    sk = branched_skeleton().assign(bodyId=1, region=names[0], type='KC')
    return names, neurons, edges, meshes, sk


class Figur(unittest.TestCase):
    def test_bolge_matrisi_sinapslari_dogru_toplar(self):
        names, neurons, edges, *_ = toy_atlas()
        m = region_matrix(neurons, edges)
        self.assertEqual(list(m.index), [names[0], names[1], names[4]])   # REGIONS sırası
        self.assertEqual(m.loc[names[0], names[0]], 50)
        self.assertEqual(m.loc[names[0], names[1]], 200)
        self.assertEqual(m.loc[names[4], names[0]], 150)
        self.assertEqual(int(m.to_numpy().sum()), int(edges['weight'].sum()))

    def test_atlas_figuru_bolgeler_iskeletler_ve_baglantilar(self):
        names, neurons, edges, meshes, sk = toy_atlas()
        fig = build_atlas_figure(neurons, edges, sk, meshes, outline_path=None)
        kinds = [t.type for t in fig.data]
        self.assertEqual(kinds.count('mesh3d'), 5)
        lines = [t for t in fig.data if t.type == 'scatter3d' and t.legendgroup == names[0]]
        self.assertEqual(len(lines), 2, 'iskelet çizgisi + kök işareti')
        arcs = [t for t in fig.data if t.legendgroup == 'conn']
        # ≥100 sinapslı bölge çiftleri: MB–EB (200+5) ve MB–AL (150); MB içi çizilmez
        self.assertEqual(len(arcs), 2)
        self.assertTrue(all(t.visible == 'legendonly' for t in arcs))
        self.assertEqual(build_connectivity_figure(neurons, edges).data[0].type, 'heatmap')


class YayinSayfasi(unittest.TestCase):
    """docs/index.html (GitHub Pages) repodaki koda ve sabitlenen Plotly sürümüne uygun mu?"""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, 'docs', 'index.html'), encoding='utf-8') as fh:
            cls.html = fh.read()

    def test_plotly_surumu_sabitlenen_paketle_ayni(self):
        from plotly.offline import get_plotlyjs_version
        m = re.search(r'cdn\.plot\.ly/plotly-([\d.]+)\.min\.js', self.html)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), get_plotlyjs_version(),
                         'sayfa farklı bir Plotly sürümüyle üretilmiş: python make_site.py')

    def test_plotly_cdn_butunluk_ozeti(self):
        """CDN'den gelen Plotly, kurulu paketteki dosyanın SHA-384 özetiyle (SRI) doğrulanıyor mu?"""
        import base64
        import hashlib
        from plotly.offline import get_plotlyjs
        sri = 'sha384-' + base64.b64encode(hashlib.sha384(get_plotlyjs().encode()).digest()).decode()
        m = re.search(r'<script src="https://cdn\.plot\.ly/[^"]+" integrity="([^"]+)" crossorigin="anonymous"',
                      self.html)
        self.assertIsNotNone(m, 'Plotly betiğinde integrity/crossorigin yok: python make_site.py')
        self.assertEqual(m.group(1), sri)

    def test_sayfa_tum_bolgeleri_ve_iki_grafigi_icerir(self):
        for div in ('id="atlas"', 'id="conn"'):
            self.assertIn(div, self.html)
        for name, _ in REGIONS.values():
            self.assertIn(name, self.html)

    def test_sayfa_boyutu_makul(self):
        size = len(self.html.encode()) / 1e6
        self.assertLess(size, 9.5, f'docs/index.html {size:.1f} MB')
        self.assertNotIn('"dtype":"i4"', self.html, 'yüzey indeksleri uint16 yerine int32 kaydedilmiş')


class Bolgeler(unittest.TestCase):
    def test_bolge_tanimlari_tutarli(self):
        self.assertEqual(set(SIGNATURE_TYPES), set(REGIONS))
        self.assertEqual({n for n, _ in REGIONS.values()}, set(REGION_COLORS))
        for pattern_list in SIGNATURE_TYPES.values():
            for pattern, limit, per_type in pattern_list:
                re.compile(pattern)
                self.assertTrue(0 < per_type <= limit)


if __name__ == '__main__':
    unittest.main()
