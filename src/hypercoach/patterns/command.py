"""COMMAND kalıbı (davranışsal): antrenman düzenlemelerinde geri al / yinele.

Problem: Kullanıcı canlı antrenmanda yanlış set girebilir, programdaki bir egzersizi
değiştirip pişman olabilir veya deload'u açıp kapatmak isteyebilir. Bu işlemler doğrudan
metot çağrısı olarak yapılırsa "geri al" için her yerde özel kod gerekir. Command kalıbı her
isteği, kendi geri alma bilgisini taşıyan bir nesneye çevirir; Invoker (CommandHistory) hangi
komutun ne yaptığını bilmeden geçmişi yönetir.

Roller:
  Command          -> Command (ABC)
  ConcreteCommand  -> LogSetCommand, ReplaceExerciseCommand, ApplyDeloadCommand
  Receiver         -> WorkoutSession (observer.py), ProgramEditor
  Invoker          -> CommandHistory
  Client           -> demo.py / testler (komutlari oluşturup Invoker'a verir)
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import replace

from ..models import Prescription, SetLog
from .decorator import BasePrescription, DeloadDecorator
from .observer import WorkoutSession


class Command(ABC):
    @property
    @abstractmethod
    def description(self) -> str: ...

    @abstractmethod
    def execute(self) -> None: ...

    @abstractmethod
    def undo(self) -> None: ...


class ProgramEditor:
    """Receiver: kullanıcının programdaki reçetesini tutar ve değiştirir."""

    def __init__(self, prescription: Prescription) -> None:
        self.prescription = prescription


class LogSetCommand(Command):
    def __init__(self, session: WorkoutSession, set_log: SetLog) -> None:
        self._session = session
        self._set_log = set_log

    @property
    def description(self) -> str:
        s = self._set_log
        return f"Set ekle: {s.exercise} {s.weight_kg:g}kg x{s.reps} RPE{s.rpe:g}"

    def execute(self) -> None:
        self._session.log_set(self._set_log)

    def undo(self) -> None:
        self._session.remove_set(self._set_log)


class ReplaceExerciseCommand(Command):
    def __init__(self, editor: ProgramEditor, old: str, new: str) -> None:
        self._editor = editor
        self._old = old
        self._new = new
        self._index = -1

    @property
    def description(self) -> str:
        return f"Egzersiz değiştir: {self._old} -> {self._new}"

    def execute(self) -> None:
        exercises = list(self._editor.prescription.exercises)
        if self._old not in exercises:
            raise ValueError(f"Programda '{self._old}' egzersizi yok.")
        self._index = exercises.index(self._old)
        exercises[self._index] = self._new
        self._set(exercises)

    def undo(self) -> None:
        exercises = list(self._editor.prescription.exercises)
        exercises[self._index] = self._old
        self._set(exercises)

    def _set(self, exercises: list[str]) -> None:
        self._editor.prescription = replace(self._editor.prescription, exercises=tuple(exercises))


class ApplyDeloadCommand(Command):
    """Reçeteyi DeloadDecorator ile sarar; undo önceki reçeteyi geri yükler."""

    def __init__(self, editor: ProgramEditor) -> None:
        self._editor = editor
        self._previous: Prescription | None = None

    @property
    def description(self) -> str:
        return "Deload uygula (hacim düşür)"

    def execute(self) -> None:
        self._previous = self._editor.prescription
        self._editor.prescription = DeloadDecorator(BasePrescription(self._previous)).get_prescription()

    def undo(self) -> None:
        assert self._previous is not None
        self._editor.prescription = self._previous


class CommandHistory:
    """Invoker: komutlari çalıştırır, geri al / yinele yığınlarını yönetir."""

    def __init__(self, max_size: int = 100) -> None:
        if max_size < 1:
            raise ValueError("max_size en az 1 olmalıdır.")
        self._max = max_size
        self._undo: list[Command] = []
        self._redo: list[Command] = []
        self.log: list[str] = []

    def execute(self, command: Command) -> None:
        command.execute()
        self._undo.append(command)
        self._redo.clear()                 # yeni işlem yinele geçmişini geçersiz kılar
        if len(self._undo) > self._max:
            self._undo.pop(0)
        self.log.append(f"EXEC {command.description}")

    def undo(self) -> bool:
        if not self._undo:
            return False
        command = self._undo.pop()
        command.undo()
        self._redo.append(command)
        self.log.append(f"UNDO {command.description}")
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        command = self._redo.pop()
        command.execute()
        self._undo.append(command)
        self.log.append(f"REDO {command.description}")
        return True

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)
