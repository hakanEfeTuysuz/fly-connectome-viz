import os
import numpy as np
from PIL import Image
from atlas_plot import load_atlas, build_atlas_figure

neurons, edges = load_atlas()
fig = build_atlas_figure(neurons, edges, marker_size=5, hover=False)
fig.update_layout(width=800, height=600)

os.makedirs('frames', exist_ok=True)

N_FRAMES = 36
RADIUS = 1.8

frame_paths = []
for i in range(N_FRAMES):
    angle = 2 * np.pi * i / N_FRAMES
    fig.update_layout(scene_camera=dict(
        eye=dict(x=RADIUS * np.cos(angle), y=RADIUS * np.sin(angle), z=0.8)
    ))
    path = f'frames/frame_{i:03d}.png'
    fig.write_image(path)
    frame_paths.append(path)
    print(f"Kare {i + 1}/{N_FRAMES} oluşturuldu")

images = [Image.open(p) for p in frame_paths]
images[0].save(
    'demo.gif',
    save_all=True,
    append_images=images[1:],
    duration=80,
    loop=0
)
print("demo.gif oluşturuldu!")
