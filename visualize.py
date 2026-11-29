"""Tek bölge örneği: Ellipsoid Body nöronlarının soma konumları ve aralarındaki bağlantılar."""
import networkx as nx
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from atlas_plot import BG, TEXT, camera, to_anatomical

edges = pd.read_csv('edges.csv')
edges = edges.groupby(['bodyId_pre', 'bodyId_post'], as_index=False)['weight'].sum()
neurons = pd.read_csv('neurons.csv')

# Sadece gerçek konumu bilinen nöronları kullan; eksenleri anatomik yöne çevir
neurons = neurons.dropna(subset=['x', 'y', 'z']).reset_index(drop=True)
neurons[['x', 'y', 'z']] = to_anatomical(neurons[['x', 'y', 'z']].to_numpy())
valid_ids = set(neurons['bodyId'])
edges = edges[edges['bodyId_pre'].isin(valid_ids) & edges['bodyId_post'].isin(valid_ids)]

G = nx.DiGraph()
G.add_nodes_from(neurons['bodyId'])
G.add_weighted_edges_from(edges[['bodyId_pre', 'bodyId_post', 'weight']].itertuples(index=False))

pos = neurons.set_index('bodyId')[['x', 'y', 'z']]
seg = np.full((len(edges) * 3, 3), np.nan)
seg[0::3] = pos.loc[edges['bodyId_pre']].to_numpy()
seg[1::3] = pos.loc[edges['bodyId_post']].to_numpy()

edge_trace = go.Scatter3d(
    x=seg[:, 0], y=seg[:, 1], z=seg[:, 2], mode='lines',
    line=dict(width=1, color='rgba(160,170,190,0.15)'), hoverinfo='none'
)

degree = [G.degree(n) for n in neurons['bodyId']]
types = neurons['type'].fillna('bilinmiyor')
node_trace = go.Scatter3d(
    x=neurons['x'], y=neurons['y'], z=neurons['z'], mode='markers',
    marker=dict(size=4, color=degree, colorscale='Viridis', showscale=True,
                colorbar=dict(title='Bağlantı<br>sayısı')),
    text=[f"<b>{t}</b><br>ID: {b}<br>Bağlantı: {d}"
          for t, b, d in zip(types, neurons['bodyId'], degree)],
    hoverinfo='text'
)

fig = go.Figure(data=[edge_trace, node_trace])
axis = dict(visible=False)
fig.update_layout(
    title="Drosophila Beyni — Ellipsoid Body nöronları (gerçek soma konumları)",
    showlegend=False, paper_bgcolor=BG, font=dict(color=TEXT),
    scene=dict(xaxis=axis, yaxis=axis, zaxis=axis, bgcolor=BG,
               aspectmode='data', camera=camera(-30, 20, 1.8)),
)
fig.write_html('connectome_3d_anatomic.html', include_plotlyjs='cdn')
fig.show()
