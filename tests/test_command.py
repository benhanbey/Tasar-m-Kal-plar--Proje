import pytest

from hypercoach.models import Prescription, SetLog
from hypercoach.patterns.command import (ApplyDeloadCommand, Command, CommandHistory,
                                         LogSetCommand, ProgramEditor,
                                         ReplaceExerciseCommand)
from hypercoach.patterns.observer import (OneRepMaxTracker, OverloadAdvisor,
                                          VolumeLoadTracker, WorkoutSession)
from hypercoach.physiology import one_rep_max_brzycki

RX = Prescription(4, "8-12", "%70-80 1RM", 90, ("Squat", "Bench Press", "Pull-Up"))


def make_session():
    s = WorkoutSession()
    vol, orm, adv = VolumeLoadTracker(), OneRepMaxTracker(), OverloadAdvisor()
    for o in (vol, orm, adv):
        s.attach(o)
    return s, vol, orm, adv


def test_command_is_abstract():
    with pytest.raises(TypeError):
        Command()  # type: ignore[abstract]


def test_log_set_execute_and_undo_updates_observers():
    s, vol, orm, adv = make_session()
    h = CommandHistory()
    first = SetLog("Bench", 100, 5, 8)
    second = SetLog("Bench", 120, 3, 9)
    h.execute(LogSetCommand(s, first))
    h.execute(LogSetCommand(s, second))
    assert vol.total == 860
    assert orm.best["Bench"] == pytest.approx(one_rep_max_brzycki(120, 3))
    assert h.undo()
    assert s.sets == [first]
    assert vol.total == 500
    assert orm.best["Bench"] == pytest.approx(one_rep_max_brzycki(100, 5))
    assert adv.factors["Bench"] == 1.0
    assert h.undo()
    assert s.sets == [] and vol.total == 0 and orm.best == {} and adv.factors == {}


def test_redo_replays_command():
    s, vol, *_ = make_session()
    h = CommandHistory()
    h.execute(LogSetCommand(s, SetLog("Squat", 100, 5, 8)))
    h.undo()
    assert h.can_redo
    assert h.redo()
    assert vol.total == 500 and len(s.sets) == 1


def test_new_command_clears_redo():
    s, *_ = make_session()
    h = CommandHistory()
    h.execute(LogSetCommand(s, SetLog("Squat", 100, 5, 8)))
    h.undo()
    h.execute(LogSetCommand(s, SetLog("Squat", 90, 5, 8)))
    assert not h.can_redo


def test_empty_history_returns_false():
    h = CommandHistory()
    assert h.undo() is False and h.redo() is False


def test_replace_exercise_and_undo():
    ed = ProgramEditor(RX)
    h = CommandHistory()
    h.execute(ReplaceExerciseCommand(ed, "Squat", "Leg Press"))
    assert ed.prescription.exercises == ("Leg Press", "Bench Press", "Pull-Up")
    h.undo()
    assert ed.prescription.exercises == RX.exercises


def test_replace_missing_exercise_fails_and_is_not_recorded():
    ed = ProgramEditor(RX)
    h = CommandHistory()
    with pytest.raises(ValueError):
        h.execute(ReplaceExerciseCommand(ed, "Deadlift", "Leg Press"))
    assert not h.can_undo


def test_deload_command_uses_decorator_and_undo_restores():
    ed = ProgramEditor(RX)
    h = CommandHistory()
    h.execute(ApplyDeloadCommand(ed))
    assert ed.prescription.volume_multiplier == pytest.approx(0.9)
    h.undo()
    assert ed.prescription is RX


def test_mixed_commands_undo_in_reverse_order():
    s, vol, *_ = make_session()
    ed = ProgramEditor(RX)
    h = CommandHistory()
    h.execute(LogSetCommand(s, SetLog("Squat", 100, 5, 8)))
    h.execute(ApplyDeloadCommand(ed))
    h.execute(ReplaceExerciseCommand(ed, "Pull-Up", "Barbell Row"))
    h.undo(); h.undo()
    assert ed.prescription is RX and vol.total == 500
    h.undo()
    assert vol.total == 0


def test_history_limit_and_log():
    s, *_ = make_session()
    h = CommandHistory(max_size=2)
    for w in (50, 60, 70):
        h.execute(LogSetCommand(s, SetLog("Row", w, 5, 8)))
    assert h.undo() and h.undo() and not h.undo()
    assert h.log[0].startswith("EXEC Set ekle")
    assert any(l.startswith("UNDO") for l in h.log)
    with pytest.raises(ValueError):
        CommandHistory(max_size=0)


def test_remove_unknown_set_raises():
    with pytest.raises(ValueError):
        WorkoutSession().remove_set(SetLog("x", 1, 1, 5))
