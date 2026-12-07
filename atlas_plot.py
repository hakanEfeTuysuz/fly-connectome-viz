"""Atlas çizim kodu: visualize_atlas.py ve make_gif.py tarafından paylaşılır.

Hemibrain'in ham voksel uzayında (1 voksel = 8 nm) eksenler anatomik değildir:
  x: sağ → sol yarıküre, y: posterior (arka) → anterior (ön), z: dorsal (üst) → ventral (alt).
Plotly ise +z'yi "yukarı" kabul eder; eski sürümde beynin baş aşağı ve yan dönük görünmesinin
nedeni buydu. Tüm geometri çizimden önce `to_anatomical` ile (sağ, ön, üst) eksenlerine
çevrilir. Bu y ekseni etrafında 180° dönmedir, yani beynin sağ-sol kiralitesi korunur.
"""
import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from regions import REGIONS, REGION_COLORS, ROI_BY_NAME

BG = '#05070d'
TEXT = '#e6edf3'
MUTED = '#8b949e'
UP = dict(x=0, y=0, z=1)


# ----------------------------------------------------------------------------
# Veri yükleme
# ----------------------------------------------------------------------------

def to_anatomical(xyz):
    """Hemibrain voksel koordinatları (N×3) -> (sağ, ön, üst) eksenleri."""
    xyz = np.asarray(xyz, dtype=np.float32)
    return np.column_stack([-xyz[:, 0], xyz[:, 1], -xyz[:, 2]])


def load_atlas(neurons_path='atlas_neurons.csv', edges_path='atlas_edges.csv'):
    neurons = pd.read_csv(neurons_path).drop_duplicates(subset='bodyId', keep='first')
    edges = pd.read_csv(edges_path)
    if 'roi' in edges.columns:  # eski format: ROI başına bölünmüş satırlar
        edges = edges.groupby(['bodyId_pre', 'bodyId_post'], as_index=False)['weight'].sum()
    valid = set(neurons['bodyId'])
    edges = edges[edges['bodyId_pre'].isin(valid) & edges['bodyId_post'].isin(valid)]
    return neurons, edges


def load_skeletons(path='skeletons.csv'):
    if not os.path.exists(path):
        return None
    skel = pd.read_csv(path)
    skel[['x', 'y', 'z']] = to_anatomical(skel[['x', 'y', 'z']].to_numpy())
    return skel


def load_roi_meshes(path='roi_meshes.npz'):
    if not os.path.exists(path):
        return {}
    data = np.load(path)
    rois = {key.split('|')[0] for key in data.files}
    return {roi: (to_anatomical(data[f'{roi}|vertices']), data[f'{roi}|faces']) for roi in rois}


def decimate_mesh(vertices, faces, cell):
    """Vertex clustering ile mesh sadeleştirme: aynı `cell` boyutlu ızgara hücresine düşen
    köşeler ortalamalarıyla birleştirilir, bozulan/tekrarlanan üçgenler atılır.
    Yarı saydam bölge yüzeyleri için yeterli kalitede, ek bağımlılık gerektirmez."""
    keys = np.floor(vertices / cell).astype(np.int64)
    _, inverse = np.unique(keys, axis=0, return_inverse=True)
    inverse = inverse.ravel()
    n = inverse.max() + 1
    counts = np.bincount(inverse, minlength=n)[:, None]
    new_v = np.zeros((n, 3))
    np.add.at(new_v, inverse, vertices)
    new_v = (new_v / counts).astype(np.float32)

    new_f = inverse[faces]
    ok = (new_f[:, 0] != new_f[:, 1]) & (new_f[:, 1] != new_f[:, 2]) & (new_f[:, 0] != new_f[:, 2])
    new_f = new_f[ok]
    # Aynı üç köşeyi paylaşan tekrarlı üçgenleri at (orijinal yönelimi koruyarak)
    _, first = np.unique(np.sort(new_f, axis=1), axis=0, return_index=True)
    return new_v, new_f[np.sort(first)].astype(np.int32)


