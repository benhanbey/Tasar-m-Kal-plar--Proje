**HyperCoach – Command ve Adapter ile Genişletme**

Yusuf Akça · 20232013086 · Yazılım Tasarım Kalıpları · Kod:
https://github.com/benhanbey/Tasar-m-Kal-plar--Proje
(patterns/command.py, patterns/adapter.py)

**1. Seçilen kalıplar ve nedeni**

**Command** ve **Adapter** kalıplarını seçtim. Singleton
(ConfigurationManager) ve Factory Method (WorkoutPlanCreator) projede
zaten vardı; Command projede hiç yoktu ve gerçek bir eksiği kapatıyor,
Adapter ise yeni bir gereksinimle (daha fazla veri kaynağı) mevcut
tasarımın genişleyebildiğini gösteriyor.

**2. Eklenen özellikler**

**Command – geri al / yinele.** Canlı antrenmanda yanlış girilen bir set
hacmi, tahmini 1RM'i ve RPE/RIR tabanlı yük önerisini bozar. Her işlem
artık bir komut nesnesidir: LogSetCommand (set ekle),
ReplaceExerciseCommand (egzersiz değiştir) ve ApplyDeloadCommand (deload
uygula). CommandHistory (Invoker) komutları çalıştırır, geri alır ve
yineler; Receiver'lar WorkoutSession ve ProgramEditor'dır. Geri alınan
set, Observer'lara (on_set_removed) bildirilir; böylece hacim, 1RM ve
yük önerisi de eski hâline döner.

**Adapter – yeni veri kaynakları.** Garmin, Fitbit (iç içe JSON) ve
kullanıcının elle yüklediği CSV için adapter'lar eklendi; hepsi
FitnessDataTarget arayüzüne uyar. Fitbit'in "caloriesOut" alanı bazal
metabolizmayı da içerdiğinden adapter yalnızca "activityCalories"
alanını alır. ActivityAggregator.consolidate() kaynakları (aynı günü
raporladıkları için toplamak yerine ortalayarak) tek aktiviteye indirger
ve motor, sabit aktivite çarpanı yerine ölçülen TDEE = BMR + aktif
kalori değerini hesaplar. İş mantığı hiçbir kaynağın alan adını bilmez.

**3. Benzer kalıplardan ayrım**

**Command – Strategy:** Strategy, "nasıl hesaplanır" sorusuna ait
değiştirilebilir bir algoritmadır; durumsuzdur ve geçmişi tutulmaz.
Command ise bir isteği parametreleriyle birlikte nesneye çevirir, bir
Receiver'a bağlıdır, undo() taşır ve geçmişte saklanır.
HypertrophyStrategy yalnızca reçete hesaplar; LogSetCommand ise yapılan
işi geri alabilir.

**Command – Memento:** Memento nesnenin durumunun anlık görüntüsünü
saklar. LogSetCommand ve ReplaceExerciseCommand ters işlemi tanımlar
(seti çıkarır, eski egzersizi geri koyar). ApplyDeloadCommand önceki
reçeteyi sakladığı için Memento'ya yaklaşır; ancak işlemin kendisini de
temsil ettiğinden Command kalır.

**Command – Observer:** Observer bir olayı birden çok dinleyiciye yayar;
Command tek bir isteği nesneleştirir. Projede ikisi birlikte çalışır:
komut seti ekler/çıkarır, Observer sonuçları günceller.

**Adapter – Facade:** Facade karmaşık bir alt sistem için yeni ve basit
bir arayüz tanımlar; Adapter ise değiştiremediğimiz mevcut bir arayüzü,
istemcinin beklediği Target'a çevirir (GarminConnectService →
FitnessDataTarget).

**Adapter – Decorator / Proxy / Bridge:** Decorator ve Proxy arayüzü
korur (davranış ekler, erişimi denetler); Adapter arayüzü değiştirir.
Bridge, soyutlama ile uygulamayı baştan ayırmak için tasarlanır; Adapter
ise önceden var olan uyumsuz sınıfları sonradan uyduruyor. Projedeki
DeloadDecorator aynı Prescription arayüzünü korurken, GarminAdapter
servisin farklı arayüzünü FitnessDataTarget'a dönüştürür.

**4. Doğrulama**

Yeni özellikler 22 yeni testle doğrulandı (toplam 74 test, %99 kapsama).
Değişiklikler GitHub deposunda en az iki farklı günde yapılan
commit'lerle sunulmuştur.
