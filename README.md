
 # 🧊 Akıllı Tarif ve Buzdolabı Stok Takibi

**Yapay Zeka Destekli Yazılım Geliştirme** dersi kapsamında geliştirilen; evdeki mevcut gıda malzemelerini ve son kullanma tarihlerini (SKT) takip ederek gıda israfını önlemeyi, elde bulunan malzemelere göre en uygun yemek tariflerini önermeyi ve kurtarılan ürünlerin TL bazında tasarruf analizini sunmayı amaçlayan karar destek ve stok yönetim uygulamasıdır.

---

## 🎯 Projenin Amacı ve Özgün Değeri

Klasik *"elimdeki malzemeyle ne pişirebilirim?"* uygulamalarından farklı olarak bu sistem, ev içi gıda israfını azaltmaya odaklanan akıllı bir mutfak asistanı sunar:

* **Akıllı Envanter ve SKT Takibi:** Buzdolabındaki ürünlerin miktar, kategori, birim fiyat ve son kullanma tarihlerini kayıt altında tutar; tüketim tarihi yaklaşan ürünleri önceliklendirir.
* **İsraf Riski Skoru & Tarif Eşleştirme Motoru:** Son kullanma tarihi aciliyeti (**İ**), mevcut malzeme oranı (**M**), hazırlama süresi (**T**) ve kullanıcı/diyet uyumu (**H**) parametrelerini birleştiren ağırlıklı karar modeli ile gıda israfını en çok azaltan tarifleri üst sırada önerir:
  * **Formül:** `S = 0.40 × İ + 0.25 × M + 0.20 × T + 0.15 × H`
* **Yapay Zeka Destekli Market Fişi Ayrıştırma (Receipt Parser):** Google Gemini (`google-genai`) altyapısı kullanarak *"SÜTAŞ 1LT TM YAĞLI"* gibi kısaltılmış Türkçe market fişi metinlerini yapılandırılmış JSON formatına (`product_name`, `category`, `shelf_life_days`) dönüştürür ve stoğa aktarır.
* **Acil Ürün Odaklı Yapay Zeka Tarif Üretici:** Dolapta son kullanma tarihi yaklaşan malzemeleri öncelikli olarak tüketen özgün tarifler, malzeme listeleri ve hazırlama adımları üretir.
* **Yapay Zeka Güvenlik Duvarı (Guardrails & Validation):** Kullanıcı girdilerindeki zararlı komutları (*Prompt Injection*) engelleyen güvenlik filtreleri (`PromptInjectionError`) ve Pydantic tabanlı yapılandırılmış çıktı doğrulaması ile güvenli LLM entegrasyonu sağlar.
* **TL Bazında Tasarruf Analitiği:** Çöpe gitmekten kurtarılan ürünlerin parasal karşılığını `SavingsLog` üzerinden kayıt altına alıp görsel grafiklerle raporlar.

---

## 🏗️ Sistem Mimarisi (Clean Architecture)

Proje, sorumlulukların ayrılığı (*Separation of Concerns*) ve bağımlılıkların tersine çevrilmesi (*Dependency Inversion*) prensiplerine uygun olarak katmanlı mimari yapısında tasarlanmıştır:

```text
┌─────────────────────────────────────────────────────────────┐
│                Kullanıcı Arayüzü (ui / Streamlit)            │
│   Stok Yönetimi • Fiş Metni Girişi • Tarif & Tasarruf Paneli │
└──────────────────────────────┬──────────────────────────────┘
                               │ HTTP / REST (JSON)
┌──────────────────────────────▼──────────────────────────────┐
│                   API Katmanı (src/api / FastAPI)            │
│       REST Uç Noktaları • İstek Doğrulama • Hata Yönetimi    │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│              İş Mantığı Servisleri (src/services)            │
│   • ai_service.py (Gemini Fiş Okuma, Acil Tarif, Guardrails) │
│   • İsraf Riski Skoru ve Tasarruf Hesaplama Servisleri       │
└──────────────┬───────────────────────────────┬──────────────┘
               │                               │
┌──────────────▼──────────────┐ ┌──────────────▼──────────────┐
│ Veri Erişimi (repositories) │ │   Veri Modelleri (domain)    │
│  fridge_repository.py       │ │  FridgeItem, Recipe,         │
│  (CRUD & Stok Sorguları)    │ │  RecipeIngredient, SavingsLog│
└──────────────┬──────────────┘ └─────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────────────┐
│            Altyapı & Veritabanı (src/infrastructure)         │
│      PostgreSQL (Docker) • SQLite (Yerel) • Seed Verileri    │
└─────────────────────────────────────────────────────────────┘
```

---

## 📂 Proje Klasör Yapısı

