import numpy as np
import flybrains

brain = flybrains.JRCFIB2018Fraw
mesh = brain.mesh

verts = np.asarray(mesh.vertices)
faces = np.asarray(mesh.faces)

np.savez('brain_outline.npz', vertices=verts, faces=faces)
print(f"Beyin dış hatları kaydedildi: {len(verts)} nokta, {len(faces)} yüzey.")