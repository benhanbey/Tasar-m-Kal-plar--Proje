# Tasarım Kalıpları ve Rol Eşlemesi

Projede **9 GoF kalıbı** vardır: yaratımsal 2, yapısal 4, davranışsal 3. Hepsi bu projede yazılmıştır.
Tüm arayüzler `abc.ABC` + `@abstractmethod` ile tanımlıdır; hiçbir kalıp lambda veya dilin hazır
yapısıyla (yerleşik Observer/Iterator vb.) karşılanmamış, çerçeve kalıbı sayılmamıştır.
Soyut arayüzlerin örneklenemediği testlerle doğrulanır.

| Kalıp (Grup) | Rol | Sınıf | Dosya |
|---|---|---|---|
| **Strategy** (Davranışsal) | Strategy | `TrainingStrategy` | `patterns/strategy.py` |
| | ConcreteStrategy | `HypertrophyStrategy`, `StrengthStrategy`, `EnduranceStrategy` | |
| | Context | `WorkoutContext` | |
| **Observer** (Davranışsal) | Subject | `WorkoutSession` | `patterns/observer.py` |
| | Observer | `SetLoggedObserver` | |
| | ConcreteObserver | `VolumeLoadTracker`, `OneRepMaxTracker`, `OverloadAdvisor` | |
| **Command** (Davranışsal) | Command | `Command` | `patterns/command.py` |
| | ConcreteCommand | `LogSetCommand`, `ReplaceExerciseCommand`, `ApplyDeloadCommand` | |
| | Receiver | `WorkoutSession`, `ProgramEditor` | |
| | Invoker | `CommandHistory` | |
| **Factory Method** (Yaratımsal) | Product | `WorkoutPlan` | `patterns/factory_method.py` |
| | ConcreteProduct | `BeginnerWorkout`, `IntermediateWorkout`, `AdvancedWorkout` | |
| | Creator | `WorkoutPlanCreator` (`create_plan` = fabrika metodu) | |
| | ConcreteCreator | `BeginnerPlanCreator`, `IntermediatePlanCreator`, `AdvancedPlanCreator` | |
| **Singleton** (Yaratımsal) | Singleton | `ConfigurationManager` (çift kontrollü kilit) | `config.py` |
| **Adapter** (Yapısal) | Target | `FitnessDataTarget`, `SupplementCatalogTarget` | `patterns/adapter.py` |
| | Adaptee | `AppleHealthService`, `StravaService`, `GarminConnectService`, `FitbitService`, `CsvActivityExport`, `ExternalSupplementAPI` | |
| | Adapter | `AppleHealthAdapter`, `StravaAdapter`, `GarminAdapter`, `FitbitAdapter`, `CsvActivityAdapter`, `SupplementAPIAdapter` | |
| | Client | `ActivityAggregator` | |
| **Composite** (Yapısal) | Component | `ProgramComponent` | `patterns/composite.py` |
| | Leaf | `ExerciseItem` | |
| | Composite | `ProgramGroup` (soyut); `WorkoutDay`, `SupersetBlock`, `TrainingProgram` | |
| | Client | `build_program_tree`, `HyperCoachEngine` | |
| **Facade** (Yapısal) | Facade | `HyperCoachFacade` | `patterns/facade.py` |
| | Subsystem | `HyperCoachEngine`, `ActivityAggregator`, `WorkoutSession`, gözlemciler, `CommandHistory`, `ProgramEditor`, `recommend_supplements` | |
| | Client | `gui.py`, `demo.py` | |
| **Decorator** (Yapısal) | Component | `PrescriptionComponent` | `patterns/decorator.py` |
| | ConcreteComponent | `BasePrescription` | |
| | Decorator | `PrescriptionDecorator` | |
| | ConcreteDecorator | `DeloadDecorator`, `InjuryRestrictionDecorator` | |

## Her kalıp hangi gerçek problemi çözüyor?