```text
akilli-tarif-ve-buzdolabi-stok-takibi/
├── docs/                          # Mimari tasarım ve proje dokümantasyonu
├── src/
│   ├── api/                       # FastAPI REST uç noktaları ve hata yönetimi
│   ├── domain/                    # SQLAlchemy veritabanı varlık modelleri
│   ├── infrastructure/            # Veritabanı bağlantısı ve örnek veri yükleyici (seed)
│   ├── repositories/              # Veritabanı CRUD ve stok sorgu katmanı (fridge_repository.py)
│   └── services/                  # Yapay zeka servisi (ai_service.py) ve iş mantığı
├── tests/                         # Birim testleri ve AI güvenlik testleri (test_ai_guardrails.py)
├── ui/                            # Streamlit tabanlı kullanıcı arayüzü ve tasarruf paneli
├── .env.example                   # Ortam değişkenleri yapılandırma şablonu
├── buzdolabi_local.db             # Yerel geliştirme ve hızlı test SQLite veritabanı
├── docker-compose.yml             # PostgreSQL ve SonarQube servis yapılandırması
├── requirements.txt               # Python 3.14 uyumlu proje bağımlılıkları
└── README.md                      # Proje dokümantasyonu
```

---

## 🛠️ Teknoloji Yığını

| Katman | Kullanılan Teknolojiler |
| :--- | :--- |
| **Programlama Dili** | Python 3.14 |
| **Backend & REST API** | FastAPI, Uvicorn |
| **Frontend (Kullanıcı Arayüzü)** | Streamlit |
| **Yapay Zeka & Doğrulama** | Google Gemini API (`google-genai`), Pydantic v2, Regex Guardrails |
| **Veritabanı & ORM** | PostgreSQL, SQLite, SQLAlchemy |
| **DevOps & Konteyner** | Docker, Docker Compose |
| **Test & Kod Kalitesi** | Pytest, SonarQube |

---

## ⚙️ Kurulum ve Çalıştırma Rehberi

### 1. Projeyi Bilgisayara İndirin
```bash
git clone [https://github.com/uzunemine0/akilli-tarif-ve-buzdolabi-stok-takibi.git](https://github.com/uzunemine0/akilli-tarif-ve-buzdolabi-stok-takibi.git)
cd akilli-tarif-ve-buzdolabi-stok-takibi
git checkout dev
```

### 2. Ortam Değişkenlerini Yapılandırın (`.env`)
Proje ana dizinindeki `.env.example` dosyasını kopyalayarak `.env` dosyasını oluşturun ve kendi Google Gemini API anahtarınızı ekleyin:
```bash
cp .env.example .env
```
`.env` dosyası içeriği örneği:
```env
GEMINI_API_KEY=your_google_gemini_api_key_here
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/buzdolabi_db
```

### 3. Docker Servislerini Başlatın (PostgreSQL ve SonarQube)
Veritabanı ve kod kalitesi analiz servislerini tek komutla ayağa kaldırın:
```bash
docker-compose up -d
```
* **PostgreSQL Veritabanı:** `localhost:5432`
* **SonarQube Arayüzü:** `http://localhost:9000`

### 4. Python Kütüphanelerini Kurun ve Başlangıç Verilerini Yükleyin
```bash
pip install -r requirements.txt
python -m src.infrastructure.seed
```

### 5. Uygulamayı Çalıştırın
Uygulamayı çalıştırmak için iki ayrı terminal açın:

**1. Terminal — Backend API Sunucusu (FastAPI):**
```bash
uvicorn src.api.main:app --reload
```
* Swagger API Dokümantasyonu: `http://localhost:8000/docs`

**2. Terminal — Kullanıcı Arayüzü (Streamlit):**
```bash
streamlit run ui/app.py
```
* Web Arayüzü: `http://localhost:8501`

---

## 🧪 Testler ve Kod Kalitesi (Pytest & SonarQube)

### Birim ve Yapay Zeka Güvenlik Testleri
Yapay zeka servisinin yapılandırılmış JSON çıktıları ve *Prompt Injection* güvenlik korumaları `pytest` ile doğrulanmaktadır:
```bash
pytest
```

### Statik Kod Analizi ve Teknik Borç Takibi
Docker üzerinde çalışan SonarQube servisi (`http://localhost:9000`) aracılığıyla kod kalitesi, güvenlik açıkları ve teknik borç metrikleri düzenli olarak analiz edilmektedir.

---

## 🤖 Yapay Zeka Destekli Geliştirme Süreci

Bu proje geliştirilirken doğrudan tek parça kod üretimi yerine **mimari odaklı, modüler ve denetlenebilir** bir mühendislik süreci izlenmiştir:

