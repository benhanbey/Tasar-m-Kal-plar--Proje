"""Çalıştırılabilir demo: python -m hypercoach.demo

Tüm akış HyperCoachFacade üzerinden yürür; alt sistemlerin nasıl bağlandığını istemci bilmez.
"""
from .models import Goal, Level, Sex, UserProfile
from .patterns.adapter import (CsvActivityAdapter, CsvActivityExport, FitbitAdapter,
                               FitbitService, GarminAdapter, GarminConnectService)
from .patterns.facade import HyperCoachFacade


def main() -> None:
    user = UserProfile(age=22, weight_kg=80, height_cm=180, sex=Sex.MALE,
                       level=Level.INTERMEDIATE, goal=Goal.HYPERTROPHY, injuries=("knee",))
    app = HyperCoachFacade()

    csv_text = "date,steps,active_kcal\n2026-12-14,8000,450\n2026-12-15,11000,600\n"
    sources = [GarminAdapter(GarminConnectService()), FitbitAdapter(FitbitService()),
               CsvActivityAdapter(CsvActivityExport(csv_text))]
    program = app.create_program(user, activity_sources=sources,
                                 one_rep_maxes={"Bench Press": 100, "Barbell Row": 90})

    print(f"Plan: {program.plan.split_name} ({program.plan.days_per_week()} gün)")
    rx = program.prescription
    print(f"Reçete: {rx.sets}x{rx.reps} @ {rx.intensity}, dinlenme {rx.rest_sec} sn")
    print(f"Egzersizler: {', '.join(rx.exercises)}")
    print(f"Notlar: {rx.notes}")
    for exercise, (low, high) in program.working_loads.items():
        print(f"Çalışma yükü [{exercise}]: {low:g}-{high:g} kg")
    print(f"TDEE (sabit çarpan)={program.tdee:.0f} kcal, TDEE (ölçülen)={program.measured_tdee:.0f} kcal")

    print("Program ağacı:")
    for line in program.schedule.describe():
        print(f"  {line}")

    fast = app.create_program(user, use_supersets=True).schedule
    print(f"Süperset ile: {fast.total_sets():g} set, ~{fast.estimated_minutes():.0f} dk "
          f"(normal ~{program.schedule.estimated_minutes():.0f} dk)")
    for line in fast.children[0].describe():
        print(f"  {line}")

    for r in app.supplement_plan(user, dietary_protein_g=110):
        print(f"Takviye: {r.name} - {r.dose} - {r.timing}")

    app.start_workout(program)
    app.log_set("Bench Press", 80, 8, 7)
    app.log_set("Bench Press", 90, 5, 9)          # yanlış girildi
    print(f"İki set sonrası hacim={app.summary().volume_kg:.0f} kg")
    app.undo()
    print(f"Geri al sonrası hacim={app.summary().volume_kg:.0f} kg")
    app.replace_exercise("Pull-Up", "Lat Pulldown")
    app.apply_deload()
    print(f"Deload sonrası hacim çarpanı={app.current_prescription().volume_multiplier}")
    app.undo()
    app.redo()
    summary = app.summary()
    print(f"1RM tahmini: { {k: round(v, 1) for k, v in summary.best_one_rep_max.items()} }")
    print("Komut geçmişi:")
    for line in summary.history:
        print(f"  {line}")


if __name__ == "__main__":
    main()
