"""Pencere testleri; ekranı olmayan ortamda (ör. CI sunucusu) atlanır."""
import pytest

tk = pytest.importorskip("tkinter")
from hypercoach import forms  # noqa: E402
from hypercoach.gui import HyperCoachApp  # noqa: E402

BILGI = dict(age="22", weight="80", height="180", sex="Erkek", level="Orta",
             goal="Kas kütlesi (hipertrofi)", activity="Orta hareketli", protein="110")


@pytest.fixture(scope="module")
def root():
    try:
        window = tk.Tk()
    except tk.TclError:
        pytest.skip("ekran yok")
    window.withdraw()
    yield window
    window.destroy()


@pytest.fixture
def app(root):
    application = HyperCoachApp(root)
    application.errors = []
    application.show_error = application.errors.append
    yield application
    application.destroy()


def doldur(app, **degisen):
    for key, value in {**BILGI, **degisen}.items():
        app.fields[key].set(value)


def satirlar(table):
    return [table.item(i, "values") for i in table.get_children()]


def set_gir(app, weight, reps, rpe):
    for key, value in (("weight", weight), ("reps", reps), ("rpe", rpe)):
        app.set_fields[key].set(value)
    app.log_set()


def test_bilgi_girilince_program_ve_takviye_gorunur(app):
    doldur(app)
    app.create_program()
    assert not app.errors
    assert len(satirlar(app.program_table)) == 18
    assert [r[:2] for r in satirlar(app.supplement_table)] == [
        ("Kreatin Monohidrat", "5 g/gün"), ("Whey Protein", "50 g/gün (açık)"), ("Kafein", "240-480 mg")]
    assert app.energy_tiles[1].cget("text") == "2821"
    assert [str(t.cget("text")) for t in app.program_tiles] == ["4", "72", "156", "%70-80"]


def test_bilgi_degisince_sonuc_degisir(app):
    doldur(app)
    app.create_program()
    doldur(app, weight="60", level="Başlangıç", protein="150")
    app.injuries["Diz"].set(True)
    app.create_program()
    assert len(satirlar(app.program_table)) == 12
    assert [r[0] for r in satirlar(app.supplement_table)] == ["Kreatin Monohidrat", "Kafein"]
    assert "Squat" in app.program_info.cget("text")


def test_superset_secenegi_sureyi_kisaltir(app):
    doldur(app)
    app.supersets.set(True)
    app.create_program()
    rows = satirlar(app.program_table)
    assert rows[0][1:] == ("Bench Press (süperset)", "4", "8-12", "Ara verme")
    assert rows[1][1] == "Barbell Row (süperset)" and rows[1][4] == "90 sn"
    assert app.program_tiles[1].cget("text") == "72"
    assert int(app.program_tiles[2].cget("text")) < 156
    assert "Bench Press" in app.targets["Pazartesi"]


def test_eksik_bilgi_hata_verir(app):
    app.create_program()
    assert app.errors == ["Yaş alanına bir sayı gir."]
    app.log_set()
    assert app.errors[-1] == "Önce programını oluştur."


def test_set_kaydi_ve_geri_alma(app):
    doldur(app)
    app.create_program()
    set_gir(app, "80", "8", "6")
    assert "82 kg" in app.advice.cget("text") and "640 kg" in app.totals.cget("text")
    set_gir(app, "80", "8", "15")
    assert "RPE" in app.errors[-1] and len(app.logs) == 1
    app.undo()
    app.undo()
    assert not app.logs and "hacim: 0 kg" in app.totals.cget("text")


def test_karsilama_ekrani_program_olusunca_kapanir(app):
    assert app.welcome.winfo_manager() == "grid" and app.photo.width() > 0
    doldur(app)
    app.create_program()
    assert app.welcome.winfo_manager() == ""


def test_gunluk_ilerleme_halkasi(app):
    doldur(app)
    app.create_program()
    app.day.set("Salı")
    app._select_day()
    hedef = sum(app.targets["Salı"].values())
    for exercise, sets in app.targets["Salı"].items():
        app.set_fields["exercise"].set(exercise)
        for _ in range(sets):
            set_gir(app, "50", "8", "8")
    assert len(app.logs) == hedef
    assert app.ring.itemcget(app.ring_text, "text") == "%100" and "tamam" in app.cheer.cget("text")
    app.undo()
    assert f"{hedef - 1} / {hedef}" in app.progress.cget("text")


def test_tum_secimlerde_program_acilir(app):
    for level in forms.LEVELS:
        for goal in forms.GOALS:
            for maske in range(8):
                doldur(app, level=level, goal=goal)
                for i, var in enumerate(app.injuries.values()):
                    var.set(bool(maske >> i & 1))
                app.create_program()
                assert satirlar(app.program_table) and app.targets
    assert not app.errors
