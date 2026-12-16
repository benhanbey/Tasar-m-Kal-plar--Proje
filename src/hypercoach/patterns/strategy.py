"""STRATEGY kalıbı (davranışsal): hedefe göre set–tekrar–yük hesaplama algoritması.

Problem: Hipertrofi, güç ve dayanıklılık hedefleri aynı girdiden (kullanıcı profili) farklı
formüllerle reçete üretir: hipertrofi hacim odaklı, güç yoğunluk odaklı, dayanıklılık ise
kısa dinlenmeli devre odaklıdır. Bunlar bir if-elif zincirinde tutulursa her yeni hedef
mevcut kodu değiştirmeyi gerektirir (Açık/Kapalı ilkesi ihlali). Strateji ile algoritma
çalışma zamanında değiştirilir; yeni hedef = yeni sınıf.

Roller:
  Strategy         -> TrainingStrategy (ABC)
  ConcreteStrategy -> HypertrophyStrategy, StrengthStrategy, EnduranceStrategy
  Context          -> WorkoutContext
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import Goal, Level, Prescription, UserProfile

_LEVEL_INDEX = {Level.BEGINNER: 0, Level.INTERMEDIATE: 1, Level.ADVANCED: 2}
_MASTER_AGE = 50  # bu yaştan itibaren yoğunluk üst sınırı düşürülür


def _intensity_text(band: tuple[float, float]) -> str:
    return f"%{band[0] * 100:g}-{band[1] * 100:g} 1RM"


class TrainingStrategy(ABC):
    @abstractmethod
    def calculate_sets_and_reps(self, user: UserProfile) -> Prescription:
        """Kullanıcı profiline göre hedefe özgü reçeteyi hesaplar."""


class HypertrophyStrategy(TrainingStrategy):
    """Hacim odaklı: seviye arttıkça set sayısı artar; orta yoğunluk, orta dinlenme."""

    def calculate_sets_and_reps(self, user: UserProfile) -> Prescription:
        level = _LEVEL_INDEX[user.level]
        sets = 3 + level                                  # 3 / 4 / 5
        band = (0.65, 0.75) if user.age >= _MASTER_AGE else (0.70, 0.80)
        notes = ("50 yaş ve üzeri: yoğunluk bandı düşürüldü",) if user.age >= _MASTER_AGE else ()
        return Prescription(sets=sets, reps="8-12", intensity=_intensity_text(band),
                            rest_sec=90, notes=notes, intensity_pct=band)


class StrengthStrategy(TrainingStrategy):
    """Yoğunluk odaklı: yük bandı seviyeye göre yükselir; dinlenme seviyeyle uzar."""

    _BANDS = {0: (0.80, 0.90), 1: (0.85, 0.92), 2: (0.85, 0.95)}

    def calculate_sets_and_reps(self, user: UserProfile) -> Prescription:
        level = _LEVEL_INDEX[user.level]
        low, high = self._BANDS[level]
        notes: tuple[str, ...] = ()
        if user.age >= _MASTER_AGE:
            high = min(high, 0.90)
            notes = ("50 yaş ve üzeri: üst yoğunluk %90 ile sınırlandı",)
        band = (low, high)
        return Prescription(sets=3 + level, reps="3-5", intensity=_intensity_text(band),
                            rest_sec=150 + 30 * level,    # 150 / 180 / 210 sn
                            notes=notes, intensity_pct=band)


class EnduranceStrategy(TrainingStrategy):
    """Dayanıklılık odaklı: düşük yük, yüksek tekrar; form kazandıkça dinlenme kısalır."""

    def calculate_sets_and_reps(self, user: UserProfile) -> Prescription:
        level = _LEVEL_INDEX[user.level]
        reps = "12-15" if level == 0 else "15-20"
        band = (0.50, 0.65)
        return Prescription(sets=2 if level == 0 else 3, reps=reps,
                            intensity=_intensity_text(band),
                            rest_sec=45 - 5 * level,      # 45 / 40 / 35 sn
                            notes=("Devre (circuit) formatı önerilir",), intensity_pct=band)


class WorkoutContext:
    def __init__(self, strategy: TrainingStrategy) -> None:
        self._strategy = strategy

    def set_strategy(self, strategy: TrainingStrategy) -> None:
        self._strategy = strategy

    def execute_plan(self, user: UserProfile) -> Prescription:
        return self._strategy.calculate_sets_and_reps(user)


_STRATEGY_BY_GOAL: dict[Goal, type[TrainingStrategy]] = {
    Goal.HYPERTROPHY: HypertrophyStrategy,
    Goal.STRENGTH: StrengthStrategy,
    Goal.ENDURANCE: EnduranceStrategy,
}


def strategy_for_goal(goal: Goal) -> TrainingStrategy:
    return _STRATEGY_BY_GOAL[goal]()