def face_indices(faces):
    """Mesh3d i/j/k dizileri. 65 536'dan az köşeli yüzeylerde uint16 kullanılır: Plotly bunları
    yarı boyutta (base64 'u2') saklar; sayfa küçülür, görüntü birebir aynıdır."""
    faces = np.asarray(faces)
    dtype = np.uint16 if len(faces) and faces.max() < 2 ** 16 else np.int32
    return {key: np.ascontiguousarray(faces[:, col], dtype=dtype) for col, key in enumerate('ijk')}


def region_matrix(neurons, edges):
    """Bölgeden bölgeye toplam sinaps sayısı (satır: gönderen, sütun: alan)."""
    region = neurons.set_index('bodyId')['region']
    df = edges.assign(pre=region.loc[edges['bodyId_pre']].to_numpy(),
                      post=region.loc[edges['bodyId_post']].to_numpy())
    order = [name for name, _ in REGIONS.values() if name in set(neurons['region'])]
    return (df.pivot_table(index='pre', columns='post', values='weight', aggfunc='sum')
              .reindex(index=order, columns=order).fillna(0).astype(int))


# ----------------------------------------------------------------------------
# Geometri yardımcıları
# ----------------------------------------------------------------------------

def skeleton_paths(skel):
    """Bir iskeleti, aralarında NaN olan doğrusal parçalara ayırır (tek çizgi izi için)."""
    xyz = skel.set_index('node')[['x', 'y', 'z']]
    children = skel.groupby('parent')['node'].apply(list).to_dict()
    roots = skel.loc[skel['parent'] == -1, 'node'].tolist()

    chunks = []
    stack = [(r, None) for r in roots]
    while stack:
        node, start = stack.pop()
        path = [start, node] if start is not None else [node]
        while True:
            kids = children.get(node, [])
            if not kids:
                break
            stack.extend((k, node) for k in kids[1:])
            node = kids[0]
            path.append(node)
        chunks.append(xyz.loc[path].to_numpy(dtype=np.float32))
        chunks.append(np.full((1, 3), np.nan, dtype=np.float32))
    return np.vstack(chunks) if chunks else np.empty((0, 3), np.float32)


def _arc(p, q, lift, n=24):
    """İki nokta arasında yukarı (dorsale) doğru kavis yapan Bezier eğrisi."""
    mid = (p + q) / 2 + np.array([0, 0, lift])
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * p + 2 * (1 - t) * t * mid + t ** 2 * q


def camera(azimuth=0, elevation=15, distance=1.9):
    """Anatomik kamera.

    azimuth: 0 = önden (anterior), -90 = sineğin sağ yanından, 180 = arkadan.
    elevation: 0 = göz hizası, 90 = tam üstten (dorsal).
    """
    az, el = np.radians(azimuth), np.radians(elevation)
    return dict(
        up=UP,
        center=dict(x=0, y=0, z=0),
        eye=dict(x=float(-distance * np.cos(el) * np.sin(az)),
                 y=float(distance * np.cos(el) * np.cos(az)),
                 z=float(distance * np.sin(el))),
    )


CAMERA_PRESETS = {
    '3/4 görünüm': camera(-35, 20, 1.6),
    'Önden': camera(0, 0, 1.6),
    'Yandan': camera(-90, 0, 1.6),
    'Üstten': camera(0, 89, 1.6),
    'Arkadan': camera(180, 0, 1.6),
}


# ----------------------------------------------------------------------------
# Figür
# ----------------------------------------------------------------------------

