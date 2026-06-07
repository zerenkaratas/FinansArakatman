# Finansal Veri Simülasyonu ve Ara Katman (Data Middleware) Projesi

Bu proje kapsamında, bir borsa kuruluşu için gerçeğe yakın veriler üreten bir simülatör (generator) ve bu verileri belirli güvenlik ile format standartlarına göre işleyen bir ara katman (middleware) geliştirilmiştir.

---

## 🚀 Kurulum ve Çalıştırma (Quick Start)

Proje tamamen Docker mimarisi üzerine kuruludur. Kendi bilgisayarınızda herhangi bir Python veya kütüphane kurmanıza gerek yoktur; yalnızca Docker Desktop'ın kurulu ve çalışır durumda olması yeterlidir.

### Başlatma
1. Terminal veya komut satırında projenin ana dizinine (`docker-compose.yml` dosyasının bulunduğu yer) gidin.
2. Aşağıdaki komutu çalıştırarak sistemi arka planda (detached mode) ayağa kaldırın:
   ```bash
   docker compose up --build -d
   ```
3. Konteynerler çalışmaya başladığı anda simülatör veri üretecek ve ara katman bunları işleyip ana dizindeki `outputs` klasörüne (HTML, CSV, JSON formatlarında) kaydedecektir.

### Stres Testini (Performans Modu) Aktif Etme
Varsayılan ayarlarda sistem saniyede 1-5 arası veri üretir. Sistemin yüksek yük altındaki hızını test etmek isterseniz, `docker-compose.yml` dosyasındaki `generator` servisinin altında yer alan ortam değişkenlerine `STRESS_MODE=true` ayarını ekleyip projeyi yeniden başlatmanız yeterlidir. Bu mod, saniyede 1.000 ila 5.000 arası log gönderecektir.

### Sistemi Durdurma
Arka planda çalışan konteynerleri temiz bir şekilde kapatmak ve sistemi tamamen durdurmak için:
```bash
docker compose down
```

---

## 🏗️ Mimari ve Çalışma Mantığı
Mimaride mikroservis yaklaşımı benimsenmiştir. İki farklı modül birbirinden bağımsız Docker konteynerleri içerisinde çalıştırılmaktadır. İletişimi hızlandırmak, ağ yükünü hafifletmek ve olası gecikmeleri (latency) minimuma indirmek amacıyla HTTP API yerine doğrudan **TCP Socket** haberleşmesi tercih edilmiştir.

Sistemin temel çalışma mantığı şu şekildedir:
- **Simülatör (Generator) Servisi:** Sürekli olarak finansal olayları taklit eden log verileri (EFT işlemleri, hatalar, TC Kimlik numaraları vb.) üretir ve bunları TCP bağlantısı üzerinden gönderir.
- **Ara Katman (Middleware) Servisi:** 5000 portunu dinleyerek gelen logları anlık olarak teslim alır ve işleme (filtreleme, dönüştürme) bandına sokar.

---

## 📐 Tasarım Kalıplarının Kullanımı (Design Patterns)
Sistemin esnekliğini artırmak, kod karmaşasını (spaghetti code) önlemek ve modüler bir yapı kurmak amacıyla üç farklı tasarım kalıbı (Design Pattern) projeye entegre edilmiştir.

### 1. Chain of Responsibility (Sorumluluk Zinciri)
Gelen log verilerini tek bir blokta işlemek yerine ardışık bir üretim bandı (pipeline) yapısı kurulmuştur.
- **ParserHandler:** Karmaşık log metni Regex kullanılarak anlamlı bir anahtar-değer (dictionary) veri yapısına çevrilir.
- **FilterHandler:** Performans isterinin sağlanması için `INFO` ve `WARN` gibi daha düşük öncelikli loglar zincirin en başındayken işlemden düşürülür (filtrelenir).
- **SecurityHandler:** Güvenlik isterini karşılamak amacıyla, ilgili logda bulunan kredi kartı, TC kimlik numaraları ve e-posta adresleri maskelenerek (`****`) anonim hale getirilir.
- **EnrichmentHandler:** Zenginleştirme isteri için loglara eşsiz bir işlem numarası (*transaction_id*) ve kritiklik (*severity*) etiketi eklenir.

### 2. Observer (Gözlemci)
Sorumluluk zincirinden başarıyla ve temizlenmiş olarak çıkan logların, dinleyici konumundaki birimlere eşzamanlı olarak iletilmesi için bu kalıp kullanılmıştır. `LogPublisher` sınıfı, işlenmiş logları kendisine kayıtlı olan format stratejilerine otomatik olarak dağıtır. 

### 3. Strategy (Strateji)
Sistem Admin, CyberSec ve Web Dev rolleri için farklı çıktılar (sırasıyla HTML, CSV, JSON) üretilebilmesi adına üç farklı strateji sınıfı tanımlanmıştır. Her bir strateji sınıfı, veriyi kendi ilgili formatında biçimlendirip `outputs` dizinine dosya olarak kaydeder. Gelecekte sisteme yeni bir format (örneğin XML) eklenmek istenirse, mevcut kod yapısı bozulmadan (Open-Closed prensibi) sadece yeni bir strateji sınıfı yazılarak entegrasyon sağlanabilir.

---

## ⚡ Performans Analizi Sonuçları
Ara katmanın işlem kapasitesini ölçmek amacıyla simülatör modülüne eklenen stres modunda (`STRESS_MODE=true`) yapılan ölçümlerde:

Normal veri akışında (saniyede 1-5 veri) sistem kaynakları (CPU ve RAM) neredeyse hiç kullanılmazken; stres testinde saniyede 1.000 ile 5.000 adet log gönderimi yapılmıştır. Bu aşamada TCP altyapısının düşük gecikme avantajı sayesinde bağlantıda bir darboğaz (bottleneck) gözlemlenmemiştir. 

Sorumluluk zincirinin en başındaki INFO/WARN filtreleme işleminin, önemsiz verilerin gereksiz yere belleğe ve diske yazılmasını engellemesi sayesinde, sistem aşırı yük altında dahi oldukça stabil ve kararlı bir performans sergileyerek hata (ERROR) loglarını saniyeler içinde ayrıştırıp dosyalara aktarmayı başarmıştır.
