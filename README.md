# 🐜 ACO ile Kargo Rotası Optimizasyonu – Antalya / Muratpaşa

**Öğrenci No:** 2212721064 → son hane **4** → **Senaryo 4**

> Antalya'nın Muratpaşa ilçesindeki bir kargo firması 20 farklı mağazaya günde 1 kez uğramak zorundadır. En kısa rotayı seçiniz.

Bu projede kargo şubesinden (depo) çıkıp 20 mağazanın hepsine bir kez uğrayan ve tekrar şubeye dönen en kısa rota **Karınca Kolonisi Algoritması (Ant Colony Optimization – ACO)** ile bulunuyor. Derste kuş uçuşu mesafe ile yaptığımız uygulamadan farklı olarak koordinatlar **Google Geocoding API**, gerçek yol mesafeleri ise **Google Routes API – Compute Route Matrix (driving)** ile alınıyor. Sonuçlar **Streamlit** arayüzünde harita ve grafik olarak gösteriliyor.

## 📁 Proje Yapısı

```
aco_yol_optimizasyonu/
├── main.py                   # Streamlit ana uygulama dosyası
├── run_aco.py                # Arayüzsüz terminalden çalıştırma (figure/ içine grafik kaydeder)
├── config.py                 # ACO parametre ayarları
├── requirements.txt          # Gerekli kütüphaneler
├── aco_kargo_rotasi.ipynb    # Adım adım anlatım notebook'u
├── .env.example              # .env için örnek (gerçek anahtar YOK)
├── data/
│   └── coordinates.py        # Depo + 20 mağazanın adresleri
├── core/
│   ├── haversine.py          # Kuş uçuşu mesafe (yedek)
│   ├── matrix_utils.py       # Google Geocoding + Routes / Distance Matrix API
│   ├── osm_utils.py          # OpenStreetMap yedeği (Nominatim + OSRM)
│   └── ant_algorithm.py      # ACO algoritması
├── visual/
│   └── plotting.py           # Folium harita + yakınsama grafiği
├── .streamlit/
│   └── secrets.toml.example  # secrets.toml için örnek
└── figure/                   # rota.png, convergence.png (gitignore'da)
```

## ⚙️ Kurulum

```bash
git clone https://github.com/birhatarslann/aco_yol_optimizasyonu.git
cd aco_yol_optimizasyonu
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Google Maps API anahtarı

1. [Google Cloud Console](https://console.cloud.google.com/) üzerinden bir proje oluşturup faturalandırmayı açın, **Geocoding API** ve **Routes API**'yi etkinleştirin. (Eski Distance Matrix API 2025 itibarıyla "legacy" olduğu için yeni projelerde açılamıyor; kod önce Routes API'yi, olmazsa Distance Matrix API'yi deniyor.)
2. Bir API anahtarı oluşturun.
3. Anahtarı aşağıdaki iki yoldan biriyle ekleyin:

```bash
cp .env.example .env
# .env içine: GOOGLE_MAPS_API_KEY=kendi_anahtariniz
```
veya
```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# secrets.toml içine: GOOGLE_MAPS_API_KEY = "kendi_anahtariniz"
```

`.env`, `.streamlit/secrets.toml`, `figure/` ve `data/cache/` **.gitignore** içinde olduğu için repoya gönderilmez.

> **Anahtar yoksa ya da Google hata verirse** uygulama durmuyor, OpenStreetMap tabanlı ücretsiz servislere geçiyor:
> - Koordinatlar: **Nominatim** (OpenStreetMap adres arama)
> - Yol mesafeleri: **OSRM** (OpenStreetMap verisiyle gerçek sürüş mesafesi)
>
> Bunlara da ulaşılamazsa son çare olarak **kuş uçuşu × 1.3** kullanılıyor. Hangi kaynağın kullanıldığı arayüzün üstünde yazıyor.

## ▶️ Çalıştırma

```bash
streamlit run main.py
```

Terminalden hızlı deneme (grafikleri `figure/` klasörüne kaydeder):

```bash
python run_aco.py
```

## 🖥️ Arayüz

- **Sol menü:** karınca sayısı, iterasyon sayısı, α, β, buharlaşma oranı (ρ), Q, mesafeye/süreye göre optimizasyon, sabit seed
- **Lokasyonlar:** depo + 20 mağazanın adresleri ve koordinatları
- **Mesafe matrisi:** Google'dan gelen km cinsinden yol mesafeleri
- **En kısa rota haritası:** durak sıra numaralarıyla Folium haritası
- **Yakınsama grafiği:** iterasyonlara göre en kısa mesafenin değişimi
- **Rota sırası tablosu:** hangi mağazaya hangi sırayla gidileceği

## 🧠 Algoritma

1. Her karınca depodan (0. düğüm) başlar.
2. Bir sonraki mağazayı aşağıdaki olasılıkla seçer (rulet tekerleği):

   P(i→j) = τᵢⱼ^α · ηᵢⱼ^β / Σ τᵢₖ^α · ηᵢₖ^β    (η = 1 / mesafe)

3. Tüm mağazalar gezilince depoya döner, tur uzunluğu L hesaplanır.
4. Feromon güncelleme:
   - Buharlaşma: τ ← (1 − ρ) · τ
   - Bırakma: her karınca geçtiği kenarlara Q / L ekler
5. Her iterasyonda bulunan en iyi tur saklanır ve grafiğe eklenir.

Google'dan gelen mesafeler tek yönlü olabildiği için (A→B ≠ B→A) matris simetrik kabul edilmedi, feromon sadece gidilen yöne bırakılıyor.

| Parametre | Varsayılan | Açıklama |
|---|---|---|
| Karınca sayısı | 30 | Her iterasyonda tur oluşturan karınca |
| İterasyon | 150 | Tekrar sayısı |
| α | 1.0 | Feromonun etkisi |
| β | 2.0 | Mesafenin (sezgisel bilginin) etkisi |
| ρ | 0.1 | Buharlaşma oranı |
| Q | 100 | Feromon sabiti |

Parametre denemelerinde ρ = 0.4 gibi yüksek buharlaşma oranlarında algoritmanın erken bir tura kilitlendiğini, ρ = 0.1 ile daha kısa turlar bulduğunu gördüm. Denemeler notebook'un 6. bölümünde.

## 📍 Lokasyonlar

Depo: Kargo Şubesi – Doğuyaka Mah. · Mağazalar: Kaleiçi, MarkAntalya AVM, Işıklar Cad., Şirinyalı, TerraCity AVM, Güzeloba, Yeşilbahçe, Çağlayan, Kızıltoprak, Meltem, Etiler, Memurevleri, Ermenek, Demircikara, Bahçelievler, Kışla, Yenigün, Altındağ, Konuksever, Lara Caddesi (hepsi Muratpaşa ilçesinde).

## 🛠️ Kullanılan Teknolojiler

Python · NumPy · Pandas · Matplotlib · Folium · Streamlit · Google Maps Geocoding & Routes API · OpenStreetMap (Nominatim, OSRM)
