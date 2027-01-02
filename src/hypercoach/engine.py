"""Uygulama servisi: kalıpları bir araya getirip FR-02'yi (dinamik antrenman motoru) karşılar.

Bu modül yalnızca orkestrasyon yapar; sayılan tasarım kalıpları patterns/ ve config.py içindedir.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Mapping, Optional

from .models import NormalizedActivity, Prescription, UserProfile
from .patterns.composite import TrainingProgram, build_program_tree
from .patterns.decorator import (BasePrescription, DeloadDecorator,
                                 InjuryRestrictionDecorator, PrescriptionComponent)
from .patterns.factory_method import WorkoutPlan, creator_for_level
from .patterns.strategy import WorkoutContext, strategy_for_goal
from .physiology import bmr_mifflin_st_jeor, measured_tdee, tdee


@dataclass(frozen=True)
class Program:
    plan: WorkoutPlan
    prescription: Prescription
    bmr: float
    tdee: float
    measured_tdee: Optional[float] = None  # cihaz verisi verildiyse BMR + aktif kalori
    working_loads: Optional[dict[str, tuple[float, float]]] = None  # egzersiz -> (alt, üst) kg
    schedule: Optional[TrainingProgram] = None  # Composite: program → gün → (süperset) → egzersiz ağacı


class HyperCoachEngine:
    def generate_program(self, user: UserProfile, deload: bool = False,
                         activity: Optional[NormalizedActivity] = None,
                         one_rep_maxes: Optional[Mapping[str, float]] = None,
                         use_supersets: bool = False) -> Program:
        plan = creator_for_level(user.level).create_plan()                  # Factory Method
        base = WorkoutContext(strategy_for_goal(user.goal)).execute_plan(user)  # Strategy
        base = replace(base, exercises=plan.all_exercises())

        component: PrescriptionComponent = BasePrescription(base)           # Decorator
        if user.injuries:
            component = InjuryRestrictionDecorator(component, user.injuries)
        if deload:
            component = DeloadDecorator(component)

        bmr = bmr_mifflin_st_jeor(user.weight_kg, user.height_cm, user.age, user.sex)
        measured = measured_tdee(bmr, activity.burned_calories) if activity else None
        prescription = component.get_prescription()
        loads = None
        if one_rep_maxes:
            loads = {e: prescription.working_load_kg(one_rep_maxes[e])
                     for e in prescription.exercises if e in one_rep_maxes}
        schedule = build_program_tree(plan, prescription, use_supersets=use_supersets)  # Composite
        return Program(plan, prescription, bmr, tdee(bmr, user.activity_factor), measured, loads, schedule)