def build_atlas_figure(neurons, edges, skeletons=None, roi_meshes=None,
                       outline_path='brain_outline.npz', hover=True,
                       show_connections='legendonly', show_menu=True, mesh_cell=None):
    """mesh_cell: verilirse yüzeyler bu ızgara boyutuyla (voksel) sadeleştirilir — web için."""
    fig = go.Figure()
    roi_meshes = roi_meshes or {}
    if mesh_cell:
        roi_meshes = {roi: decimate_mesh(v, f, mesh_cell) for roi, (v, f) in roi_meshes.items()}
    names = [name for name, _ in REGIONS.values()]

    # 1) Tüm beynin yarı saydam dış zarfı
    if outline_path and os.path.exists(outline_path):
        outline = np.load(outline_path)
        v, f = to_anatomical(outline['vertices']), outline['faces']
        if mesh_cell:
            v, f = decimate_mesh(v, f, mesh_cell * 1.5)
        fig.add_trace(go.Mesh3d(
            x=v[:, 0], y=v[:, 1], z=v[:, 2], **face_indices(f),
            color='#7f9cc4', opacity=0.07, name='Beyin dış hattı',
            hoverinfo='skip', showlegend=True,
            lighting=dict(ambient=0.6, diffuse=0.4, specular=0.05, fresnel=0.8),
        ))

    # 2) Bölge (nöropil) yüzeyleri
    for name in names:
        roi = ROI_BY_NAME[name]
        if roi not in roi_meshes:
            continue
        v, f = roi_meshes[roi]
        function = REGIONS[roi][1]
        fig.add_trace(go.Mesh3d(
            x=v[:, 0], y=v[:, 1], z=v[:, 2], **face_indices(f),
            color=REGION_COLORS[name], opacity=0.2,
            name=f'{name} — {function}', legendgroup=name, showlegend=False,
            hovertemplate=f'<b>{name}</b><br>{function}<extra></extra>' if hover else None,
            hoverinfo=None if hover else 'skip',
            lighting=dict(ambient=0.45, diffuse=0.7, specular=0.35, roughness=0.45, fresnel=0.3),
            lightposition=dict(x=0, y=-1e5, z=1e5),
        ))

    # 3) Temsilci nöronların gerçek morfolojisi (iskeletler)
    if skeletons is not None and len(skeletons):
        for name in names:
            sk = skeletons[skeletons['region'] == name]
            if sk.empty:
                continue
            pts = np.vstack([skeleton_paths(g) for _, g in sk.groupby('bodyId')])
            fig.add_trace(go.Scatter3d(
                x=pts[:, 0], y=pts[:, 1], z=pts[:, 2], mode='lines',
                line=dict(width=1.6, color=REGION_COLORS[name]), opacity=0.7,
                name=f"{name} — {REGIONS[ROI_BY_NAME[name]][1]}", legendgroup=name,
                hoverinfo='skip',
            ))
            # Kök düğümleri (genellikle soma) — üzerine gelince nöron bilgisi
            roots = sk[sk['parent'] == -1].drop_duplicates('bodyId')
            types = roots['type'].fillna('tipi bilinmiyor')
            fig.add_trace(go.Scatter3d(
                x=roots['x'], y=roots['y'], z=roots['z'], mode='markers',
                marker=dict(size=3.5, color=REGION_COLORS[name],
                            line=dict(width=0.5, color='white')),
                legendgroup=name, showlegend=False, name=name,
                text=[f'<b>{t}</b><br>Bölge: {name}<br>ID: {b}'
                      for t, b in zip(types, roots['bodyId'])],
                hoverinfo='text' if hover else 'skip',
            ))

    # 4) Bölgeler arası bağlantı yayları (kalınlık ∝ log sinaps sayısı)
    if show_connections and len(edges):
        mat = region_matrix(neurons, edges)
        centers = {name: roi_meshes[ROI_BY_NAME[name]][0].mean(axis=0)
                   for name in mat.index if ROI_BY_NAME[name] in roi_meshes}
        pairs = []
        for a in mat.index:
            for b in mat.columns:
                if a < b and a in centers and b in centers:
                    w = mat.loc[a, b] + mat.loc[b, a]
                    if w >= 100:  # çok zayıf bağlantıları çizme
                        pairs.append((a, b, w))
        if pairs:
            wmax = np.log10(max(w for *_, w in pairs) + 1)
            for idx, (a, b, w) in enumerate(sorted(pairs, key=lambda p: p[2])):
                p, q = centers[a], centers[b]
                arc = _arc(p, q, lift=0.35 * np.linalg.norm(p - q))
                strength = np.log10(w + 1) / wmax
                fig.add_trace(go.Scatter3d(
                    x=arc[:, 0], y=arc[:, 1], z=arc[:, 2], mode='lines',
                    line=dict(width=1 + 7 * strength ** 2,
                              color=f'rgba(230,237,243,{0.1 + 0.45 * strength:.2f})'),
                    name='Bölgeler arası bağlantı', legendgroup='conn',
                    showlegend=idx == 0, visible=show_connections,
                    hovertemplate=f'{a} ↔ {b}<br>{w:,} sinaps<extra></extra>',
                ))

    axis = dict(visible=False, showbackground=False)
    layout = dict(
        title=dict(text='<b>Drosophila Beyni</b> — İşlevsel Bölge Atlası'
                        f'<br><span style="font-size:13px;color:{MUTED}">'
                        'FlyEM hemibrain v1.2.1 · bölge yüzeyleri + temsilci nöron morfolojisi</span>',
                   x=0.02, y=0.96, font=dict(size=22, color=TEXT)),
        paper_bgcolor=BG, plot_bgcolor=BG,
        font=dict(color=TEXT, family='Inter, Segoe UI, Helvetica, Arial, sans-serif'),
        margin=dict(l=0, r=0, t=70, b=0),
        scene=dict(xaxis=axis, yaxis=axis, zaxis=axis, bgcolor=BG,
                   aspectmode='data', camera=CAMERA_PRESETS['3/4 görünüm'],
                   dragmode='turntable'),
        legend=dict(title=dict(text='Beyin bölgeleri<br><span style="font-size:11px;color:#8b949e">'
                                    'tıkla: gizle/göster · çift tıkla: yalnız bunu göster</span>'),
                    x=1.0, xanchor='left', y=0.5, yanchor='middle',
                    bgcolor='rgba(13,17,23,0.7)',
                    bordercolor='#30363d', borderwidth=1, itemsizing='constant'),
        hoverlabel=dict(bgcolor='#161b22', bordercolor='#30363d', font=dict(color=TEXT)),
    )
    if show_menu:
        layout['updatemenus'] = [dict(
            type='buttons', direction='left', x=0.99, xanchor='right', y=0.99, yanchor='top',
            bgcolor='#161b22', bordercolor='#30363d', font=dict(color=TEXT, size=12),
            showactive=False, pad=dict(r=4, t=4),
            buttons=[dict(label=label, method='relayout', args=[{'scene.camera': cam}])
                     for label, cam in CAMERA_PRESETS.items()],
        )]
    fig.update_layout(**layout)
    return fig


