# Test Dokümanı

## Çalıştırma

```bash
pytest                                              # tüm testler
pytest tests/test_strategy.py                       # tek kalıp
pytest -v                                           # test adlarıyla
pytest --cov=hypercoach --cov-report=term-missing   # kapsama raporu
```

Testler her push'ta GitHub Actions ile Python 3.10 ve 3.12'de çalışır ([ci.yml](../.github/workflows/ci.yml)).

## Test planı

Her kalıp için ayrı dosya vardır; alan mantığı ve motor entegrasyonu `test_domain.py` içindedir.
"Fonksiyon" sayısı `def test_...` adedidir; parametreli testler birden çok durum çalıştırdığı için
"durum" sütunu pytest'in çalıştırdığı gerçek test sayısıdır.

| Dosya | Kapsam | Fonksiyon | Durum | Doğrulanan davranış |
|---|---|---|---|---|
| `test_strategy.py` | Strategy | 11 | 19 | Arayüz soyut; Context çalışma zamanında strateji değiştirir; hedef→strateji eşlemesi; set, yük bandı ve dinlenmenin seviyeye bağlı hesaplanması; yaşa göre yoğunluk ayarı; 1RM'den çalışma yükü ve plaka yuvarlama |
| `test_factory_method.py` | Factory Method | 5 | 7 | Her seviye doğru Product'ı üretir; Creator ve Product soyut; geçersiz seviye `ValueError` |
| `test_adapter.py` | Adapter | 11 | 15 | Apple/Strava/Garmin/Fitbit/CSV/takviye çıktıları ortak formata dönüşür; Fitbit'te toplam değil aktif kalori; hatalı CSV reddi; `consolidate` ortalama alır |
| `test_observer.py` | Observer | 5 | 5 | Tüm gözlemciler bilgilendirilir; detach ve tekrar attach; en iyi 1RM korunur |
| `test_decorator.py` | Decorator | 6 | 6 | Deload %10; sakatlık kısıtı; dekoratörler her sırada birleşir; Singleton ayarını okur |
| `test_singleton.py` | Singleton | 5 | 5 | Tek örnek; 30 thread altında tek örnek; bilinmeyen anahtar reddi; `reset` |
| `test_command.py` | Command | 11 | 11 | Komut soyut; execute/undo/redo; geri almada Observer'ların güncellenmesi; yeni komut redo'yu temizler; geçmiş sınırı |
| `test_composite.py` | Composite | 17 | 19 | Arayüz soyut; yaprak ve grup aynı arayüzle hesaplanır; özyinelemeli toplam; döngü reddi; süperset süresi; plandan ağaç üretimi; sakatlık filtresi; süperset seçeneği set sayısını korur, süreyi her seviyede kısaltır |
| `test_facade.py` | Facade | 11 | 11 | Program üretimi alt sistemleri birleştirir; sakatlık, deload ve süperset Composite ağacına yansır; aktivite kaynakları birleşir; oturum başlamadan hata; log/undo/redo ve özet; program düzenleme; oturum sıfırlama |
| `test_domain.py` | Alan mantığı | 15 | 20 | BMR/TDEE, Brzycki 1RM, hacim yükü, RPE/RIR kuralı, takviye motoru, ölçülen TDEE, 1RM'den yük, motorun kalıpları birleştirmesi, demo |
| `test_forms.py` | Arayüz girdileri | 5 | 15 | Form metinleri profile dönüşür; hatalı giriş anlaşılır iletiyle reddedilir; program satırları; set sonrası öneri |
| `test_gui.py` | Masaüstü arayüzü | 8 | 8 | Bilgi girilince program ve takviye görünür; bilgi değişince sonuç değişir; eksik bilgi uyarısı; süperset seçeneği; set kaydı ve geri alma; karşılama ekranı; günlük ilerleme halkası; 72 seviye–hedef–sakatlık birleşimi (ekran yoksa atlanır) |
| `test_motivation.py` | Motivasyon iletileri | 3 | 8 | Her hedefin iletisi var; hedefi aşan set sayılmaz; ileti duruma göre değişir, RPE 10’da dinlenme önerilir |
| **Toplam** | | **113** | **149** | |

## Sonuçlar (Python 3.15, pytest 9)

- **149 test geçti, 0 başarısız.**
- **Satır kapsama: %99** (1170 ifade, 17 kaçan: `gui.py` pencere açılışı ve kaydırma çubuğu, `demo.py` `__main__` koruması ve `composite.py` içinde 1 satır).

## RPE/RIR kural tablosu (testle doğrulanır)

| RPE | RIR | Yük çarpanı |
|---|---|---|
| 10 | 0 | 1.000 (sabit; deload önerilir) |
| 9 | 1 | 1.000 |
| 7 | 3 | 1.000 |
| 6 | 4 | 1.025 (+%2,5) |
| ≤5 | ≥5 | 1.050 (+%5, üst sınır) |

## Strateji tablosu (testle doğrulanır)

| Hedef | Set | Tekrar | Yoğunluk | Dinlenme |
|---|---|---|---|---|
| Hipertrofi | 3 / 4 / 5 (seviye) | 8–12 | %70–80 (≥50 yaş: %65–75) | 90 sn |
| Güç | 3 / 4 / 5 | 3–5 | %80–90 / %85–92 / %85–95 (≥50 yaş: üst sınır %90) | 150 / 180 / 210 sn |
| Dayanıklılık | 2 / 3 / 3 | 12–15 (başlangıç), 15–20 | %50–65 | 45 / 40 / 35 sn |
