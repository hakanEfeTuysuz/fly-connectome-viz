"""neuPrint'ten atlas verisini çeker.

Üç dosya üretir:
  atlas_neurons.csv  — her nöron, sinapslarının en çok bulunduğu bölgeye atanır
  atlas_edges.csv    — atlas nöronları arasındaki sinaptik bağlantılar
  skeletons.csv      — bölge başına temsilci nöronların (sadeleştirilmiş) 3D iskeletleri
"""
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from neuprint import Client, NeuronCriteria as NC, fetch_neurons, fetch_adjacencies

from regions import REGIONS, SIGNATURE_TYPES

load_dotenv()

MAX_PER_REGION = 300      # ağ analizi için bölge başına en çok nöron
SKEL_MIN_DIST = 300       # iskelet sadeleştirme: zincir düğümleri arası en az mesafe (voksel, 1 = 8 nm)
SKEL_MIN_TWIG = 800       # bundan kısa uç dallar (dikenler) budanır (voksel; 800 ≈ 6.4 µm)


def connect_with_retry(server, dataset, token, max_retries=8, delay=5):
    for attempt in range(1, max_retries + 1):
        try:
            print(f"Bağlantı deneniyor ({attempt}/{max_retries})...")
            client = Client(server, dataset=dataset, token=token)
            print("Bağlantı başarılı!")
            return client
        except Exception as e:
            print(f"Başarısız: {e}")
            if attempt == max_retries:
                raise
            time.sleep(delay)


def fetch_region_neurons():
    """Her bölgedeki nöronları çeker ve her nöronu tek bir bölgeye atar."""
    infos, counts = [], []
    for roi, (name, _) in REGIONS.items():
        try:
            df, roi_df = fetch_neurons(NC(rois=[roi], status='Traced', min_pre=20))
        except Exception as e:
            print(f"UYARI: '{roi}' çekilemedi ({e}), atlanıyor.")
            continue
        infos.append(df)
        counts.append(roi_df[roi_df['roi'].isin(REGIONS)])
        print(f"{name}: {len(df)} aday nöron")

    info = pd.concat(infos).drop_duplicates('bodyId').set_index('bodyId')
    counts = pd.concat(counts).drop_duplicates(['bodyId', 'roi'])
    counts['roi_syn'] = counts['pre'] + counts['post']

    # Bir nöron birden çok bölgeye uzanabilir (ör. EB/FB/PB);
    # sinapslarının en çok bulunduğu bölgeye ata
    best = counts.sort_values('roi_syn', ascending=False).drop_duplicates('bodyId')
    best = best.set_index('bodyId')[['roi', 'roi_syn']]

    neurons = info[['type', 'instance', 'pre', 'post', 'somaLocation']].join(best, how='inner')
    neurons['total_syn'] = neurons['pre'] + neurons['post']
    neurons['roi_frac'] = neurons['roi_syn'] / neurons['total_syn']
    neurons['region'] = neurons['roi'].map(lambda r: REGIONS[r][0])
    neurons['function'] = neurons['roi'].map(lambda r: REGIONS[r][1])

    soma = neurons['somaLocation'].map(lambda s: s if isinstance(s, list) else [None] * 3)
    neurons[['x', 'y', 'z']] = pd.DataFrame(soma.tolist(), index=neurons.index)

    neurons = (neurons.reset_index()
               .sort_values('roi_syn', ascending=False)
               .groupby('roi', group_keys=False).head(MAX_PER_REGION))
    cols = ['bodyId', 'type', 'instance', 'roi', 'region', 'function',
            'roi_syn', 'total_syn', 'roi_frac', 'x', 'y', 'z']
    return neurons[cols].reset_index(drop=True)


def pick_skeleton_neurons():
    """Her bölge için SIGNATURE_TYPES'taki karakteristik tiplerden, bölgede en çok
    sinapsı olan ve tipleri çeşitli nöronları seçer."""
    picks, seen = [], set()
    for roi, specs in SIGNATURE_TYPES.items():
        name = REGIONS[roi][0]
        for pattern, limit, per_type in specs:
            try:
                df, roi_df = fetch_neurons(NC(type=pattern, regex=True, rois=[roi], status='Traced'))
            except Exception as e:
                print(f"UYARI: {roi} / {pattern} çekilemedi ({e})")
                continue
            if df.empty:
                continue
            roi_df = roi_df[roi_df['roi'] == roi]
            roi_syn = (roi_df['pre'] + roi_df['post']).groupby(roi_df['bodyId']).sum()
            df = df.assign(roi_syn=df['bodyId'].map(roi_syn).fillna(0))
            df = df[~df['bodyId'].isin(seen)].sort_values('roi_syn', ascending=False)
            df = df[df.groupby('type').cumcount() < per_type].head(limit)
            seen.update(df['bodyId'])
            picks.append(df.assign(region=name)[['bodyId', 'type', 'region']])
        print(f"{name}: {sum(len(p) for p in picks if p['region'].iloc[0] == name)} iskelet seçildi")
    return pd.concat(picks, ignore_index=True)


