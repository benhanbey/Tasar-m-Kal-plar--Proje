"""Çalıştırılabilir demo: python -m hypercoach.demo"""
from .engine import HyperCoachEngine
from .models import Goal, Level, SetLog, Sex, UserProfile
from .patterns.adapter import (ActivityAggregator, AppleHealthAdapter, AppleHealthService,
                               CsvActivityAdapter, CsvActivityExport, FitbitAdapter,
                               FitbitService, GarminAdapter, GarminConnectService,
                               StravaAdapter, StravaService)
from .patterns.command import (ApplyDeloadCommand, CommandHistory, LogSetCommand,
                               ProgramEditor, ReplaceExerciseCommand)
from .patterns.observer import (OneRepMaxTracker, OverloadAdvisor, VolumeLoadTracker,
                                WorkoutSession)
from .supplements import recommend_supplements


def main() -> None:
    user = UserProfile(age=22, weight_kg=80, height_cm=180, sex=Sex.MALE,
                       level=Level.INTERMEDIATE, goal=Goal.HYPERTROPHY, injuries=("knee",))
    program = HyperCoachEngine().generate_program(
        user, one_rep_maxes={"Bench Press": 100, "Barbell Row": 90})
    print(f"Plan: {program.plan.split_name} ({program.plan.days_per_week()} gün)")
    print(f"Reçete: {program.prescription.sets}x{program.prescription.reps} @ {program.prescription.intensity}")
    print(f"Egzersizler: {', '.join(program.prescription.exercises)}")
    print(f"Notlar: {program.prescription.notes}")
    for exercise, (low, high) in program.working_loads.items():
        print(f"Çalışma yükü [{exercise}]: {low:g}-{high:g} kg")
    print(f"BMR={program.bmr:.0f} kcal, TDEE={program.tdee:.0f} kcal")

    acts = ActivityAggregator([AppleHealthAdapter(AppleHealthService()),
                               StravaAdapter(StravaService())]).collect()
    for a in acts:
        print(f"Aktivite [{a.source}]: {a.daily_steps} adım, {a.burned_calories} kcal")

    session, vol, orm, adv = WorkoutSession(), VolumeLoadTracker(), OneRepMaxTracker(), OverloadAdvisor()
    for o in (vol, orm, adv):
        session.attach(o)
    session.log_set(SetLog("Bench Press", 80, 8, 6))
    session.log_set(SetLog("Bench Press", 80, 8, 7))
    print(f"Hacim={vol.total:.0f} kg, 1RM~{orm.best['Bench Press']:.1f} kg, "
          f"sonraki yük çarpanı={adv.factors['Bench Press']}")

    for r in recommend_supplements(user, dietary_protein_g=110):
        print(f"Takviye: {r.name} - {r.dose} - {r.timing}")

    # --- Adapter genişletmesi: Garmin, Fitbit, CSV -> tek aktivite -> ölçülen TDEE ---
    csv_text = "date,steps,active_kcal\n2026-12-14,8000,450\n2026-12-15,11000,600\n"
    agg = ActivityAggregator([GarminAdapter(GarminConnectService()),
                              FitbitAdapter(FitbitService()),
                              CsvActivityAdapter(CsvActivityExport(csv_text))])
    merged = agg.consolidate()
    measured = HyperCoachEngine().generate_program(user, activity=merged)
    print(f"Birleşik aktivite [{merged.source}]: {merged.daily_steps} adım, {merged.burned_calories} aktif kcal")
    print(f"TDEE (sabit çarpan)={measured.tdee:.0f} kcal, TDEE (ölçülen)={measured.measured_tdee:.0f} kcal")

    # --- Command kalıbı: geri al / yinele ---
    session, vol = WorkoutSession(), VolumeLoadTracker()
    session.attach(vol)
    editor, history = ProgramEditor(program.prescription), CommandHistory()
    history.execute(LogSetCommand(session, SetLog("Bench Press", 80, 8, 7)))
    history.execute(LogSetCommand(session, SetLog("Bench Press", 90, 5, 9)))   # yanlış girildi
    print(f"İki set sonrası hacim={vol.total:.0f} kg")
    history.undo()
    print(f"Geri al sonrası hacim={vol.total:.0f} kg")
    history.execute(ReplaceExerciseCommand(editor, "Pull-Up", "Lat Pulldown"))
    history.execute(ApplyDeloadCommand(editor))
    print(f"Deload sonrası hacim çarpanı={editor.prescription.volume_multiplier}")
    history.undo()
    history.redo()
    print("Komut geçmişi:")
    for line in history.log:
        print(f"  {line}")


if __name__ == "__main__":
    main()
