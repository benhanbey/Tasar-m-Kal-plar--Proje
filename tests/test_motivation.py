"""Motivasyon iletileri ve günlük ilerleme."""
import pytest

from hypercoach.models import Goal, SetLog
from hypercoach.motivation import GOAL_MESSAGES, completed_sets, workout_message

HEDEF = {"Squat": 2, "Bench Press": 2}


def setler(*exercises, rpe=8):
    return [SetLog(e, 60, 8, rpe) for e in exercises]


def test_her_hedefin_iletisi_var():
    assert set(GOAL_MESSAGES) == set(Goal)


def test_hedefi_asan_set_baska_egzersiz_yerine_sayilmaz():
    assert completed_sets(setler("Squat", "Squat", "Squat", "Pull-Up"), HEDEF) == 2


@pytest.mark.parametrize("logs, done, new_best, beklenen", [
    ([], 0, False, "ilk set"),
    (setler("Squat"), 1, False, "Güzel set"),
    (setler("Squat"), 1, True, "en iyi"),
    (setler("Squat", "Squat"), 2, False, "Yarısı bitti"),
    (setler("Squat", rpe=10), 1, True, "Dinlenmek"),   # zorlanan kullanıcı yüklenmeye itilmez
    (setler("Squat", "Squat", "Bench Press", "Bench Press"), 4, False, "tamam"),
])
def test_ileti_duruma_gore_degisir(logs, done, new_best, beklenen):
    assert beklenen in workout_message(logs, done, 4, new_best)
