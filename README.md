# SoilGrids API Backend Service

Docker ile cloud'a deploy edilebilen FastAPI backend servisi. SoilGrids REST API'sini kullanarak koordinat bazlı toprak verilerini döndürür.

## 🚀 Hızlı Başlangıç

### Docker ile Çalıştırma (Önerilen)

```bash
# Projeyi çalıştır
docker-compose up --build

# Arka planda çalıştır
docker-compose up -d --build
```

API şu adreste çalışacak: `http://localhost:8000`

### Local Geliştirme

```bash
# Virtual environment oluştur
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# Bağımlılıkları yükle
pip install -r requirements.txt

# Uygulamayı çalıştır
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 📖 API Kullanımı

### Toprak Verisi Sorgulama

```bash
# Koordinat ile tüm toprak özelliklerini al
curl "http://localhost:8000/api/v1/soil?lat=39.925&lon=32.837"
```

### Örnek Response

```json
{
  "status": "success",
  "coordinates": {
    "lat": 39.925,
    "lon": 32.837
  },
  "data": {
    "clay": {...},
    "sand": {...},
    "silt": {...},
    "phh2o": {...},
    "soc": {...},
    "nitrogen": {...},
    "cec": {...},
    "bdod": {...}
  }
}
```

### Swagger Dökümantasyonu

Tarayıcıda açın: `http://localhost:8000/docs`

## 🔧 Ortam Değişkenleri

| Değişken | Varsayılan | Açıklama |
|----------|------------|----------|
| `REDIS_URL` | `redis://redis:6379` | Redis bağlantı URL'i |
| `CACHE_TTL` | `86400` | Cache süresi (saniye, 24 saat) |
| `API_TIMEOUT` | `30` | SoilGrids API timeout (saniye) |

## 🐳 Cloud Deployment

### Docker Image Build

```bash
docker build -t soilgrids-api .
```

### Heroku Deployment

```bash
heroku container:push web
heroku container:release web
```

### AWS ECS / Google Cloud Run

Docker image'ı registry'ye push edin ve container service'de çalıştırın.

## 📊 Dönen Toprak Özellikleri

| Özellik | Açıklama |
|---------|----------|
| `clay` | Kil içeriği (%) |
| `sand` | Kum içeriği (%) |
| `silt` | Silt içeriği (%) |
| `phh2o` | pH değeri (su ile) |
| `soc` | Organik karbon (g/kg) |
| `nitrogen` | Azot içeriği (g/kg) |
| `cec` | Katyon değişim kapasitesi |
| `bdod` | Bulk density (kg/dm³) |
| `ocd` | Organik karbon yoğunluğu |
| `cfvo` | Kaba parça hacim oranı |

## 📝 Lisans

MIT License
