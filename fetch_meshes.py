"""Atlas bölgelerinin 3D yüzey mesh'lerini neuPrint'ten çekip roi_meshes.npz olarak kaydeder."""
import os

import numpy as np
from dotenv import load_dotenv
import navis.interfaces.neuprint as neu

from regions import REGIONS

load_dotenv()

client = neu.Client(
    'https://neuprint.janelia.org',
    dataset='hemibrain:v1.2.1',
    token=os.environ['NEUPRINT_APPLICATION_CREDENTIALS']
)

arrays = {}
for roi in REGIONS:
    try:
        print(f"{roi} mesh çekiliyor...")
        mesh = neu.fetch_roi(roi)
    except Exception as e:
        print(f"UYARI: '{roi}' mesh'i çekilemedi ({e}), atlanıyor.")
        continue
    arrays[f'{roi}|vertices'] = np.asarray(mesh.vertices, dtype=np.float32)
    arrays[f'{roi}|faces'] = np.asarray(mesh.faces, dtype=np.int32)

np.savez_compressed('roi_meshes.npz', **arrays)
print(f"\n{len(arrays) // 2} bölge mesh'i roi_meshes.npz dosyasına kaydedildi.")
