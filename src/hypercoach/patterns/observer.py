"""OBSERVER kalibi (davranissal): canli antrenman takibinde anlik guncelleme.

Problem (FR-05, UI 7.2/3): Kullanici bir set girdigi anda hacim, tahmini 1RM ve
ilerleme grafikleri guncellenmelidir. Oturum sinifi bu hesaplayicilari dogrudan
cagirirsa onlara siki baglanir. Observer ile yeni bir izleyici eklemek oturum kodunu
degistirmez. (Python'da hazir Observer yoktur; kalip bu projede yazilmistir.)

Roller:
  Subject          -> WorkoutSession (attach/detach/notify)
  Observer         -> SetLoggedObserver (ABC)
  ConcreteObserver -> VolumeLoadTracker, OneRepMaxTracker, OverloadAdvisor
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import SetLog
from ..physiology import one_rep_max_brzycki
from ..progression import next_load_factor


class SetLoggedObserver(ABC):
    @abstractmethod
    def update(self, set_log: SetLog) -> None: ...

    def on_set_removed(self, set_log: SetLog) -> None:
        """Set geri alindiginda cagrilir (Command.undo). Varsayilan: bir sey yapma."""


class WorkoutSession:
    """Subject."""

    def __init__(self) -> None:
        self._observers: list[SetLoggedObserver] = []
        self.sets: list[SetLog] = []

    def attach(self, observer: SetLoggedObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: SetLoggedObserver) -> None:
        self._observers.remove(observer)

    def log_set(self, set_log: SetLog) -> None:
        self.sets.append(set_log)
        for obs in list(self._observers):
            obs.update(set_log)

    def remove_set(self, set_log: SetLog) -> None:
        """Verilen setin en son kaydini siler ve gozlemcileri bilgilendirir."""
        for i in range(len(self.sets) - 1, -1, -1):
            if self.sets[i] == set_log:
                del self.sets[i]
                break
        else:
            raise ValueError("Silinecek set oturumda bulunamadi.")
        for obs in list(self._observers):
            obs.on_set_removed(set_log)


class VolumeLoadTracker(SetLoggedObserver):
    def __init__(self) -> None:
        self.total = 0.0

    def update(self, set_log: SetLog) -> None:
        self.total += set_log.reps * set_log.weight_kg

    def on_set_removed(self, set_log: SetLog) -> None:
        self.total = max(0.0, self.total - set_log.reps * set_log.weight_kg)


def _remove_last(items: list[SetLog], set_log: SetLog) -> None:
    for i in range(len(items) - 1, -1, -1):
        if items[i] == set_log:
            del items[i]
            return


class OneRepMaxTracker(SetLoggedObserver):
    def __init__(self) -> None:
        self._sets: dict[str, list[SetLog]] = {}

    def update(self, set_log: SetLog) -> None:
        if set_log.reps > 30:
            return
        self._sets.setdefault(set_log.exercise, []).append(set_log)

    def on_set_removed(self, set_log: SetLog) -> None:
        if set_log.exercise in self._sets:
            _remove_last(self._sets[set_log.exercise], set_log)

    @property
    def best(self) -> dict[str, float]:
        return {ex: max(one_rep_max_brzycki(s.weight_kg, s.reps) for s in sets)
                for ex, sets in self._sets.items() if sets}


class OverloadAdvisor(SetLoggedObserver):
    """Her egzersiz icin son sete gore bir sonraki hafta yuk katsayisini tutar."""

    def __init__(self) -> None:
        self._sets: dict[str, list[SetLog]] = {}

    def update(self, set_log: SetLog) -> None:
        self._sets.setdefault(set_log.exercise, []).append(set_log)

    def on_set_removed(self, set_log: SetLog) -> None:
        if set_log.exercise in self._sets:
            _remove_last(self._sets[set_log.exercise], set_log)

    @property
    def factors(self) -> dict[str, float]:
        return {ex: next_load_factor(sets[-1]) for ex, sets in self._sets.items() if sets}
