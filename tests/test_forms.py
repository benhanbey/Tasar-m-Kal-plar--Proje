import pytest

from hypercoach import forms
from hypercoach.models import Goal, Level, SetLog, Sex
from hypercoach.patterns.facade import HyperCoachFacade

OK = dict(age="22", weight="80,5", height="180", sex="Erkek", level="Orta",
          goal="Güç", activity="Orta hareketli")


def test_form_metinleri_profile_donusur():
    user = forms.build_profile(**OK, injuries=["Diz", "Bel"])
    assert (user.age, user.weight_kg, user.sex) == (22, 80.5, Sex.MALE)
    assert (user.level, user.goal, user.activity_factor) == (Level.INTERMEDIATE, Goal.STRENGTH, 1.55)
    assert user.injuries == ("knee", "lower_back")


@pytest.mark.parametrize("alan,deger,ileti", [
    ("age", "", "sayı gir"), ("age", "17", "18 ile 100"), ("age", "22,5", "tam sayı"),
    ("weight", "seksen", "sayı gir"), ("weight", "nan", "30 ile 300"), ("height", "1,80", "120 ile 230"),
    ("sex", "", "Cinsiyet seç"), ("level", "", "Seviye seç"), ("goal", "", "Hedef seç"),
])
def test_hatali_giris_anlasilir_iletiyle_reddedilir(alan, deger, ileti):
    with pytest.raises(ValueError, match=ileti):
        forms.build_profile(**{**OK, alan: deger})


def test_program_satirlari_sakatliga_gore_degisir():
    facade = HyperCoachFacade()
    tam = forms.program_rows(facade.create_program(forms.build_profile(**OK)))
    dizli = forms.program_rows(facade.create_program(forms.build_profile(**OK, injuries=["Diz"])))
    assert tam[0] == ("Pazartesi", "Bench Press", "4", "3-5", "180 sn")
    assert "Squat" in {r[1] for r in tam} and "Squat" not in {r[1] for r in dizli}


@pytest.mark.parametrize("rpe,beklenen", [(5, r"84 kg dene \(\+%5\)"), (8, "80 kg ile devam"), (10, "deload")])
def test_set_sonrasi_oneri(rpe, beklenen):
    with_log = forms.next_set_advice(SetLog("Squat", 80, 8, rpe))
    import re
    assert re.search(beklenen, with_log)


def test_set_girisi_dogrulanir():
    assert forms.build_set("Squat", "82,5", "8", "7,5") == SetLog("Squat", 82.5, 8, 7.5)
    with pytest.raises(ValueError, match="Egzersiz seç"):
        forms.build_set("", "80", "8", "7")
    with pytest.raises(ValueError, match="RPE 1 ile 10"):
        forms.build_set("Squat", "80", "8", "11")
