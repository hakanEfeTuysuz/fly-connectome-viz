"""Atlas bölgelerinin tek kaynağı: neuPrint ROI adı -> (görünen isim, işlev, renk)."""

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

REGION_COLORS = {
    'Mushroom Body': '#FFC83D',
    'Ellipsoid Body': '#4C8DFF',
    'Fan-shaped Body': '#B26BFF',
    'Protocerebral Bridge': '#1ED6B4',
    'Antennal Lobe': '#3DDC6E',
    'Lateral Horn': '#FF8A3D',
    'Medulla': '#FF4D6D',
    'Lobula': '#C6F43D',
}

ROI_BY_NAME = {name: roi for roi, (name, _) in REGIONS.items()}

# 3D çizimde her bölgeyi temsil edecek karakteristik nöron tipleri:
# (tip regex'i, en çok kaç nöron, aynı tipten en çok kaç nöron)
SIGNATURE_TYPES = {
    'MB(R)': [('KC.*', 20, 2),                 # Kenyon hücreleri: MB'nin lobları
              ('MBON.*', 6, 1)],               # MB çıkış nöronları
    'EB':    [('ER.*', 14, 2),                 # halka (ring) nöronları
              ('EPG', 8, 8),                   # pusula nöronları
              ('ExR.*', 3, 1)],
    'FB':    [('hDelta.*', 10, 1), ('vDelta.*', 5, 1), ('FB.*', 10, 1)],
    'PB':    [('Delta7', 5, 5), ('PEN.*', 6, 3), ('PFN.*', 8, 2), ('PEG', 4, 4)],
    'AL(R)': [('.*_(ad|l|v|lv|il|l2)PN.*', 22, 1),  # projeksiyon nöronları: AL → MB → LH
              ('.*LN.*', 3, 1)],               # yerel ara nöronlar
    'LH(R)': [('LHPV.*', 10, 1), ('LHAV.*', 10, 1), ('LHAD.*', 5, 1)],
    'ME(R)': [('aMe.*', 20, 1), ('MC.*', 5, 1)],  # hemibrain'de medulla kısmen kesik
    'LO(R)': [('LC.*', 18, 1), ('LPLC.*', 4, 1), ('LT.*', 3, 1)],  # lobula kolumnar nöronlar
}