def build_connectivity_figure(neurons, edges):
    """Bölgeler arası sinaps sayısı ısı haritası (log ölçek)."""
    mat = region_matrix(neurons, edges)
    z = np.log10(mat.to_numpy() + 1)
    text = [[f'{v:,}' if v else '' for v in row] for row in mat.to_numpy()]
    fig = go.Figure(go.Heatmap(
        z=z, x=mat.columns, y=mat.index, text=text, texttemplate='%{text}',
        textfont=dict(size=11), colorscale='Magma', xgap=2, ygap=2,
        colorbar=dict(title='log₁₀ sinaps', thickness=12),
        hovertemplate='%{y} → %{x}<br>%{text} sinaps<extra></extra>',
    ))
    fig.update_layout(
        title=dict(text='<b>Bölgeler arası bağlantı</b>'
                        f'<br><span style="font-size:12px;color:{MUTED}">'
                        'satır: gönderen (presinaptik) · sütun: alan (postsinaptik)</span>',
                   x=0.02, font=dict(size=20, color=TEXT)),
        paper_bgcolor=BG, plot_bgcolor=BG, font=dict(color=TEXT),
        xaxis=dict(side='bottom', tickangle=-35, title='Alan bölge'),
        yaxis=dict(autorange='reversed', title='Gönderen bölge'),
        margin=dict(l=150, r=40, t=90, b=130), width=820, height=720,
    )
    return fig
