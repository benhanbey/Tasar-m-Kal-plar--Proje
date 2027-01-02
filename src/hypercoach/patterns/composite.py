"""COMPOSITE kalıbı (yapısal): antrenman programını ağaç olarak modelleme.

Problem: Bir program hiyerarşiktir: program → gün → (süperset bloğu →) egzersiz. Toplam set,
tahmini süre ve egzersiz başına haftalık hacim her düzeyde istenir ("bu gün kaç dakika?",
"hafta toplamı?"). Her düzey için ayrı hesaplama kodu yazılırsa yapı değiştiğinde (ör. araya
süperset bloğu girince) tüm hesaplayıcılar bozulur. Composite ile yaprak (egzersiz) ve kap
(gün, program, blok) aynı ProgramComponent arayüzüyle kullanılır; hesaplama özyinelemelidir.

Roller:
  Component -> ProgramComponent (ABC)
  Leaf      -> ExerciseItem
  Composite -> ProgramGroup (ABC); WorkoutDay, SupersetBlock, TrainingProgram
  Client    -> build_program_tree, HyperCoachEngine, demo

Güvenli tasarım tercih edilmiştir: add/remove yalnızca Composite'te tanımlıdır (yaprağa
çocuk eklenemez; bu hata derleme yerine tür düzeyinde engellenir).
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..config import ConfigurationManager
from ..models import Prescription
from .factory_method import WorkoutPlan

# Aynı gün içinde süperset yapılabilecek, birbirinin ana kasını yormayan çiftler
SUPERSET_PAIRS: tuple[tuple[str, str], ...] = (
    ("Bench Press", "Barbell Row"),
    ("Overhead Press", "Pull-Up"),
    ("Leg Press", "Calf Raise"),
)


class ProgramComponent(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def total_sets(self) -> float:
        """Bu düğümün altındaki toplam set sayısı."""

    @abstractmethod
    def estimated_minutes(self) -> float:
        """Çalışma + dinlenme süresine göre tahmini süre (dakika)."""

    @abstractmethod
    def sets_by_exercise(self) -> dict[str, float]:
        """Egzersiz adı → bu düğümün altındaki toplam set (haftalık hacim analizi)."""

    @abstractmethod
    def describe(self, level: int = 0) -> list[str]:
        """Ağacı girintili satırlar olarak döndürür."""

    def exercise_names(self) -> list[str]:
        return list(self.sets_by_exercise())


class ExerciseItem(ProgramComponent):
    """Leaf: tek bir egzersiz kalemi."""

    def __init__(self, name: str, sets: float, reps: str, rest_sec: int) -> None:
        if sets <= 0 or rest_sec < 0:
            raise ValueError("Set sayısı pozitif, dinlenme negatif olmayan olmalıdır.")
        self._name = name
        self.sets = sets
        self.reps = reps
        self.rest_sec = rest_sec

    @property
    def name(self) -> str:
        return self._name

    @property
    def work_seconds(self) -> int:
        return ConfigurationManager().get("set_work_seconds")

    def total_sets(self) -> float:
        return self.sets

    def estimated_minutes(self) -> float:
        return self.sets * (self.work_seconds + self.rest_sec) / 60

    def sets_by_exercise(self) -> dict[str, float]:
        return {self._name: self.sets}

    def describe(self, level: int = 0) -> list[str]:
        return [f"{'  ' * level}- {self._name}: {self.sets:g} x {self.reps}, {self.rest_sec} sn dinlenme"]


class ProgramGroup(ProgramComponent, ABC):
    """Composite: çocuk bileşenleri tutar; hesapları çocuklara devreder."""

    def __init__(self, name: str) -> None:
        self._name = name
        self._children: list[ProgramComponent] = []

    @property
    def name(self) -> str:
        return self._name

    @property
    def children(self) -> tuple[ProgramComponent, ...]:
        return tuple(self._children)

    def add(self, child: ProgramComponent) -> None:
        if child is self or (isinstance(child, ProgramGroup) and child._contains(self)):
            raise ValueError("Bir grup kendi içine eklenemez (döngü).")
        self._children.append(child)

    def remove(self, child: ProgramComponent) -> None:
        self._children.remove(child)

    def _contains(self, other: ProgramComponent) -> bool:
        return any(c is other or (isinstance(c, ProgramGroup) and c._contains(other))
                   for c in self._children)

    def total_sets(self) -> float:
        return sum(c.total_sets() for c in self._children)

    def estimated_minutes(self) -> float:
        return sum(c.estimated_minutes() for c in self._children)

    def sets_by_exercise(self) -> dict[str, float]:
        merged: dict[str, float] = {}
        for child in self._children:
            for exercise, sets in child.sets_by_exercise().items():
                merged[exercise] = merged.get(exercise, 0.0) + sets
        return merged

    @property
    @abstractmethod
    def kind(self) -> str: ...

    def describe(self, level: int = 0) -> list[str]:
        header = (f"{'  ' * level}{self.kind}: {self._name} "
                  f"({self.total_sets():g} set, ~{self.estimated_minutes():.0f} dk)")
        lines = [header]
        for child in self._children:
            lines.extend(child.describe(level + 1))
        return lines


class WorkoutDay(ProgramGroup):
    kind = "Gün"


class TrainingProgram(ProgramGroup):
    kind = "Program"


class SupersetBlock(ProgramGroup):
    """Art arda yapılan egzersizler: dinlenme her turun sonunda bir kez tutulur."""

    kind = "Süperset"

    def add(self, child: ProgramComponent) -> None:
        if not isinstance(child, ExerciseItem):
            raise TypeError("Süperset bloğuna yalnızca egzersiz eklenebilir.")
        super().add(child)

    def estimated_minutes(self) -> float:
        items = [c for c in self._children if isinstance(c, ExerciseItem)]
        if not items:
            return 0.0
        rounds = max(i.sets for i in items)
        work = sum(i.work_seconds for i in items)
        rest = max(i.rest_sec for i in items)
        return rounds * (work + rest) / 60


def _superset_partner(exercise: str, available: list[str]) -> str | None:
    for pair in SUPERSET_PAIRS:
        if exercise in pair:
            partner = pair[1] if exercise == pair[0] else pair[0]
            return partner if partner in available else None
    return None


def build_program_tree(plan: WorkoutPlan, prescription: Prescription,
                       name: str = "Haftalık Program", use_supersets: bool = False) -> TrainingProgram:
    """Planı ve reçeteyi ağaca çevirir; reçetede olmayan (ör. sakatlık nedeniyle çıkarılan) egzersizler atlanır.

    use_supersets verilirse uygun çiftler SupersetBlock altında toplanır: set sayısı aynı kalır, süre kısalır.
    """
    def item(exercise: str) -> ExerciseItem:
        return ExerciseItem(exercise, prescription.effective_sets, prescription.reps, prescription.rest_sec)

    allowed = set(prescription.exercises)
    program = TrainingProgram(name)
    for day, exercises in plan.weekly_schedule().items():
        workout_day = WorkoutDay(day)
        remaining = [e for e in exercises if e in allowed]
        while remaining:
            exercise = remaining.pop(0)
            partner = _superset_partner(exercise, remaining) if use_supersets else None
            if partner is None:
                workout_day.add(item(exercise))
                continue
            remaining.remove(partner)
            block = SupersetBlock(f"{exercise} + {partner}")
            block.add(item(exercise))
            block.add(item(partner))
            workout_day.add(block)
        if workout_day.children:
            program.add(workout_day)
    return program