1. **Mimari ve Domain Tasarımı:** Kodlamaya başlamadan önce katman kuralları ve veritabanı modelleri (`docs/`) tanımlanmıştır.
2. **İzole Dal (Branch) ve Pull Request Akışı:** Her modül kendi `feature/...` dalında geliştirilmiş, kod incelemesi sonrasında `dev` dalında birleştirilmiştir.
3. **Yapay Zeka Güvenliği (Guardrails):** `src/services/ai_service.py` içerisinde kötü niyetli kullanıcı girdilerini filtreleyen desen kontrolleri ve Pydantic şema doğrulamaları uygulanmıştır.

---

## 👥 Ekip ve Görev Dağılımı

| Rol | Ekip Üyesi | Sorumluluk Alanı | Geliştirilen Modüller |
| :--- | :--- | :--- | :--- |
| **1. Rol — Altyapı & Veritabanı** | **Emine Uzun** | Docker kurulumu, SQL veritabanı tabloları, örnek veri yükleyici ve CRUD sorguları | `docker-compose.yml`, `src/domain/`, `src/infrastructure/`, `src/repositories/` |
| **2. Rol — İsraf Skoru & Algoritma** | **Canan Pelin Yıldırım** | SKT aciliyet puanlaması ve ağırlıklı İsraf Riski Skoru (**S**) hesaplama mantığı | `src/services/` |
| **3. Rol — Yapay Zeka & Güvenlik** | **Şevval Arslan** | Gemini tabanlı market fişi ayrıştırma, acil tarif üretimi ve Prompt Injection koruması | `src/services/ai_service.py`, `tests/test_ai_guardrails.py` |
| **4. Rol — REST API & Arayüz** | **Ceren Nihal Vural** | FastAPI uç noktaları, hata yönetimi, Streamlit stok ve TL tasarruf paneli | `src/api/`, `ui/` |


## ⭐ S-Score (Akıllı Tarif Puanlama) Entegrasyonu ve Arayüz Güncellemesi

Bu güncelleme ile yapay zekâ tarafından üretilen tarifler, buzdolabındaki son kullanma tarihi yaklaşan ürünleri kurtarmaya ve kullanıcı tercihlerine göre ağırlıklı bir puanlama algoritması (**S-Score**) ile sıralanarak Streamlit arayüzünde görünür hâle getirilmiştir.

### 1. Yapılan Değişiklikler

* **Backend (`src/api/ai_routes.py`) — Dal: `feature/s-score-integration` (`553da1f`):**
  * `scoring_service.py` içinde tanımlı S-Score hesaplama mantığı `POST /ai/generate-recipes` endpoint'ine entegre edildi.
  * Üretilen tarifler aşağıdaki ağırlıklara göre puanlanıp büyükten küçüğe sıralanacak şekilde düzenlendi:
    * **I (İsraf Kurtarma):** `%40`
    * **M (Malzeme Uyumu):** `%25`
    * **T (Diyet Tercihi):** `%20`
    * **H (Hazırlama Süresi):** `%15`
  * API yanıtına her tarif için `s_score` ve alt bileşen puanları (`I`, `M`, `T`, `H`) eklendi.

* **Arayüz (`ui/app.py`) — Dal: `feature/ui-s-score` (`2fcd618`):**
  * Ekip arkadaşımızın `dev` dalındaki *"Ürün Ekle"* sayfa düzeni güncellemesi (`5b3a51a`) korunarak yalnızca `tarifleri_goster()` fonksiyonu ve ilgili CSS stili (`.s-score-badge`) güncellendi.
  * Her tarif kartının sağ üst köşesine **S-Score rozeti** (skor ve yüzde formatında, örn. `⭐ S-Score: 0.90 (%90)`) eklendi.
  * Kartların altına açılır/kapanır **`📊 Puan Detayları (I, M, T, H)`** bileşeni eklendi.
  * API yanıtında skor alanları bulunmayan durumlarda arayüzün hata vermemesi için güvenli kontrol (`s_score is not None` ve `guvenli_sayi`) sağlandı.

### 2. Hata Ayıklama ve Test Süreci

1. **Arayüzde S-Score Rozetinin Görünmemesi:**
   * Streamlit arayüzü güncellendikten sonra yapılan ilk testte tarifler gelmesine rağmen S-Score rozeti görüntülenmedi.
   * **Kök Neden:** Backend S-score entegrasyonunu içeren `feature/s-score-integration` dalı henüz `dev` dalına birleştirilmediği için `feature/ui-s-score` dalı eski `src/api/ai_routes.py` sürümü üzerinden çalışıyordu (`Select-String` ile `rank_recipes` çağrısının eksik olduğu doğrulandı).
   * **Çözüm:** `git merge feature/s-score-integration` komutu ile backend değişiklikleri çakışmasız şekilde `feature/ui-s-score` dalına dahil edildi (`cd04371`).

