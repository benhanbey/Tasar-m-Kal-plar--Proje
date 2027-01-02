import pytest

from hypercoach.config import ConfigurationManager
from hypercoach.engine import HyperCoachEngine
from hypercoach.models import Goal, Level, Prescription, Sex, UserProfile
from hypercoach.patterns.composite import (ExerciseItem, ProgramComponent, ProgramGroup,
                                           SupersetBlock, TrainingProgram, WorkoutDay,
                                           build_program_tree)
from hypercoach.patterns.factory_method import BeginnerWorkout


def item(name="Squat", sets=4, rest=60):
    return ExerciseItem(name, sets, "8-12", rest)


def test_component_and_group_are_abstract():
    with pytest.raises(TypeError):
        ProgramComponent()  # type: ignore[abstract]
    with pytest.raises(TypeError):
        ProgramGroup("x")  # type: ignore[abstract]


def test_leaf_calculations():
    e = item(sets=4, rest=60)                     # 4 * (40 + 60) / 60
    assert e.total_sets() == 4
    assert e.estimated_minutes() == pytest.approx(400 / 60)
    assert e.sets_by_exercise() == {"Squat": 4}


def test_leaf_validation():
    with pytest.raises(ValueError):
        ExerciseItem("x", 0, "8", 60)


def test_composite_aggregates_children_recursively():
    day = WorkoutDay("Pazartesi")
    day.add(item("Squat", 4))
    day.add(item("Bench Press", 3))
    program = TrainingProgram("Hafta")
    program.add(day)
    other_day = WorkoutDay("Çarşamba")
    other_day.add(item("Squat", 2))
    program.add(other_day)
    assert program.total_sets() == 9
    assert program.sets_by_exercise() == {"Squat": 6, "Bench Press": 3}
    assert program.exercise_names() == ["Squat", "Bench Press"]


def test_leaf_and_group_share_interface():
    nodes: list[ProgramComponent] = [item(), WorkoutDay("g")]
    assert [n.total_sets() for n in nodes] == [4, 0]    # aynı arayüz, istemci ayrım yapmaz


def test_work_seconds_come_from_singleton_config():
    ConfigurationManager().set("set_work_seconds", 60)
    assert item(sets=2, rest=60).estimated_minutes() == pytest.approx(4.0)


def test_remove_child():
    day = WorkoutDay("g")
    e = item()
    day.add(e)
    day.remove(e)
    assert day.children == () and day.total_sets() == 0


def test_cycle_is_rejected():
    a, b = TrainingProgram("a"), WorkoutDay("b")
    a.add(b)
    with pytest.raises(ValueError):
        b.add(a)
    with pytest.raises(ValueError):
        a.add(a)


def test_superset_time_counts_rest_once_per_round():
    block = SupersetBlock("A1/A2")
    block.add(item("Bench Press", 3, rest=90))
    block.add(item("Barbell Row", 3, rest=90))
    separate = item("Bench Press", 3, 90).estimated_minutes() + item("Barbell Row", 3, 90).estimated_minutes()
    assert block.estimated_minutes() == pytest.approx(3 * (80 + 90) / 60)
    assert block.estimated_minutes() < separate
    assert block.total_sets() == 6


def test_superset_accepts_only_exercises():
    with pytest.raises(TypeError):
        SupersetBlock("x").add(WorkoutDay("y"))
    assert SupersetBlock("boş").estimated_minutes() == 0.0


def test_describe_lists_tree_with_indentation():
    day = WorkoutDay("Pazartesi")
    day.add(item("Squat", 4))
    lines = TrainingProgram("Hafta").describe()
    assert lines == ["Program: Hafta (0 set, ~0 dk)"]
    prog = TrainingProgram("Hafta")
    prog.add(day)
    out = prog.describe()
    assert out[0].startswith("Program: Hafta (4 set") and out[1].startswith("  Gün: Pazartesi")
    assert out[2].startswith("    - Squat: 4 x 8-12")


def test_build_tree_from_plan_skips_removed_exercises():
    rx = Prescription(3, "8-12", "x", 60, ("Squat", "Bench Press", "Barbell Row"))  # Overhead Press, Plank yok
    tree = build_program_tree(BeginnerWorkout(), rx)
    assert len(tree.children) == 3                                  # 3 gün
    assert set(tree.exercise_names()) == {"Squat", "Bench Press", "Barbell Row"}
    assert tree.total_sets() == 3 * 3 * 3


def test_build_tree_drops_empty_days():
    rx = Prescription(3, "8-12", "x", 60, ("Zumba",))
    assert build_program_tree(BeginnerWorkout(), rx).children == ()


def test_engine_builds_schedule_and_respects_injury():
    user = UserProfile(25, 80, 180, Sex.MALE, Level.INTERMEDIATE, Goal.HYPERTROPHY, injuries=("knee",))
    prog = HyperCoachEngine().generate_program(user)
    names = prog.schedule.exercise_names()
    assert "Squat" not in names and "Leg Press" not in names
    assert prog.schedule.total_sets() > 0
    assert len(prog.schedule.children) == prog.plan.days_per_week()


def test_supersets_shorten_program_without_changing_volume(user):
    engine = HyperCoachEngine()
    normal = engine.generate_program(user).schedule
    fast = engine.generate_program(user, use_supersets=True).schedule
    assert any(isinstance(c, SupersetBlock) for c in fast.children[0].children)
    assert fast.sets_by_exercise() == normal.sets_by_exercise()
    assert fast.estimated_minutes() < normal.estimated_minutes()


def test_superset_needs_both_exercises():
    rx = Prescription(3, "8-12", "x", 60, ("Bench Press", "Squat"))      # Barbell Row çıkarılmış
    tree = build_program_tree(BeginnerWorkout(), rx, use_supersets=True)
    assert all(isinstance(c, ExerciseItem) for day in tree.children for c in day.children)


@pytest.mark.parametrize("level", list(Level))
def test_supersets_help_at_every_level(level):
    user = UserProfile(25, 80, 180, Sex.MALE, level, Goal.STRENGTH)
    engine = HyperCoachEngine()
    assert (engine.generate_program(user, use_supersets=True).schedule.estimated_minutes()
            < engine.generate_program(user).schedule.estimated_minutes())
