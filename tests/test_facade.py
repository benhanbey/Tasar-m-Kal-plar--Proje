import pytest

from hypercoach.models import Goal, Level, Sex, UserProfile
from hypercoach.patterns.adapter import (AppleHealthAdapter, AppleHealthService,
                                         GarminAdapter, GarminConnectService)
from hypercoach.patterns.facade import HyperCoachFacade, SessionSummary


@pytest.fixture
def app():
    return HyperCoachFacade()


@pytest.fixture
def started(app, user):
    program = app.create_program(user)
    app.start_workout(program)
    return app


def test_create_program_bundles_subsystems(app, user):
    program = app.create_program(user, one_rep_maxes={"Bench Press": 100})
    assert program.plan.split_name == "Upper/Lower"
    assert program.schedule.total_sets() > 0
    assert program.working_loads["Bench Press"] == (70.0, 80.0)
    assert program.measured_tdee is None


def test_create_program_consolidates_activity_sources(app, user):
    sources = [GarminAdapter(GarminConnectService()), AppleHealthAdapter(AppleHealthService())]
    program = app.create_program(user, activity_sources=sources)
    assert program.measured_tdee == pytest.approx(program.bmr + round((520 + 480) / 2))


def test_deload_flag_is_forwarded(app, user):
    assert app.create_program(user, deload=True).prescription.volume_multiplier == pytest.approx(0.9)


def test_supplement_plan(app, user):
    names = [r.name for r in app.supplement_plan(user, dietary_protein_g=110)]
    assert names == ["Kreatin Monohidrat", "Whey Protein", "Kafein"]


def test_workout_methods_require_start(app):
    for call in (lambda: app.log_set("x", 1, 1, 5), app.undo, app.redo, app.summary,
                 app.apply_deload, app.current_prescription, lambda: app.replace_exercise("a", "b")):
        with pytest.raises(RuntimeError):
            call()


def test_log_undo_redo_updates_summary(started):
    started.log_set("Bench Press", 80, 8, 7)
    started.log_set("Bench Press", 90, 5, 9)
    assert started.summary().volume_kg == 1090
    assert started.undo() is True
    s = started.summary()
    assert isinstance(s, SessionSummary) and s.sets_logged == 1 and s.volume_kg == 640
    assert started.redo() is True and started.summary().volume_kg == 1090
    assert started.redo() is False


def test_summary_contains_one_rep_max_factors_and_history(started):
    started.log_set("Squat", 100, 5, 5)                       # RIR 5 -> +%5
    s = started.summary()
    assert s.next_load_factors["Squat"] == 1.05
    assert s.best_one_rep_max["Squat"] > 100
    assert s.history == ("EXEC Set ekle: Squat 100kg x5 RPE5",)


def test_edit_program_through_facade(started):
    started.replace_exercise("Pull-Up", "Lat Pulldown")
    started.apply_deload()
    rx = started.current_prescription()
    assert "Lat Pulldown" in rx.exercises and "Pull-Up" not in rx.exercises
    assert rx.volume_multiplier == pytest.approx(0.9)
    started.undo()
    started.undo()
    assert "Pull-Up" in started.current_prescription().exercises


def test_start_workout_resets_previous_session(started, user):
    started.log_set("Squat", 100, 5, 8)
    started.start_workout(started.create_program(user))
    assert started.summary().sets_logged == 0 and started.summary().volume_kg == 0


def test_injury_and_deload_reach_program_tree(app):
    """Facade'dan verilen kısıtlar Composite ağacının her düzeyine yansır."""
    def profile(*injuries):
        return UserProfile(age=25, weight_kg=80, height_cm=180, sex=Sex.MALE,
                           level=Level.INTERMEDIATE, goal=Goal.HYPERTROPHY, injuries=injuries)

    injured = app.create_program(profile("knee")).schedule
    assert not {"Squat", "Leg Press"} & set(injured.exercise_names())
    assert injured.total_sets() < app.create_program(profile()).schedule.total_sets()

    deloaded = app.create_program(profile("knee"), deload=True).schedule
    assert deloaded.total_sets() == pytest.approx(injured.total_sets() * 0.9)
    for normal_day, deload_day in zip(injured.children, deloaded.children):
        assert deload_day.total_sets() == pytest.approx(normal_day.total_sets() * 0.9)


def test_superset_option_is_forwarded(app, user):
    fast, normal = app.create_program(user, use_supersets=True), app.create_program(user)
    assert fast.schedule.total_sets() == normal.schedule.total_sets()
    assert fast.schedule.estimated_minutes() < normal.schedule.estimated_minutes()
