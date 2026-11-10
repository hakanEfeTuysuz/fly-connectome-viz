import os
import pickle
from dotenv import load_dotenv
import navis.interfaces.neuprint as neu

load_dotenv()

client = neu.Client(
    'https://neuprint.janelia.org',
    dataset='hemibrain:v1.2.1',
    token=os.environ['NEUPRINT_APPLICATION_CREDENTIALS']
)

# 8 bölge: temel işlevsel merkezler
ROIS = ['MB(R)', 'EB', 'FB', 'PB', 'AL(R)', 'LH(R)', 'ME(R)', 'LO(R)']

meshes = {}
for roi in ROIS:
    try:
        print(f"{roi} mesh çekiliyor...")
        meshes[roi] = neu.fetch_roi(roi)
    except Exception as e:
        print(f"UYARI: '{roi}' mesh'i çekilemedi ({e}), atlanıyor.")

with open('roi_meshes.pkl', 'wb') as f:
    pickle.dump(meshes, f)

print(f"\n{len(meshes)} bölge mesh'i roi_meshes.pkl dosyasına kaydedildi.")