import pytest

from hypercoach.models import Goal, Level, Prescription, Sex, UserProfile
from hypercoach.patterns.strategy import (EnduranceStrategy, HypertrophyStrategy,
                                          StrengthStrategy, TrainingStrategy,
                                          WorkoutContext, strategy_for_goal)


def make_user(level=Level.INTERMEDIATE, goal=Goal.HYPERTROPHY, age=25):
    return UserProfile(age=age, weight_kg=80, height_cm=180, sex=Sex.MALE, level=level, goal=goal)


def test_strategy_is_abstract():
    with pytest.raises(TypeError):
        TrainingStrategy()  # type: ignore[abstract]


def test_context_runs_current_strategy():
    p = WorkoutContext(HypertrophyStrategy()).execute_plan(make_user())
    assert (p.sets, p.reps, p.rest_sec, p.intensity) == (4, "8-12", 90, "%70-80 1RM")


def test_context_switches_strategy_at_runtime():
    ctx = WorkoutContext(HypertrophyStrategy())
    ctx.set_strategy(StrengthStrategy())
    p = ctx.execute_plan(make_user())
    assert (p.sets, p.reps, p.rest_sec) == (4, "3-5", 180)


@pytest.mark.parametrize("goal,cls", [
    (Goal.HYPERTROPHY, HypertrophyStrategy),
    (Goal.STRENGTH, StrengthStrategy),
    (Goal.ENDURANCE, EnduranceStrategy),
])
def test_strategy_for_goal(goal, cls):
    assert isinstance(strategy_for_goal(goal), cls)


@pytest.mark.parametrize("level,sets", [(Level.BEGINNER, 3), (Level.INTERMEDIATE, 4), (Level.ADVANCED, 5)])
def test_hypertrophy_volume_grows_with_level(level, sets):
    assert HypertrophyStrategy().calculate_sets_and_reps(make_user(level)).sets == sets


@pytest.mark.parametrize("level,band,rest", [
    (Level.BEGINNER, (0.80, 0.90), 150),
    (Level.INTERMEDIATE, (0.85, 0.92), 180),
    (Level.ADVANCED, (0.85, 0.95), 210),
])
def test_strength_intensity_and_rest_depend_on_level(level, band, rest):
    p = StrengthStrategy().calculate_sets_and_reps(make_user(level))
    assert p.intensity_pct == band and p.rest_sec == rest


@pytest.mark.parametrize("level,reps,sets,rest", [
    (Level.BEGINNER, "12-15", 2, 45),
    (Level.INTERMEDIATE, "15-20", 3, 40),
    (Level.ADVANCED, "15-20", 3, 35),
])
def test_endurance_rest_shrinks_with_fitness(level, reps, sets, rest):
    p = EnduranceStrategy().calculate_sets_and_reps(make_user(level))
    assert (p.reps, p.sets, p.rest_sec) == (reps, sets, rest)


def test_strategies_produce_different_results_for_same_user():
    u = make_user(Level.ADVANCED)
    results = {type(s).__name__: s.calculate_sets_and_reps(u)
               for s in (HypertrophyStrategy(), StrengthStrategy(), EnduranceStrategy())}
    assert len({(p.reps, p.intensity, p.rest_sec) for p in results.values()}) == 3


def test_age_adjusts_intensity_for_masters():
    h = HypertrophyStrategy().calculate_sets_and_reps(make_user(age=55))
    assert h.intensity_pct == (0.65, 0.75) and h.notes
    s = StrengthStrategy().calculate_sets_and_reps(make_user(Level.ADVANCED, age=60))
    assert s.intensity_pct == (0.85, 0.90) and s.notes
    young = StrengthStrategy().calculate_sets_and_reps(make_user(Level.ADVANCED, age=30))
    assert young.intensity_pct == (0.85, 0.95) and not young.notes


def test_working_load_rounds_to_plates():
    p = HypertrophyStrategy().calculate_sets_and_reps(make_user())
    assert p.working_load_kg(100) == (70.0, 80.0)
    assert p.working_load_kg(101) == (70.0, 80.0)      # 70.7 -> 70, 80.8 -> 80
    assert p.working_load_kg(120, step=5) == (85.0, 95.0)


def test_working_load_validation():
    with pytest.raises(ValueError):
        Prescription(3, "8", "x", 60).working_load_kg(100)     # bant tanımsız
    with pytest.raises(ValueError):
        HypertrophyStrategy().calculate_sets_and_reps(make_user()).working_load_kg(0)
