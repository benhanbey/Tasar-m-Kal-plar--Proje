"""FACADE kalıbı (yapısal): HyperCoach için tek ve basit giriş noktası.

Problem: Bir arayüzün (CLI, web, mobil) program üretmesi, set kaydetmesi ve geri alması için
motor, ActivityAggregator, WorkoutSession, üç gözlemci, CommandHistory, ProgramEditor ve
takviye motorunu doğru sırayla kurup bağlaması gerekir. Bu bağlama kodu her istemcide
tekrarlanır ve alt sistem değiştiğinde hepsi bozulur. Facade, bu karmaşık alt sistem
için küçük bir arayüz sunar; alt sistem sınıfları yine doğrudan kullanılabilir kalır.

Roller:
  Facade     -> HyperCoachFacade
  Subsystem  -> HyperCoachEngine, ActivityAggregator, WorkoutSession, VolumeLoadTracker,
                OneRepMaxTracker, OverloadAdvisor, CommandHistory, ProgramEditor,
                recommend_supplements
  Client     -> gui.py, demo.py (ve ileride web arayüzü)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

from ..engine import HyperCoachEngine, Program
from ..models import Prescription, SetLog, SupplementRecommendation, UserProfile
from ..supplements import recommend_supplements
from .adapter import ActivityAggregator, FitnessDataTarget
from .command import (ApplyDeloadCommand, CommandHistory, LogSetCommand, ProgramEditor,
                      ReplaceExerciseCommand)
from .observer import OneRepMaxTracker, OverloadAdvisor, VolumeLoadTracker, WorkoutSession


@dataclass(frozen=True)
class SessionSummary:
    sets_logged: int
    volume_kg: float
    best_one_rep_max: dict[str, float]
    next_load_factors: dict[str, float]
    history: tuple[str, ...]


class HyperCoachFacade:
    def __init__(self, engine: Optional[HyperCoachEngine] = None) -> None:
        self._engine = engine or HyperCoachEngine()
        self._session: Optional[WorkoutSession] = None
        self._history: Optional[CommandHistory] = None
        self._editor: Optional[ProgramEditor] = None
        self._volume = VolumeLoadTracker()
        self._one_rm = OneRepMaxTracker()
        self._advisor = OverloadAdvisor()

    # ---- program üretimi ----
    def create_program(self, user: UserProfile, *, deload: bool = False,
                       activity_sources: Sequence[FitnessDataTarget] = (),
                       one_rep_maxes: Optional[Mapping[str, float]] = None,
                       use_supersets: bool = False) -> Program:
        """Plan, reçete, program ağacı ve (kaynak verildiyse) ölçülen TDEE'yi tek çağrıda üretir."""
        activity = ActivityAggregator(list(activity_sources)).consolidate() if activity_sources else None
        return self._engine.generate_program(user, deload=deload, activity=activity,
                                             one_rep_maxes=one_rep_maxes, use_supersets=use_supersets)

    def supplement_plan(self, user: UserProfile, dietary_protein_g: float,
                        training_time: str = "18:00") -> list[SupplementRecommendation]:
        return recommend_supplements(user, dietary_protein_g, training_time)

    # ---- canlı antrenman ----
    def start_workout(self, program: Program) -> None:
        """Yeni oturum açar; gözlemcileri ve komut geçmişini bağlar."""
        self._volume, self._one_rm, self._advisor = VolumeLoadTracker(), OneRepMaxTracker(), OverloadAdvisor()
        self._session = WorkoutSession()
        for observer in (self._volume, self._one_rm, self._advisor):
            self._session.attach(observer)
        self._history = CommandHistory()
        self._editor = ProgramEditor(program.prescription)

    def log_set(self, exercise: str, weight_kg: float, reps: int, rpe: float) -> None:
        session, history = self._require()
        history.execute(LogSetCommand(session, SetLog(exercise, weight_kg, reps, rpe)))

    def replace_exercise(self, old: str, new: str) -> None:
        _, history = self._require()
        history.execute(ReplaceExerciseCommand(self._editor, old, new))  # type: ignore[arg-type]

    def apply_deload(self) -> None:
        _, history = self._require()
        history.execute(ApplyDeloadCommand(self._editor))  # type: ignore[arg-type]

    def undo(self) -> bool:
        return self._require()[1].undo()

    def redo(self) -> bool:
        return self._require()[1].redo()

    def current_prescription(self) -> Prescription:
        self._require()
        return self._editor.prescription  # type: ignore[union-attr]

    def summary(self) -> SessionSummary:
        session, history = self._require()
        return SessionSummary(len(session.sets), self._volume.total, self._one_rm.best,
                              self._advisor.factors, tuple(history.log))

    def _require(self) -> tuple[WorkoutSession, CommandHistory]:
        if self._session is None or self._history is None:
            raise RuntimeError("Önce start_workout() çağrılmalıdır.")
        return self._session, self._history
