"""Arayüzün pencereden bağımsız bölümü: form metinlerini doğrular ve sonuçları satırlara çevirir.

Pencere kodu (gui.py) yalnızca çizim yapar; buradaki işlevler pencere açılmadan test edilir.
"""
from __future__ import annotations

from math import ceil
from typing import Iterable, Mapping

from .engine import Program
from .models import Goal, Level, SetLog, Sex, UserProfile
from .patterns.composite import SupersetBlock
from .progression import needs_deload, next_load_factor, next_load_kg

SEXES = {"Erkek": Sex.MALE, "Kadın": Sex.FEMALE}
LEVELS = {"Başlangıç": Level.BEGINNER, "Orta": Level.INTERMEDIATE, "İleri": Level.ADVANCED}
GOALS = {"Kas kütlesi (hipertrofi)": Goal.HYPERTROPHY, "Güç": Goal.STRENGTH,
         "Dayanıklılık": Goal.ENDURANCE}
ACTIVITIES = {"Az hareketli": 1.2, "Hafif hareketli": 1.375, "Orta hareketli": 1.55,
              "Çok hareketli": 1.725}
INJURIES = {"Diz": "knee", "Omuz": "shoulder", "Bel": "lower_back"}


def parse_number(text: str, label: str, low: float, high: float) -> float:
    """Virgüllü ya da noktalı sayıyı okur; aralık dışını anlaşılır bir iletiyle reddeder."""
    try:
        value = float(text.strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"{label} alanına bir sayı gir.") from None
    if not low <= value <= high:
        raise ValueError(f"{label} {low:g} ile {high:g} arasında olmalıdır.")
    return value


def _whole(text: str, label: str, low: int, high: int) -> int:
    value = parse_number(text, label, low, high)
    if value != int(value):
        raise ValueError(f"{label} tam sayı olmalıdır.")
    return int(value)


def _choice(options: Mapping, text: str, label: str):
    if text not in options:
        raise ValueError(f"{label} seç.")
    return options[text]


def build_profile(age: str, weight: str, height: str, sex: str, level: str, goal: str,
                  activity: str, injuries: Iterable[str] = ()) -> UserProfile:
    return UserProfile(
        age=_whole(age, "Yaş", 18, 100),  # öneriler yetişkinler içindir
        weight_kg=parse_number(weight, "Kilo", 30, 300),
        height_cm=parse_number(height, "Boy (cm)", 120, 230),
        sex=_choice(SEXES, sex, "Cinsiyet"),
        level=_choice(LEVELS, level, "Seviye"),
        goal=_choice(GOALS, goal, "Hedef"),
        activity_factor=_choice(ACTIVITIES, activity, "Günlük hareket"),
        injuries=tuple(_choice(INJURIES, i, "Sakatlık") for i in injuries),
    )


def build_set(exercise: str, weight: str, reps: str, rpe: str) -> SetLog:
    if not exercise:
        raise ValueError("Egzersiz seç.")
    return SetLog(exercise, parse_number(weight, "Ağırlık", 0, 600),
                  _whole(reps, "Tekrar", 1, 30), parse_number(rpe, "RPE", 1, 10))


def program_rows(program: Program) -> list[tuple[str, str, str, str, str]]:
    """(gün, egzersiz, set, tekrar, dinlenme) satırları; gün adı yalnızca ilk satırda yazılır.

    Süpersette dinlenme tur sonunda verildiği için yalnızca çiftin son egzersizinde gösterilir.
    """
    p = program.prescription
    rows = []
    for day in program.schedule.children:  # type: ignore[union-attr]
        title = day.name
        for child in day.children:
            names = child.exercise_names()
            label = " (süperset)" if isinstance(child, SupersetBlock) else ""
            for exercise in names:
                rest = f"{p.rest_sec} sn" if exercise == names[-1] else "Ara verme"
                rows.append((title, exercise + label, f"{p.effective_sets:g}", p.reps, rest))
                title = ""
    return rows


def next_set_advice(log: SetLog) -> str:
    if needs_deload(log):
        return (f"{log.exercise}: Set çok zorlayıcıydı (RPE 10). Ağırlığı artırma, "
                "hafif bir hafta (deload) düşün.")
    if next_load_factor(log) > 1:
        pct = f"{(next_load_factor(log) - 1) * 100:.3g}".replace(".", ",")
        load = f"{next_load_kg(log):g}".replace(".", ",")
        return f"{log.exercise}: Set hafif kaldı. Sonraki antrenmanda {load} kg dene (+%{pct})."
    return f"{log.exercise}: Yük uygun. Sonraki antrenmanda {log.weight_kg:g} kg ile devam et."


def daily_targets(program: Program) -> dict[str, dict[str, int]]:
    """Gün -> egzersiz -> tamamlanacak set; kesirli set (deload) yukarı yuvarlanır."""
    return {day.name: {name: ceil(sets) for name, sets in day.sets_by_exercise().items()}
            for day in program.schedule.children  # type: ignore[union-attr]
            if day.exercise_names()}
