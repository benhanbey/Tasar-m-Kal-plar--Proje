**HyperCoach – Facade ve Composite ile Genişletme**

Yusuf Akça · 20232013086 · Yazılım Tasarım Kalıpları · Kod:
https://github.com/benhanbey/Tasar-m-Kal-plar--Proje
(patterns/composite.py, patterns/facade.py)

**1. Seçilen kalıplar ve nedeni**

**Composite** ve **Facade** kalıplarını seçtim. Projede bir antrenman
programı doğal olarak ağaçtır (program → gün → egzersiz), ama bunu ifade
eden bir yapı yoktu; Composite bu eksiği kapatıyor. Facade ise motorun,
Adapter'ların, Observer'ların ve Command geçmişinin elle bağlanmasını
gerektiren karmaşık alt sistem için tek giriş noktası sunuyor. Template
Method ve Iterator için projede bu kadar net bir ihtiyaç yoktu;
Python'da Iterator zaten dile gömülü olduğundan ayrı sınıf yazmak yapay
kalırdı.

**2. Eklenen özellikler**

**Composite – program ağacı ve hacim analizi.** ProgramComponent
arayüzünü ExerciseItem (yaprak) ve ProgramGroup (WorkoutDay,
SupersetBlock, TrainingProgram) uygular. Toplam set, tahmini süre ve
egzersiz başına haftalık hacim her düzeyde aynı çağrıyla hesaplanır: "bu
gün kaç dakika?", "haftada kaç set bench press?". Süperset seçeneği
(use_supersets) ağaca SupersetBlock düzeyini ekler: set sayısı aynı
kalır, dinlenme tur başına bir kez sayıldığı için süre kısalır,
toplamları hesaplayan kod değişmez. Motor, sakatlık kısıtına uyan ağacı
Program.schedule olarak üretir; set süresi Singleton konfigürasyonundan
okunur.

**Facade – tek giriş noktası.** HyperCoachFacade; program üretimi
(aktivite kaynaklarını birleştirme, ölçülen TDEE, çalışma yükleri),
takviye planı ve canlı antrenmanı (set kaydı, egzersiz değiştirme,
deload, geri al/yinele, özet) küçük bir arayüzle sunar. Gözlemcileri ve
komut geçmişini bağlamak Facade'ın işidir; gui.py ve demo.py yalnızca
Facade'ı kullanır. Alt sistem sınıfları yine doğrudan kullanılabilir.

**3. Benzer kalıplardan ayrım**

**Composite – Decorator:** İkisi de özyinelemeli sarmalama gibi görünür.
Decorator tek bir nesneyi sarıp davranış ekler (DeloadDecorator tek
reçeteyi değiştirir); Composite ise birden çok çocuğu olan bir ağaç
kurar ve sonucu çocukların toplamından üretir.

**Composite – Iterator / Visitor:** Iterator ağacı gezmenin yolunu,
Visitor ağaç üzerinde yeni işlemler eklemeyi çözer. Composite ise "parça
ve bütün aynı arayüzle kullanılır" sorununu çözer; burada hesaplar zaten
bileşenlerin kendi metotlarıdır.

**Facade – Adapter:** Adapter var olan bir arayüzü istemcinin beklediği
arayüze çevirir (GarminConnectService → FitnessDataTarget); Facade ise
yeni, daha basit bir arayüz tanımlar ve birden çok sınıfı koordine eder.
Adapter tek sınıfı uyarlar, Facade bir alt sistemi gizler.

**Facade – Mediator / Abstract Factory:** Mediator nesneler arasındaki
iletişimi merkezileştirir ve nesneler ondan haberdardır; alt sistem
sınıfları Facade'dan haberdar değildir. Abstract Factory ürün aileleri
üretir, Facade iş akışını sadeleştirir.

**4. Doğrulama**

Yeni özellikler 30 testle doğrulandı (projede toplam 149 test durumu,
%99 kapsama). Değişiklikler GitHub deposunda farklı günlerde yapılan
commit'lerle sunulmuştur.
