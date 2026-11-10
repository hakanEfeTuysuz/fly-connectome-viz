import pickle
import pandas as pd

with open('roi_meshes.pkl', 'rb') as f:
    roi_meshes = pickle.load(f)

neurons = pd.read_csv('atlas_neurons.csv')

print("=== MESH koordinat aralıkları ===")
for roi, mesh in roi_meshes.items():
    v = mesh.vertices
    print(f"{roi}: x[{v[:,0].min():.1f}, {v[:,0].max():.1f}]  "
          f"y[{v[:,1].min():.1f}, {v[:,1].max():.1f}]  "
          f"z[{v[:,2].min():.1f}, {v[:,2].max():.1f}]")

print("\n=== NÖRON (soma) koordinat aralıkları ===")
print(f"x[{neurons['x'].min():.1f}, {neurons['x'].max():.1f}]  "
      f"y[{neurons['y'].min():.1f}, {neurons['y'].max():.1f}]  "
      f"z[{neurons['z'].min():.1f}, {neurons['z'].max():.1f}]")