def prune_twigs(skel, min_len=SKEL_MIN_TWIG):
    """Bir dallanma noktasından uca kadar toplam uzunluğu `min_len`'den kısa dalları siler."""
    xyz = dict(zip(skel['node'], skel[['x', 'y', 'z']].to_numpy(dtype=float)))
    parent = dict(zip(skel['node'], skel['parent']))
    n_children = skel['parent'].value_counts().to_dict()
    leaves = set(skel['node']) - set(n_children)

    drop = set()
    for leaf in leaves:
        twig, node, length = [leaf], leaf, 0.0
        while parent[node] != -1 and n_children.get(parent[node], 0) == 1:
            length += np.linalg.norm(xyz[node] - xyz[parent[node]])
            node = parent[node]
            twig.append(node)
        if parent[node] == -1:  # tek dallı nöron: dokunma
            continue
        length += np.linalg.norm(xyz[node] - xyz[parent[node]])
        if length < min_len:
            drop.update(twig)
    return skel[~skel['node'].isin(drop)]


def simplify_skeleton(skel, min_dist=SKEL_MIN_DIST, min_twig=SKEL_MIN_TWIG):
    """İskeleti sadeleştirir: önce kısa uç dalları budar, sonra kök, uç ve dallanma
    düğümlerini koruyarak aradaki zincirlerde yalnızca son tutulan düğümden en az
    `min_dist` voksel uzaklaşınca yeni düğüm tutar.

    `skel` sütunları: node, parent (-1 = kök), x, y, z.
    """
    skel = prune_twigs(skel, min_twig)
    xyz = dict(zip(skel['node'], skel[['x', 'y', 'z']].to_numpy(dtype=float)))
    children = skel.groupby('parent')['node'].apply(list).to_dict()
    roots = skel.loc[skel['parent'] == -1, 'node'].tolist()

    new_parent = {}
    stack = [(r, -1, 0.0) for r in roots]  # (düğüm, son tutulan ata, birikmiş mesafe)
    while stack:
        node, kept_anc, dist = stack.pop()
        kids = children.get(node, [])
        if kept_anc == -1 or len(kids) != 1 or dist >= min_dist:
            new_parent[node] = kept_anc
            kept_anc, dist = node, 0.0
        for k in kids:
            stack.append((k, kept_anc, dist + np.linalg.norm(xyz[k] - xyz[node])))

    out = skel[skel['node'].isin(new_parent)].copy()
    out['parent'] = out['node'].map(new_parent)
    return out


def fetch_skeletons(client, picks):
    def one(row):
        for attempt in range(3):
            try:
                skel = client.fetch_skeleton(int(row.bodyId), format='pandas', heal=True)
                skel = simplify_skeleton(skel.rename(columns={'rowId': 'node', 'link': 'parent'}))
                skel.insert(0, 'bodyId', row.bodyId)
                skel['region'] = row.region
                skel['type'] = row.type
                return skel
            except Exception as e:
                last = e
                time.sleep(2)
        print(f"UYARI: {row.bodyId} iskeleti alınamadı ({last})")
        return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(one, picks.itertuples()))
    skels = pd.concat([s for s in results if s is not None], ignore_index=True)
    skels[['x', 'y', 'z']] = skels[['x', 'y', 'z']].round().astype(int)
    return skels[['bodyId', 'type', 'region', 'node', 'parent', 'x', 'y', 'z']]


if __name__ == '__main__':
    client = connect_with_retry(
        'neuprint.janelia.org',
        dataset='hemibrain:v1.2.1',
        token=os.environ['NEUPRINT_APPLICATION_CREDENTIALS'],
    )

    # --skeletons-only: sadece 3D iskeletleri yeniden çek (ağ verisine dokunma)
    if '--skeletons-only' not in sys.argv:
        neurons = fetch_region_neurons()
        neurons.to_csv('atlas_neurons.csv', index=False)
        print(f"\n{len(neurons)} nöron kaydedildi:")
        print(neurons['region'].value_counts().to_string())

        body_ids = neurons['bodyId'].tolist()
        _, roi_conn = fetch_adjacencies(body_ids, body_ids)
        # Sonuç ROI başına bölünmüş gelir; nöron çifti başına topla
        edges = roi_conn.groupby(['bodyId_pre', 'bodyId_post'], as_index=False)['weight'].sum()
        edges.to_csv('atlas_edges.csv', index=False)
        print(f"{len(edges)} bağlantı kaydedildi.")

    print("\nTemsilci nöronlar seçiliyor...")
    picks = pick_skeleton_neurons()
    print(f"{len(picks)} iskelet çekiliyor...")
    skels = fetch_skeletons(client, picks)
    skels.to_csv('skeletons.csv', index=False)
    print(f"{skels['bodyId'].nunique()} iskelet, {len(skels)} düğüm kaydedildi.")
