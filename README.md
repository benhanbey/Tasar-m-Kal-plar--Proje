# HyperCoach

[![CI](https://github.com/benhanbey/Tasar-m-Kal-plar--Proje/actions/workflows/ci.yml/badge.svg)](https://github.com/benhanbey/Tasar-m-Kal-plar--Proje/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)

**Yapay zekâ destekli, kişiselleştirilmiş antrenman ve takviye asistanı.**
Nişantaşı Üniversitesi · Bilgisayar Mühendisliği · Yazılım Tasarım Kalıpları dersi dönem projesi
(Yusuf Akça – 20232013086).

## Amaç

Çoğu fitness uygulaması herkese aynı programı verir; kullanıcının seviyesini, hedefini, sakatlıklarını
ve gerçek antrenman performansını (RPE/RIR) hesaba katmaz. HyperCoach bu eksiği kapatan bir
**masaüstü uygulaması ve çekirdek yazılım kütüphanesidir**:

- Kullanıcının **seviyesine** (başlangıç/orta/ileri) ve **hedefine** (hipertrofi/güç/dayanıklılık) göre haftalık plan ve set–tekrar–yoğunluk reçetesi üretir.
- **Sakatlık** bölgesine göre riskli egzersizleri çıkarır, gerektiğinde **deload** (hacim düşürme) uygular.
- Her set girildiğinde **hacim yükünü, tahmini 1RM'i ve bir sonraki yük artışını** (progressive overload) anında günceller; yanlış girişler **geri alınabilir**.
- Apple Health, Strava, Garmin, Fitbit ve CSV'den gelen aktiviteyi tek formata çevirir; sabit aktivite çarpanı yerine **ölçülen TDEE** hesaplar.
- Programı **ağaç** olarak (program → gün → süperset → egzersiz) modeller; günlük süreyi ve egzersiz başına haftalık seti hesaplar. İstenirse uygun egzersizleri **süperset** yaparak aynı set sayısını daha kısa sürede tamamlatır.
- Tüm akışı tek **Facade** üzerinden sunar.
- Protein açığına, kreatin ve kafeine yönelik **takviye önerisi** üretir.

![HyperCoach masaüstü arayüzü](docs/ekran-goruntusu.png)

## Yöntem: tasarım kalıpları

Projede **9 GoF kalıbı** vardır; üç grubun her birinden en az iki tane. Hepsi bu projede yazılmıştır
(dilin hazır kalıpları ve lambda ile karşılama kullanılmamıştır), arayüzler `abc.ABC` ile tanımlıdır.

| Grup | Kalıp | Dosya | Çözdüğü problem |
|---|---|---|---|
| Yaratımsal | **Factory Method** | [`patterns/factory_method.py`](src/hypercoach/patterns/factory_method.py) | Seviyeye göre plan nesnesi üretimi; istemci somut sınıfı bilmez |
| Yaratımsal | **Singleton** | [`config.py`](src/hypercoach/config.py) | Fizyolojik eşiklerin tüm modüllerde tek ve tutarlı kaynaktan okunması |
| Yapısal | **Adapter** | [`patterns/adapter.py`](src/hypercoach/patterns/adapter.py) | Apple Health / Strava / Garmin / Fitbit / CSV / takviye API'lerinin ortak formata uyarlanması |
| Yapısal | **Composite** | [`patterns/composite.py`](src/hypercoach/patterns/composite.py) | Program → gün → süperset → egzersiz ağacında toplam set, süre ve haftalık hacmin her düzeyde aynı arayüzle hesaplanması |
| Yapısal | **Facade** | [`patterns/facade.py`](src/hypercoach/patterns/facade.py) | Motor, adapter'lar, gözlemciler ve komut geçmişi için tek ve basit giriş noktası |
| Yapısal | **Decorator** | [`patterns/decorator.py`](src/hypercoach/patterns/decorator.py) | Reçeteye deload ve sakatlık kısıtlarının birleştirilebilir biçimde eklenmesi |
| Davranışsal | **Strategy** | [`patterns/strategy.py`](src/hypercoach/patterns/strategy.py) | Hedefe göre farklı set–tekrar–yük hesaplama algoritması |
| Davranışsal | **Observer** | [`patterns/observer.py`](src/hypercoach/patterns/observer.py) | Set girildiği anda hacim, 1RM ve yük önerisinin canlı güncellenmesi |
| Davranışsal | **Command** | [`patterns/command.py`](src/hypercoach/patterns/command.py) | Set ekleme, egzersiz değiştirme ve deload işlemlerinde geri al / yinele |

Katılımcı rolleri ve "kaldırılırsa ne bozulur" gerekçeleri: **[docs/PATTERNS.md](docs/PATTERNS.md)**

## Mimari

```mermaid
flowchart LR
    U[UserProfile] --> E[HyperCoachEngine]
    E -->|Factory Method| P[WorkoutPlan]
    E -->|Strategy| R[Prescription]
    R -->|Decorator| D[Deload / Sakatlık kısıtı]
    C[(ConfigurationManager<br/>Singleton)] -.eşikler.-> D
    C -.eşikler.-> E
    A[Garmin / Fitbit / CSV / Apple / Strava] -->|Adapter| N[NormalizedActivity]
    N --> E
    H[CommandHistory] -->|Command| S[WorkoutSession]
    S -->|Observer| O[Hacim · 1RM · Yük önerisi]
    R -->|Composite| T[Program ağacı: gün → süperset → egzersiz]
    F[HyperCoachFacade] -.tek giriş.-> E
    F -.-> H
    F -.-> N
```

## Hızlı başlangıç

```bash
git clone https://github.com/benhanbey/Tasar-m-Kal-plar--Proje.git
cd Tasar-m-Kal-plar--Proje
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m hypercoach.gui           # bilgi girişli masaüstü arayüzü
python -m hypercoach.demo          # hazır örnek kullanıcıyla konsol çıktısı
pytest --cov=hypercoach            # testler ve kapsama
```

Gereksinim: Python 3.10+. Çalışma zamanı bağımlılığı yoktur. Ayrıntı: [docs/INSTALL.md](docs/INSTALL.md)

### Kısa kullanım

```python
from hypercoach.models import Goal, Level, Sex, UserProfile
from hypercoach.patterns.facade import HyperCoachFacade

user = UserProfile(age=22, weight_kg=80, height_cm=180, sex=Sex.MALE,
                   level=Level.INTERMEDIATE, goal=Goal.HYPERTROPHY, injuries=("knee",))
app = HyperCoachFacade()
program = app.create_program(user)
print(program.plan.split_name, program.schedule.total_sets(), "set/hafta")
fast = app.create_program(user, use_supersets=True)   # aynı set, daha kısa süre
print(round(fast.schedule.estimated_minutes()), "dk/hafta")
```

## Testler

`pytest` ile çalışır; her kalıp için ayrı test dosyası vardır ve GitHub Actions
([ci.yml](.github/workflows/ci.yml)) her push'ta Python 3.10 ve 3.12 ile testleri çalıştırır.
Güncel sonuç: **113 test fonksiyonu, 149 test durumu (parametreli dahil), satır kapsaması %99.**
Test planı ve sonuçlar: **[docs/TESTING.md](docs/TESTING.md)**

## Proje yapısı

```
src/hypercoach/
  models.py  physiology.py  progression.py  supplements.py  engine.py  demo.py
  gui.py  forms.py  motivation.py  # masaüstü arayüzü, girdi doğrulama, motivasyon iletileri
  assets/                        # arayüz görseli
  config.py                      # Singleton
  patterns/
    strategy.py  factory_method.py  adapter.py  observer.py  decorator.py
    command.py  composite.py  facade.py
tests/                           # kalıp başına bir test dosyası + alan mantığı
docs/                            # kurulum, test, kalıp dokümanları, proje raporu
.github/workflows/ci.yml         # sürekli entegrasyon
```

## Dokümanlar

- [Kurulum](docs/INSTALL.md) · [Test](docs/TESTING.md) · [Tasarım kalıpları](docs/PATTERNS.md)
- [Kapsamlı proje raporu](docs/HyperCoach_Kapsamli_Bitirme_Projesi_Raporu.docx)
- [Command + Adapter ödev açıklaması](docs/ODEV_ACIKLAMA.docx)
- [Facade + Composite ödev açıklaması](docs/ODEV_ACIKLAMA_FACADE_COMPOSITE.docx)

## Kapsam ve yol haritası

Bu sürüm iş mantığı katmanını (FR-01…FR-05 çekirdeği) içerir. Garmin, Fitbit ve Strava servisleri
sabit veri döndüren simülasyonlardır. Öneriler eğitilmiş bir modelden değil, açıklanabilir kurallardan
(RPE/RIR, Brzycki, Mifflin-St Jeor) üretilir; makine öğrenmesi gelecek çalışmadır. Masaüstü arayüzü (tkinter) kullanıcı bilgilerini alıp program ve takviye önerir. Web API, mobil arayüz ve kalıcı veri katmanı gelecek çalışmadır.
