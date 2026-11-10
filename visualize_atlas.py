import numpy as np
import pandas as pd
import plotly.graph_objects as go

neurons = pd.read_csv('atlas_neurons.csv')
edges = pd.read_csv('atlas_edges.csv')

outline = np.load('brain_outline.npz')
verts = outline['vertices']
faces = outline['faces']

region_colors = {
    'Mushroom Body': '#FFD700',
    'Ellipsoid Body': '#4169E1',
    'Fan-shaped Body': '#9B59B6',
    'Protocerebral Bridge': '#1ABC9C',
    'Antennal Lobe': '#2ECC71',
    'Lateral Horn': '#E67E22',
    'Medulla': '#FF3B5C',
    'Lobula': '#7FFF00',
}

pos = {row['bodyId']: (row['x'], row['y'], row['z']) for _, row in neurons.iterrows()}
region_of = {row['bodyId']: row['region'] for _, row in neurons.iterrows()}
valid_ids = set(pos.keys())

edges = edges[edges['bodyId_pre'].isin(valid_ids) & edges['bodyId_post'].isin(valid_ids)]
threshold = edges['weight'].quantile(0.75)
edges = edges[edges['weight'] >= threshold]

fig = go.Figure()

# 1) Tüm beyin dış zarfı (tek, bütün, yarı saydam)
fig.add_trace(go.Mesh3d(
    x=verts[:, 0], y=verts[:, 1], z=verts[:, 2],
    i=faces[:, 0], j=faces[:, 1], k=faces[:, 2],
    color='lightblue',
    opacity=0.18,
    hoverinfo='skip',
    showlegend=False,
    lighting=dict(ambient=0.5, diffuse=0.5, specular=0.1),
    flatshading=True
))

# 2) Bağlantı çizgileri
intra_x, intra_y, intra_z = [], [], []
inter_x, inter_y, inter_z = [], [], []

for _, row in edges.iterrows():
    x0, y0, z0 = pos[row['bodyId_pre']]
    x1, y1, z1 = pos[row['bodyId_post']]
    if region_of[row['bodyId_pre']] == region_of[row['bodyId_post']]:
        intra_x += [x0, x1, None]; intra_y += [y0, y1, None]; intra_z += [z0, z1, None]
    else:
        inter_x += [x0, x1, None]; inter_y += [y0, y1, None]; inter_z += [z0, z1, None]

fig.add_trace(go.Scatter3d(
    x=intra_x, y=intra_y, z=intra_z,
    mode='lines', line=dict(width=1, color='rgba(180,180,180,0.10)'),
    hoverinfo='none', showlegend=False
))

fig.add_trace(go.Scatter3d(
    x=inter_x, y=inter_y, z=inter_z,
    mode='lines', line=dict(width=1.5, color='rgba(255,255,255,0.3)'),
    hoverinfo='none', name='Bölgeler arası bağlantı'
))

# 3) Nöron noktaları
for region, group in neurons.groupby('region'):
    fig.add_trace(go.Scatter3d(
        x=group['x'], y=group['y'], z=group['z'],
        mode='markers',
        name=f"{region} — {group['function'].iloc[0]}",
        marker=dict(
            size=4,
            color=region_colors.get(region, 'gray'),
            opacity=0.9,
            line=dict(width=0.3, color='white')
        ),
        text=[f"Bölge: {region}<br>İşlev: {f}<br>Tip: {t}<br>ID: {b}"
              for f, t, b in zip(group['function'], group['type'], group['bodyId'])],
        hoverinfo='text'
    ))

fig.update_layout(
    title=dict(text="Drosophila Beyni — İşlevsel Bölge Atlası", font=dict(color='white')),
    paper_bgcolor='#0d1117',
    scene=dict(
        camera=dict(eye=dict(x=1.4, y=1.4, z=0.9)),
        xaxis=dict(visible=False, backgroundcolor='#0d1117'),
        yaxis=dict(visible=False, backgroundcolor='#0d1117'),
        zaxis=dict(visible=False, backgroundcolor='#0d1117'),
        bgcolor='#0d1117',
        aspectmode='data'
    ),
    legend=dict(title="Beyin Bölgeleri", font=dict(color='white'), bgcolor='rgba(0,0,0,0)'),
    font=dict(color='white')
)
fig.write_html('brain_atlas.html')
fig.show()