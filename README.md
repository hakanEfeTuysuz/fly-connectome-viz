# 🧠 Drosophila Connectome 3D Atlas

[![Testler](https://github.com/hakanEfeTuysuz/fly-connectome-viz/actions/workflows/test.yml/badge.svg)](https://github.com/hakanEfeTuysuz/fly-connectome-viz/actions/workflows/test.yml)

Bu proje, yetişkin bir meyve sineğinin (*Drosophila melanogaster*) beyin haritasını (connectome) analiz eder ve işlevsel beyin bölgelerini **gerçek anatomik şekilleri ve nöron morfolojileriyle** 3D olarak görselleştirir.

Veriler Janelia Research Campus'ün **FlyEM hemibrain v1.2.1** veri setinden, neuPrint API üzerinden çekilir. Koku, hafıza, navigasyon ve görme ile ilgili 8 beyin bölgesi; bölgelerin 3D yüzeyleri, her bölgenin karakteristik nöronlarının iskeletleri ve bölgeler arası sinaptik bağlantılarla birlikte modellenir.

### 🌐 [Canlı interaktif demo → hakanefetuysuz.github.io/fly-connectome-viz](https://hakanefetuysuz.github.io/fly-connectome-viz/)

### 🎮 Yeni: [Sinek Beyni Oyunu](https://hakanefetuysuz.github.io/fly-brain-game/): bu connectome ile çalışan bir beyin modeli 3D bahçede meyve topluyor, zehirli meyveden kaçınmayı öğreniyor ve terliklerden kaçıyor.

![Dönen 3D beyin atlası](demo.gif)

## 🎨 Bölgeler ve Temsilci Nöronlar

| Renk | Bölge | İşlev | Çizilen karakteristik nöronlar |
|---|---|---|---|
| 🟡 | **Mushroom Body (MB)** | Öğrenme ve hafıza | Kenyon hücreleri (KC), MB çıkış nöronları (MBON) |
| 🔵 | **Ellipsoid Body (EB)** | Uzamsal yönelim / navigasyon | Halka nöronları (ER), pusula nöronları (EPG) |
| 🟣 | **Fan-shaped Body (FB)** | Navigasyon ve uyku düzenlemesi | hΔ / vΔ kolumnar ve FB tanjansiyel nöronları |
| 🩵 | **Protocerebral Bridge (PB)** | Yön hissi / pusula | Δ7, PEN, PFN, PEG |
| 🟢 | **Antennal Lobe (AL)** | Koku algısı | Projeksiyon nöronları (PN) — AL → MB → LH yolağı |
| 🟠 | **Lateral Horn (LH)** | İçgüdüsel koku tepkileri | LHPV / LHAV / LHAD nöronları |
| 🔴 | **Medulla (ME)** | Görme — ilk işleme | Aksesuar medulla (aMe) nöronları* |
| 🟩 | **Lobula (LO)** | Hareket algısı (görme) | Lobula kolumnar (LC, LPLC) nöronları |

\* Hemibrain veri seti optik lobun yalnızca bir kısmını kapsar; medulla bu yüzden kesik görünür.

## 🔗 Bölgeler Arası Bağlantı

Her nöron, sinapslarının en çok bulunduğu bölgeye atanır ve bölge başına en güçlü 300 nöron arasındaki tüm sinapslar toplanır. Matriste beklenen biyolojik devreler açıkça görülür:

* **Koku yolağı:** Antennal Lobe → Mushroom Body ve Lateral Horn (projeksiyon nöronları)
* **Merkezi kompleks döngüsü:** Ellipsoid Body ↔ Protocerebral Bridge ↔ Fan-shaped Body
* **Hafıza → içgüdü:** Mushroom Body → Lateral Horn

<img src="connectivity.png" alt="Bölgeler arası bağlantı matrisi" width="620">

## 🚀 Özellikler

* **Gerçek bölge anatomisi:** 8 nöropilin neuPrint'ten alınan 3D yüzey mesh'leri, tüm beynin yarı saydam dış hattı içinde çizilir.
* **Nöron morfolojisi:** Her bölgenin karakteristik nöron tiplerinden ~25 nöronun iskeleti çekilir. İskeletlerdeki kısa uç dallar budanır ve iskeletler mesafeye göre sadeleştirilir. Böylece toplam ~230 bin düğümle tarayıcıda akıcı biçimde dönebilir.
* **Doğru anatomik yönelim:** Hemibrain koordinatları (x: sağ → sol, y: arka → ön, z: üst → alt) çizimden önce anatomik eksenlere çevrilir. Böylece beyin önden, yandan ve üstten doğru yönde görünür.
* **Canlı web sayfası:** GitHub Pages üzerinden kurulum gerektirmeden tarayıcıda (mobil dahil) açılır.
* **İnteraktif HTML:** Önden / Yandan / Üstten / Arkadan / 3/4 kamera butonları, lejanttan bölge gizleme/gösterme, nöron tipi ve ID gösteren ipuçları, açılıp kapatılabilen bölgeler arası bağlantı yayları.
* **Bağlantı analizi:** Bölgeden bölgeye sinaps sayısı ısı haritası (log ölçek).
* **Otomatik önizleme:** Dikey eksen etrafında dönen GIF ve statik kapak görseli.

## 🛠️ Kullanılan Teknolojiler

* **Dil:** Python
* **Kütüphaneler:** neuprint-python, navis, flybrains, Pandas, NumPy, Plotly, Kaleido, Pillow, python-dotenv

## 📦 Kurulum

```bash
git clone https://github.com/hakanEfeTuysuz/fly-connectome-viz.git
cd fly-connectome-viz

python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

neuPrint verisine erişmek için ücretsiz bir hesap ve token gerekir:

1. [neuprint.janelia.org](https://neuprint.janelia.org) adresinden Google hesabınızla giriş yapın.
2. Hesap menüsünden **Auth Token**'ınızı kopyalayın.
3. Proje kök dizininde bir `.env` dosyası oluşturup içine ekleyin:

```
NEUPRINT_APPLICATION_CREDENTIALS=token_buraya
```

## ▶️ Çalıştırma

```bash
python fetch_brain_outline.py   # tüm beynin dış hattı      -> brain_outline.npz
python fetch_meshes.py          # 8 bölgenin 3D yüzeyleri   -> roi_meshes.npz
python fetch_atlas.py           # nöronlar, bağlantılar, iskeletler -> *.csv  (~5 dk)
python visualize_atlas.py       # brain_atlas.html + connectivity.html
```

`brain_atlas.html` tarayıcıda açılır. Fareyle döndürebilir, tekerlekle yakınlaştırabilir, sağ üstteki butonlarla hazır açılara geçebilirsiniz. Lejanttaki **Bölgeler arası bağlantı** öğesine tıklayınca bağlantı yayları görünür.

Sadece iskeletleri yeniden çekmek için (ör. `regions.py`'deki nöron tiplerini değiştirdikten sonra):

```bash
python fetch_atlas.py --skeletons-only
```

README görsellerini (`demo.gif`, `demo.png`, `connectivity.png`) yeniden üretmek için:

```bash
python make_gif.py
```

GitHub Pages yayın sayfasını (`docs/index.html`) yeniden üretmek için (bölge yüzeyleri web için sadeleştirilir):

```bash
python make_site.py
```

Python paket sürümleri `requirements.txt` içinde sabitlenmiştir; bu sürümlerle `make_site.py` yayındaki `docs/index.html`'i birebir yeniden üretir. Yayın sayfasında yüzey üçgenlerinin köşe indeksleri 16 bit saklanır; sayfa ~10,2 MB yerine ~8,9 MB'tır, görüntü aynıdır.

## ✅ Testler

```bash
python -m unittest discover -s tests -v
```

Testler neuPrint'e bağlanmaz ve jeton gerektirmez; küçük yapay verilerle çalışır. Her push'ta GitHub Actions ile otomatik çalışırlar (yukarıdaki rozet). Neleri doğrular:
* **Anatomik yönelim:** Eksen dönüşümü beyni aynalamaz (sağ-sol korunur). Önden / yandan / üstten kamera açıları doğru tarafa bakar.
* **İskelet sadeleştirme:** Kısa uç dallar budanır, uzun dallar kalır. Kök, uç ve dallanma düğümleri korunur; her düğüm çizgide bir kez yer alır.
* **Yüzey sadeleştirme:** Geçerli, bozuk ve tekrarlı üçgen içermeyen bir yüzey çıkar.
* **Bağlantı matrisi ve figür:** Sinapslar bölgeler arasında doğru toplanır; zayıf (< 100 sinaps) bağlantılar çizilmez.
* **Yayın sayfası:** `docs/index.html` sabitlenen Plotly sürümüyle üretilmiştir, 8 bölgenin hepsini içerir ve boyutu makuldür.

## 🗂️ Dosya Yapısı

| Dosya | Görev |
|---|---|
| `regions.py` | Bölgeler, renkleri ve her bölgenin karakteristik nöron tipleri (tek kaynak) |
| `fetch_atlas.py` | Nöronları bölgelere atar, bağlantıları ve iskeletleri çeker, iskeletleri sadeleştirir |
| `fetch_meshes.py` / `fetch_brain_outline.py` | Bölge yüzeyleri ve beyin dış hattı |
| `atlas_plot.py` | Koordinat dönüşümü, 3D figür, kamera ayarları, bağlantı matrisi |
| `visualize_atlas.py` | İnteraktif HTML çıktıları |
| `make_gif.py` | README görselleri |
| `make_site.py` | GitHub Pages yayın sayfası (`docs/index.html`) |
| `tests/test_atlas.py` | Çevrimdışı testler (yapay veriyle) |

## 🎮 İlgili Proje

[**fly-brain-game**](https://github.com/hakanEfeTuysuz/fly-brain-game): FlyWire tam beyin connectome'undan koku, öğrenme ve kaçış devrelerini (Antennal Lobe → Lateral Horn / Mushroom Body, LC4/LPLC2 → Giant Fiber) gerçek sinaps ağırlıklarıyla kuran bir beyin modeli. Model, tarayıcıda oynanan bir 3D oyunda sineği yönetir ([oyna](https://hakanefetuysuz.github.io/fly-brain-game/)).

## ⚖️ Lisans ve atıf

* **Kod:** [MIT](LICENSE).
* **Veri:** Hemibrain connectome verisi Janelia'ya aittir ve kendi lisansıyla (CC-BY) kullanılır.
* **Atıf:** Projeyi kullanırsan GitHub'daki **"Cite this repository"** düğmesi ([CITATION.cff](CITATION.cff)) hazır atıf metni verir.

## 📚 Veri Kaynağı

Bu projede kullanılan connectome verisi [Janelia Research Campus – FlyEM Hemibrain](https://www.janelia.org/project-team/flyem/hemibrain) projesinden alınmıştır ve **CC-BY** lisansı altında sunulmaktadır.

> Scheffer, L. K. et al. (2020). *A connectome and analysis of the adult Drosophila central brain.* eLife 9:e57443.
