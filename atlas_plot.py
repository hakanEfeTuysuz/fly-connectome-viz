"""visualize_atlas.py ve make_gif.py tarafından paylaşılan atlas çizim kodu."""
import os
import numpy as np
import pandas as pd
import plotly.graph_objects as go

BG = '#0d1117'

REGION_COLORS = {
    'Mushroom Body': '#FFD700',
    'Ellipsoid Body': '#4169E1',
    'Fan-shaped Body': '#9B59B6',
    'Protocerebral Bridge': '#1ABC9C',
    'Antennal Lobe': '#2ECC71',
    'Lateral Horn': '#E67E22',
    'Medulla': '#FF3B5C',
    'Lobula': '#7FFF00',
}


def aggregate_edges(edges):
    """fetch_adjacencies ROI başına ayrı satır döndürür; nöron çifti başına toplar."""
    return edges.groupby(['bodyId_pre', 'bodyId_post'], as_index=False)['weight'].sum()


def load_atlas(neurons_path='atlas_neurons.csv', edges_path='atlas_edges.csv', quantile=0.75):
    neurons = pd.read_csv(neurons_path)
    # Bir nöron birden fazla bölgeye girebilir; ilk atanan bölgeyi tut
    neurons = neurons.drop_duplicates(subset='bodyId', keep='first')

    edges = aggregate_edges(pd.read_csv(edges_path))
    valid_ids = set(neurons['bodyId'])
    edges = edges[edges['bodyId_pre'].isin(valid_ids) & edges['bodyId_post'].isin(valid_ids)]
    edges = edges[edges['weight'] >= edges['weight'].quantile(quantile)]
    return neurons, edges


def _line_coords(pre, post, pos):
    """Kenar listesini Scatter3d için None ile ayrılmış koordinat dizilerine çevirir."""
    n = len(pre)
    out = np.full((n * 3, 3), np.nan)
    out[0::3] = pos.loc[pre].to_numpy()
    out[1::3] = pos.loc[post].to_numpy()
    return [np.where(np.isnan(out[:, i]), None, out[:, i]) for i in range(3)]


def build_atlas_figure(neurons, edges, outline_path='brain_outline.npz',
                       marker_size=4, hover=True):
    fig = go.Figure()

    # 1) Tüm beyin dış zarfı (varsa)
    if outline_path and os.path.exists(outline_path):
        outline = np.load(outline_path)
        verts, faces = outline['vertices'], outline['faces']
        fig.add_trace(go.Mesh3d(
            x=verts[:, 0], y=verts[:, 1], z=verts[:, 2],
            i=faces[:, 0], j=faces[:, 1], k=faces[:, 2],
            color='lightblue', opacity=0.18,
            hoverinfo='skip', showlegend=False,
            lighting=dict(ambient=0.5, diffuse=0.5, specular=0.1),
            flatshading=True
        ))

    # 2) Bağlantı çizgileri
    pos = neurons.set_index('bodyId')[['x', 'y', 'z']]
    region = neurons.set_index('bodyId')['region']
    same = region.loc[edges['bodyId_pre']].to_numpy() == region.loc[edges['bodyId_post']].to_numpy()

    intra, inter = edges[same], edges[~same]
    ix, iy, iz = _line_coords(intra['bodyId_pre'], intra['bodyId_post'], pos)
    ex, ey, ez = _line_coords(inter['bodyId_pre'], inter['bodyId_post'], pos)

    fig.add_trace(go.Scatter3d(
        x=ix, y=iy, z=iz,
        mode='lines', line=dict(width=1, color='rgba(180,180,180,0.10)'),
        hoverinfo='none', showlegend=False
    ))
    fig.add_trace(go.Scatter3d(
        x=ex, y=ey, z=ez,
        mode='lines', line=dict(width=1.5, color='rgba(255,255,255,0.3)'),
        hoverinfo='none', name='Bölgeler arası bağlantı'
    ))

    # 3) Nöron noktaları
    for reg, group in neurons.groupby('region'):
        trace = dict(
            x=group['x'], y=group['y'], z=group['z'],
            mode='markers',
            name=f"{reg} — {group['function'].iloc[0]}",
            marker=dict(size=marker_size, color=REGION_COLORS.get(reg, 'gray'),
                        opacity=0.9, line=dict(width=0.3, color='white')),
        )
        if hover:
            types = group['type'].fillna('bilinmiyor')
            trace['text'] = [f"Bölge: {reg}<br>İşlev: {f}<br>Tip: {t}<br>ID: {b}"
                             for f, t, b in zip(group['function'], types, group['bodyId'])]
            trace['hoverinfo'] = 'text'
        else:
            trace['hoverinfo'] = 'skip'
        fig.add_trace(go.Scatter3d(**trace))

    axis = dict(visible=False, backgroundcolor=BG)
    fig.update_layout(
        title=dict(text="Drosophila Beyni — İşlevsel Bölge Atlası", font=dict(color='white')),
        paper_bgcolor=BG,
        scene=dict(
            camera=dict(eye=dict(x=1.4, y=1.4, z=0.9)),
            xaxis=axis, yaxis=axis, zaxis=axis,
            bgcolor=BG, aspectmode='data'
        ),
        legend=dict(title="Beyin Bölgeleri", font=dict(color='white'), bgcolor='rgba(0,0,0,0)'),
        font=dict(color='white')
    )
    return fig
