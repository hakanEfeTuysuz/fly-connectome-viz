import os
import time
import pandas as pd
from dotenv import load_dotenv
from neuprint import Client, NeuronCriteria as NC, fetch_neurons, fetch_adjacencies

load_dotenv()

def connect_with_retry(server, dataset, token, max_retries=8, delay=5):
    last_exception = None
    for attempt in range(1, max_retries + 1):
        try:
            print(f"Bağlantı deneniyor ({attempt}/{max_retries})...")
            client = Client(server, dataset=dataset, token=token)
            print("Bağlantı başarılı!")
            return client
        except Exception as e:
            last_exception = e
            print(f"Başarısız: {e}")
            if attempt < max_retries:
                print(f"{delay} saniye bekleniyor...")
                time.sleep(delay)
    raise last_exception

client = connect_with_retry(
    'neuprint.janelia.org',
    dataset='hemibrain:v1.2.1',
    token=os.environ['NEUPRINT_APPLICATION_CREDENTIALS'],
    max_retries=8,
    delay=5
)

# Bölge: (Görünen isim, işlevi)
REGIONS = {
    'MB(R)': ('Mushroom Body', 'Öğrenme ve hafıza'),
    'EB':    ('Ellipsoid Body', 'Uzamsal yönelim / navigasyon'),
    'FB':    ('Fan-shaped Body', 'Navigasyon ve uyku düzenlemesi'),
    'PB':    ('Protocerebral Bridge', 'Yön hissi / pusula'),
    'AL(R)': ('Antennal Lobe', 'Koku algısı'),
    'LH(R)': ('Lateral Horn', 'İçgüdüsel koku tepkileri'),
    'ME(R)': ('Medulla', 'Görme - ilk işleme'),
    'LO(R)': ('Lobula', 'Hareket algısı (görme)'),
}

MAX_PER_REGION = 300

all_neurons = []

for roi, (name, function) in REGIONS.items():
    try:
        criteria = NC(rois=[roi], status='Traced', min_pre=50)
        neurons_df, _ = fetch_neurons(criteria)
    except Exception as e:
        print(f"UYARI: '{roi}' çekilemedi ({e}), atlanıyor.")
        continue

    neurons_df = neurons_df.dropna(subset=['somaLocation'])
    if neurons_df.empty:
        print(f"UYARI: '{roi}' bölgesinde konumlu nöron bulunamadı, atlanıyor.")
        continue

    neurons_df['total_syn'] = neurons_df['pre'] + neurons_df['post']
    neurons_df = neurons_df.sort_values('total_syn', ascending=False).head(MAX_PER_REGION)
    neurons_df[['x', 'y', 'z']] = pd.DataFrame(neurons_df['somaLocation'].tolist(), index=neurons_df.index)
    neurons_df['region'] = name
    neurons_df['function'] = function

    all_neurons.append(neurons_df[['bodyId', 'type', 'instance', 'region', 'function', 'x', 'y', 'z']])
    print(f"{name}: {len(neurons_df)} nöron eklendi.")

atlas_neurons = pd.concat(all_neurons, ignore_index=True)
# Bir nöron birden fazla bölgede olabilir (ör. EB/FB/PB); ilk bölgeyi tut
atlas_neurons = atlas_neurons.drop_duplicates(subset='bodyId', keep='first')
atlas_neurons.to_csv('atlas_neurons.csv', index=False)

body_ids = atlas_neurons['bodyId'].tolist()
_, roi_conn_df = fetch_adjacencies(body_ids, body_ids)
# Sonuç ROI başına bölünmüş gelir; nöron çifti başına topla
conn_df = roi_conn_df.groupby(['bodyId_pre', 'bodyId_post'], as_index=False)['weight'].sum()
conn_df.to_csv('atlas_edges.csv', index=False)

print(f"\nToplam {len(atlas_neurons)} nöron, {len(conn_df)} bağlantı kaydedildi.")