2. **Uçtan Uca Doğrulama (Uvicorn + Streamlit):**
   * Servisler `docker compose up -d`, `uvicorn src.api.main:app --reload` ve `streamlit run ui/app.py` ile çalıştırılarak `http://127.0.0.1:8000/docs` (Swagger) ve `http://localhost:8501` (Streamlit) üzerinden test edildi.
   * **Örnek Test Çıktısı:**
     * *1. Unsuz ve Sütlü Elmalı Tatlı Krep* — **S-Score: `0.90 (%90)`** (`20 dakika`, Glutensiz)
     * *2. Badem Unlu Fırınlanmış Elma Dilimleri* — **S-Score: `0.84 (%84)`** (`25 dakika`, Glutensiz)
   * Kart sıralamasının yüksek puandan düşüğe doğru çalıştığı ve puan detaylarının açılır alanda düzgün görüntülendiği doğrulandı.

3. **Git Birleştirme ve Doğrulama:**
   * Değişiklikler **Pull Request #11** (`75a755c`) ile `Create a merge commit` yöntemi kullanılarak `dev` dalına birleştirildi.
   * `git branch -r --merged origin/dev` ve `git pull origin dev` ile hem `feature/s-score-integration` hem `feature/ui-s-score` dallarının uzak ve yerel `dev` dalında güncel olduğu doğrulandı (`src/api/ai_routes.py` ve `ui/app.py` — toplam 123 ekleme, 8 silme).

### 3. Çalıştırma Komutları

```powershell
# 1. Veritabanını başlat
docker compose up -d

# 2. Backend API (1. Terminal)
uvicorn src.api.main:app --reload

# 3. Streamlit Arayüzü (2. Terminal)
streamlit run ui/app.py

# 🧊 Akıllı Tarif ve Buzdolabı Stok Takibi

## 🎯 Projenin Amacı

Bu proje, evdeki mevcut gıda malzemelerini ve son kullanma tarihlerini (SKT) takip ederek gıda israfını önlemeyi amaçlayan akıllı bir stok ve tarif yönetim uygulamasıdır.

Uygulama temel olarak şu hedefleri gerçekleştirir:
* **Stok ve SKT Takibi:** Buzdolabındaki ürünlerin miktarlarını ve son kullanma tarihlerini kayıt altında tutarak tüketim tarihi yaklaşan gıdaları önceliklendirmek.
* **Akıllı Tarif Önerisi:** Elde bulunan malzemelerle (özellikle son kullanma tarihi yaklaşan ürünlerle) yapılabilecek en uygun yemek tariflerini kullanıcıya önermek.
* **Tasarruf Analizi:** Çöpe gitmekten kurtarılan ürünler sayesinde sağlanan ekonomik kazancı TL bazında hesaplayıp kullanıcıya göstermek.

  ## Canlı Demo

Uygulamayı doğrudan tarayıcı üzerinden test edebilirsiniz:
-[[https://img.shields.io/badge/Canl%C4%B1%20Demo-Streamlit%20Uygulamas%C4%B1n%C4%B1%20A%C3%A7-FF4B4B?style=for-the-badge]](https://akilli-buzdolabi.streamlit.app/) 
### Önemli Kullanım Notları
- **Ortak Demo Ortamı:** Uygulamanın mevcut sürümünde kullanıcı girişi / yetkilendirme (authentication) sistemi bulunmamaktadır. Bu nedenle canlı demo, tüm kullanıcıların aynı buzdolabı stoğunu görüntüleyip düzenleyebildiği **tek bir ortak veri alanı** olarak çalışmaktadır.
- **Test Verileri:** Demo sırasında kişisel veya hassas bilgi girilmemesi rica olunur. Sunum ve test amaçlı eklenen örnek malzemeler tüm ziyaretçiler tarafından görülebilir.
- **İlk Açılış Süresi:** Backend (Render) ve arayüz (Streamlit Community Cloud) ücretsiz planda barındırıldığı için uygulama bir süre kullanılmadığında uyku moduna geçer. İlk girişte sunucunun uyanması **30–60 saniye** kadar sürebilir.

### Gelecek Geliştirme Planı (Roadmap)
- [ ] **Kullanıcı Giriş ve Yetkilendirme Sistemi:** FastAPI + JWT ve şifre hash'leme (`bcrypt`) ile kayıt/giriş yapısı eklenerek her kullanıcının yalnızca kendi buzdolabı stoğunu ve tarif geçmişini yönetmesi sağlanacaktır.
- [ ] **Kalıcı Veritabanı Mimarisi:** Kullanıcı bazlı veri ayrımı için `user_id` ilişkisi içeren PostgreSQL veritabanı yapısına geçiş yapılacaktır.