- **Strategy:** Hipertrofi (hacim odaklı), güç (yoğunluk odaklı) ve dayanıklılık (kısa dinlenmeli devre) aynı kullanıcı profilinden **farklı formüllerle** reçete üretir. Kaldırılırsa motorda hedefe göre if-elif zinciri oluşur; her yeni hedef motoru değiştirir.
- **Observer:** Set girildiği anda hacim, 1RM ve yük önerisi güncellenir. Kaldırılırsa `WorkoutSession` hesaplayıcılara sıkı bağlanır; yeni bir grafik eklemek oturumu değiştirir.
- **Command:** Yanlış girilen set veya istenmeyen egzersiz değişikliği geri alınır/yinelenir. Kaldırılırsa her işlem için ayrı ters kod gerekir ve işlem geçmişi tutulamaz.
- **Factory Method:** Seviyeye göre plan üretimi. Kaldırılırsa motor üç plan sınıfını doğrudan tanır; yeni seviye motoru değiştirir.
- **Singleton:** Fizyolojik eşikler tek kaynaktan okunur. Kaldırılırsa her modül kendi kopyasını tutar; `deload_volume_factor` gibi bir ayar yalnızca bir modüle yansır.
- **Adapter:** Apple Health, Strava, Garmin, Fitbit ve CSV farklı şema/birim kullanır (Fitbit `caloriesOut` bazal kaloriyi de içerir). Kaldırılırsa `ActivityAggregator` her kaynağın alan adlarını bilmek zorunda kalır.
- **Composite:** Program hiyerarşiktir (program → gün → süperset → egzersiz). Toplam set, süre ve haftalık hacim her düzeyde istenir. Kaldırılırsa her düzey için ayrı hesaplayıcı yazılır; araya yeni bir düzey (süperset bloğu) girince hepsi değişir.
- **Facade:** Arayüzün program üretmek, set kaydetmek ve geri almak için motor, adapter, gözlemci ve komut geçmişini doğru sırayla bağlaması gerekir. Kaldırılırsa bu bağlama kodu her istemcide tekrarlanır.
- **Decorator:** Deload, sakatlık kısıtı ve benzerleri birbirinin içine sarılır. Kaldırılırsa kombinasyon başına alt sınıf patlaması olur.

## Benzer kalıplardan ayrım

| Karıştırılabilecek | Fark |
|---|---|
| Command ↔ Strategy | Strategy "nasıl hesaplanır" algoritmasıdır; durumsuzdur, geçmişi tutulmaz. Command bir isteği parametreleriyle nesneleştirir, `undo()` taşır ve geçmişte saklanır. |
| Command ↔ Memento | Memento durumun anlık görüntüsünü saklar; Command ters işlemi tanımlar. |
| Command ↔ Observer | Observer olayı birden çok dinleyiciye yayar; Command tek bir isteği nesneleştirir. Projede birlikte çalışırlar. |
| Adapter ↔ Facade | Facade karmaşık alt sistem için yeni bir arayüz tanımlar; Adapter var olan arayüzü istemcinin beklediği `Target`'a çevirir. |
| Adapter ↔ Decorator/Proxy | Decorator ve Proxy arayüzü korur; Adapter arayüzü değiştirir. |
| Composite ↔ Decorator | Decorator tek nesneyi sarıp davranış ekler; Composite birden çok çocuğu olan ağaç kurar ve sonucu çocuklardan üretir. |
| Composite ↔ Iterator/Visitor | Iterator gezinmeyi, Visitor yeni işlem eklemeyi çözer; Composite "parça ve bütün aynı arayüzle" sorununu çözer. |
| Facade ↔ Adapter | Adapter var olan arayüzü beklenen arayüze çevirir; Facade yeni ve daha basit bir arayüz sunar, birden çok sınıfı koordine eder. |
| Facade ↔ Mediator | Mediator nesneler arası iletişimi merkezileştirir ve nesneler ondan haberdardır; alt sistem Facade'dan haberdar değildir. |
| Decorator ↔ Strategy | Decorator nesnenin çıktısını sarmalayarak değiştirir (kombine edilebilir); Strategy algoritmanın tamamını değiştirir. |

## Kalıpların motorda birleşimi (`engine.py`)

`creator_for_level` (Factory Method) → `WorkoutContext` (Strategy) → `BasePrescription` + dekoratörler
(Decorator); eşikler `ConfigurationManager`'dan (Singleton) okunur. Canlı antrenmanda `CommandHistory`
(Command) komutları çalıştırır, `WorkoutSession` (Observer) gözlemcileri günceller; dış veride
`ActivityAggregator` (Adapter) kaynakları tek aktiviteye indirger.

`HyperCoachFacade` (Facade) bu akışın tamamını tek arayüzle sunar; `Program.schedule` (Composite) planı ve reçeteyi ağaca çevirir.
