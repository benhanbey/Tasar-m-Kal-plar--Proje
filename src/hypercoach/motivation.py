"""Arayüzdeki motivasyon iletileri ve günlük ilerleme hesabı (pencereden bağımsız)."""
from __future__ import annotations

from typing import Iterable, Mapping

from .models import Goal, SetLog
from .progression import needs_deload

WELCOME = "Disiplin, hedeflerine giden en kısa yoldur."
GOAL_MESSAGES = {
    Goal.HYPERTROPHY: "Her tekrar bir tuğla. Bugün bir tane daha koy.",
    Goal.STRENGTH: "Güç bir günde gelmez, her gün biraz gelir.",
    Goal.ENDURANCE: "Nefesin açılır, sınırın uzaklaşır. Devam et.",
}
SET_MESSAGES = ("Güzel set!", "Harika gidiyorsun!", "Ritmi yakaladın!", "Bir adım daha yaklaştın!")


def completed_sets(logs: Iterable[SetLog], targets: Mapping[str, int]) -> int:
    """Günün hedefinden tamamlanan set sayısı; hedefi aşan setler başka egzersizin yerine sayılmaz."""
    counts = dict.fromkeys(targets, 0)
    for log in logs:
        if log.exercise in counts:
            counts[log.exercise] = min(counts[log.exercise] + 1, targets[log.exercise])
    return sum(counts.values())


def workout_message(logs: list[SetLog], done: int, target: int, new_best: bool = False) -> str:
    """Son sete ve günün ilerlemesine göre ileti; zorlanan kullanıcıyı daha fazla yüklenmeye itmez."""
    if not logs:
        return "Hazırsan ilk setle başlayalım!"
    if done >= target:
        return "Bugünkü antrenman tamam! Emeğine sağlık."
    if needs_deload(logs[-1]):
        return "Elinden geleni verdin. Dinlenmek de antrenmanın parçası."
    if new_best:
        return "Bu antrenmandaki en iyi setin! Tebrikler."
    if done * 2 >= target > (done - 1) * 2:
        return "Yarısı bitti, aynı kararlılıkla devam!"
    return SET_MESSAGES[(len(logs) - 1) % len(SET_MESSAGES)]
