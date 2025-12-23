# 🏥 ProspeX - İlaç Etkileşim Analiz Sistemi

## Baştan Sona Setup Kılavuzu

Yeni bir ortamda projeyi kurmak için adım adım talimatlar.

---

## 📋 Ön Gereksinimler

- **Python 3.11+** ([indir](https://www.python.org/downloads/))
- **Git** ([indir](https://git-scm.com/))
- **OpenAI API Key** ([openai.com](https://platform.openai.com))
- Modern tarayıcı (Chrome, Firefox, Edge)

---

## 🚀 Kurulum Adımları

### 1. Projeyi Klonla

```bash
git clone <repository-url>
cd ProspeX2
```

### 2. Python Sanal Ortamı Oluştur

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Gerekli Paketleri Kur

```bash
cd backend
pip install -r requirements.txt
```

**requirements.txt içeriği:**
```
Flask==3.0.0
Flask-CORS==4.0.0
PyPDF2==3.0.1
python-dotenv==1.0.0
openai>=2.14.0
requests>=2.31.0
beautifulsoup4>=4.12.0
httpx==0.27.2
Werkzeug>=3.0.0
```

### 4. .env Dosyasını Oluştur

Backend klasöründe `.env` dosyası oluştur:

```bash
cd backend
```

**backend/.env:**
```
OPENAI_API_KEY=sk-your-actual-api-key-here
```

⚠️ **ÖNEMLİ**: OpenAI API keyi'ni [platform.openai.com](https://platform.openai.com) adresinden al

### 5. Veri Hazırlığı

Proje 200 ilaç ile önceden yapılandırılmıştır:

```
data/
├── titck_medicines.json    # 200 ilaç verileri
└── titck_medicines.csv     # CSV formatı (opsiyonel)

İlaçlar/
├── ILAC_1_kub.pdf
├── ILAC_1_kt.pdf
└── ... (200 ilaç için PDF prospektüsleri)
```

**Daha fazla ilaç eklemek istersen:**

```bash
cd backend
python scraper.py --max 500 --sleep 2 --pdf-sleep 0.5
```

Parametreler:
- `--max`: Kaç ilaç çekilecek (default: hepsi)
- `--sleep`: İstekler arası bekleme (saniye)
- `--pdf-sleep`: PDF indirmeleri arası bekleme

---

## ▶️ Uygulamayı Başlat

### Backend'i Başlat

```bash
cd backend
python app.py
```

**Beklenen çıktı:**
```
======================================================================
🚀 İLAÇ ETKİLEŞİM ANALİZ SİSTEMİ
======================================================================
📊 Veri kaynağı: .../data/titck_medicines.json
🤖 OpenAI: ✓ Yapılandırıldı
💊 Yüklenen ilaç sayısı: 200
📥 PDF'i indirilmiş: 200/200
======================================================================
 * Running on http://127.0.0.1:5000
```

### Frontend'i Aç

1. `frontend/index.html` dosyasını tarayıcıda aç veya
2. VS Code Live Server kullanıyorsan sağ tıkla → "Open with Live Server"

**URL:** http://127.0.0.1:5000 (backend'den sunuluyor) veya doğrudan `index.html`

---

## 🎯 Kullanım

Sistem 3 ana özelliği sunar:

### 1. 💊 İlaç Etkileşimi Analiz Et

- Veritabanından iki ilaç seç
- OpenAI analizi sonucunu gör
- Risk seviyesi: YEŞİL (Güvenli) → SARI (Dikkat) → KIRMIZI (Tehlikeli) → KONTRENDİKE

### 2. 📄 Prospektüs ile Kontrol

- Kendi PDF prospektüslerini yükle
- OpenAI iki prospektüsü karşılaştırıp etkileşim analiz et
- Mevcut veritabanında olmayan ilaçlar için ideal

### 3. 📚 Demo Örnekler

- Bilinen ilaç etkileşim senaryoları
- Risk seviyeleri öğrenme
- Sistem hakkında bilgi edinme

---

## 🔌 API Endpoints

### GET /api/medicines
Tüm yüklenen ilaçları listele

```bash
curl http://127.0.0.1:5000/api/medicines
```

**Cevap:**
```json
{
  "success": true,
  "count": 200,
  "medicines": [...]
}
```

### POST /api/check-interaction
Seçilen iki ilaçın etkileşimini analiz et

```bash
curl -X POST http://127.0.0.1:5000/api/check-interaction \
  -H "Content-Type: application/json" \
  -d '{
    "medicine1": "İLAÇ ADI 1",
    "medicine2": "İLAÇ ADI 2"
  }'
```

### POST /api/check-interaction-pdf
Yüklenen PDF'leri analiz et

```bash
curl -X POST http://127.0.0.1:5000/api/check-interaction-pdf \
  -F "pdf1=@dosya1.pdf" \
  -F "pdf2=@dosya2.pdf"
```

### GET /api/demo-interactions
Demo örneklerini gör

```bash
curl http://127.0.0.1:5000/api/demo-interactions
```

---

## 📁 Proje Yapısı

```
ProspeX2/
├── backend/
│   ├── app.py                 # Flask uygulaması ve API endpoints
│   ├── scraper.py             # TİTCK scraper (ilaç ve PDF indirme)
│   └── requirements.txt        # Python paketleri
├── frontend/
│   ├── index.html             # Ana sayfa
│   ├── script.js              # JavaScript mantığı
│   └── style.css              # Stil ve tasarım
├── data/
│   └── titck_medicines.json   # 200 ilaç verileri
├── İlaçlar/                   # PDF prospektüsleri
├── README.md                  # Bu dosya
└── .env                       # OpenAI API key (git'te track edilmiyor)
```

---

## 🔧 Sorun Giderme

### "ModuleNotFoundError: No module named 'flask'"

```bash
pip install -r backend/requirements.txt
```

### "PermissionError: API key bulunamadı"

- `.env` dosyasında `OPENAI_API_KEY` var mı kontrol et
- Key formatı: `sk-...` ile başlamalı
- Dosya `backend/` klasöründe olmalı

### "PDF'lerden metin çıkarılamadı"

- PDF dosyaları PDF 1.4+ formatında olmalı
- Scanned PDF'ler (görüntü) analiz edilemez

### Port 5000 zaten kullanılıyor

```bash
# Başka bir port kullan
python app.py --port 5001
```

---

## 🚀 Üretim Ortamı (Production)

Geliştirme sunucusu yerine Gunicorn kullan:

```bash
pip install gunicorn
gunicorn --bind 0.0.0.0:5000 --workers 4 app:app
```

---

## 📊 Teknoloji Stack

| Bileşen | Teknoloji |
|---------|-----------|
| **Backend** | Flask 3.0.0 |
| **AI/ML** | OpenAI GPT-4o-mini |
| **Frontend** | HTML5 + CSS3 + Vanilla JS |
| **PDF İşleme** | PyPDF2 3.0.1 |
| **Veri Kaynağı** | TİTCK (Türkiye İlaç ve Tıbbi Cihaz Kurumu) |
| **Database** | JSON (titck_medicines.json) |

---

## 📝 Lisans

Bu proje eğitim amaçlıdır. TİTCK verilerinin kullanımı [TİTCK şartlarına](https://www.titck.gov.tr) uygun olmalıdır.

---

## 💡 Geliştirme İpuçları

### Logger Ekle

```python
import logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)
logger.debug("İlaç analiz ediliyor...")
```

### OpenAI API kullanımını optimize et

```python
# İsteği cache'le - aynı kombinasyonda tekrar sorgulamayı önle
```

### Veritabanını genişlet

```bash
python scraper.py --max 5000 --sleep 3 --pdf-sleep 1
```

---

## 📞 Destek

Sorularınız için:
- API dökümentasyonunu kontrol et
- Backend logs'ları incele: `app.py` çıktısında hata mesajları

---

**Başarılar! 🎉**
