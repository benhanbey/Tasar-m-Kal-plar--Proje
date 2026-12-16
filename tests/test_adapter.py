import pytest

from hypercoach.models import NormalizedActivity
from hypercoach.patterns.adapter import (ActivityAggregator, AppleHealthAdapter,
                                         AppleHealthService, ExternalSupplementAPI,
                                         FitnessDataTarget, StravaAdapter, StravaService,
                                         SupplementAPIAdapter)


def test_target_is_abstract():
    with pytest.raises(TypeError):
        FitnessDataTarget()  # type: ignore[abstract]


def test_apple_adapter_normalizes():
    a = AppleHealthAdapter(AppleHealthService()).get_normalized_activity()
    assert a == NormalizedActivity(10450, 480, "AppleHealth")


def test_strava_adapter_converts_distance_to_steps():
    a = StravaAdapter(StravaService()).get_normalized_activity()
    assert a.source == "Strava"
    assert a.burned_calories == 410
    assert a.daily_steps == round(5200 / 0.762)


def test_supplement_adapter_converts_mg_to_g():
    info = SupplementAPIAdapter(ExternalSupplementAPI()).get_supplement_info()
    assert info.name == "Creatine Monohydrate"
    assert info.dose_g == 5.0


def test_aggregator_works_with_any_target():
    agg = ActivityAggregator([AppleHealthAdapter(AppleHealthService()),
                              StravaAdapter(StravaService())])
    assert len(agg.collect()) == 2
    assert agg.total_burned_calories() == 890


# ---- Genişletme: Garmin, Fitbit, CSV ----
from hypercoach.patterns.adapter import (CsvActivityAdapter, CsvActivityExport,  # noqa: E402
                                         FitbitAdapter, FitbitService, GarminAdapter,
                                         GarminConnectService)


def test_garmin_adapter():
    assert GarminAdapter(GarminConnectService()).get_normalized_activity() == \
        NormalizedActivity(9800, 520, "Garmin")


def test_fitbit_adapter_uses_active_calories_not_total():
    a = FitbitAdapter(FitbitService()).get_normalized_activity()
    assert a == NormalizedActivity(8700, 610, "Fitbit")   # caloriesOut (2400) değil


def test_csv_adapter_takes_latest_row():
    csv_text = "date,steps,active_kcal\n2026-12-01,5000,300\n2026-12-02,12000,700\n"
    a = CsvActivityAdapter(CsvActivityExport(csv_text)).get_normalized_activity()
    assert a == NormalizedActivity(12000, 700, "CSV")


@pytest.mark.parametrize("text", [
    "date,steps,active_kcal\n",                     # veri yok
    "date,steps\n2026-12-01,5000\n",                # sütun eksik
    "date,steps,active_kcal\n2026-12-01,abc,300\n", # sayı değil
    "date,steps,active_kcal\n2026-12-01,-5,300\n",  # negatif
    "date,steps,active_kcal\n2026-12-01,5000,\n",   # boş
])
def test_csv_adapter_rejects_bad_input(text):
    with pytest.raises(ValueError):
        CsvActivityAdapter(CsvActivityExport(text)).get_normalized_activity()


def test_consolidate_averages_instead_of_summing():
    agg = ActivityAggregator([GarminAdapter(GarminConnectService()),
                              FitbitAdapter(FitbitService())])
    c = agg.consolidate()
    assert c.source == "Garmin+Fitbit"
    assert c.daily_steps == round((9800 + 8700) / 2)
    assert c.burned_calories == round((520 + 610) / 2)


def test_consolidate_requires_sources():
    with pytest.raises(ValueError):
        ActivityAggregator([]).consolidate()
