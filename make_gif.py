"""README görsellerini üretir: dönen demo.gif, demo.png ve connectivity.png.

Beyin, dorso-ventral (dikey) eksen etrafında döndürülür — gerçek bir "turntable" görünümü.
"""
import os

import numpy as np
import plotly.io as pio
from PIL import Image

from atlas_plot import (build_atlas_figure, build_connectivity_figure, camera,
                        load_atlas, load_roi_meshes, load_skeletons)

N_FRAMES = 48
WIDTH, HEIGHT = 760, 560

neurons, edges = load_atlas()
fig = build_atlas_figure(neurons, edges, load_skeletons(), load_roi_meshes(),
                         hover=False, show_connections=False, show_menu=False)

# Statik kapak görseli (lejantlı)
fig.update_layout(width=1200, height=800, scene_camera=camera(-35, 20, 1.6))
fig.write_image('demo.png', scale=1)
print("demo.png oluşturuldu.")

build_connectivity_figure(neurons, edges).write_image('connectivity.png', scale=1.5)
print("connectivity.png oluşturuldu.")

# Dönen GIF kareleri (lejantsız, daha sade)
fig.update_layout(width=WIDTH, height=HEIGHT, showlegend=False,
                  title=dict(font=dict(size=18)), margin=dict(l=0, r=0, t=60, b=0))
os.makedirs('frames', exist_ok=True)
paths = [f'frames/frame_{i:03d}.png' for i in range(N_FRAMES)]
figs = []
for i in range(N_FRAMES):
    f = fig.to_dict()
    f['layout']['scene']['camera'] = camera(-35 + 360 * i / N_FRAMES, 18, 1.75)
    figs.append(f)
pio.write_images(figs, paths, width=WIDTH, height=HEIGHT)
print(f"{N_FRAMES} kare oluşturuldu.")

frames = [Image.open(p).convert('RGB') for p in paths]
palette = frames[0].quantize(colors=128, method=Image.Quantize.MEDIANCUT)
frames = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
frames[0].save('demo.gif', save_all=True, append_images=frames[1:],
               duration=90, loop=0, optimize=True)
print(f"demo.gif oluşturuldu ({os.path.getsize('demo.gif') / 1e6:.1f} MB).")
