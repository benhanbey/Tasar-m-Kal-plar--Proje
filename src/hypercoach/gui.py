"""Masaüstü arayüzü: python -m hypercoach.gui

Kullanıcı bilgilerini alır; programı, takviyeleri ve yük önerilerini HyperCoachFacade üzerinden
gösterir. Yalnızca standart kütüphane (tkinter) kullanılır. Renkler mobil tasarım maketiyle aynıdır.
"""
from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Callable

from . import forms, motivation
from .patterns.facade import HyperCoachFacade

FONT = ("Segoe UI", 10)
BG, CARD, FIELD, LINE = "#07111f", "#0e1b2e", "#15263d", "#27405f"
TEXT, MUTED = "#eef4ff", "#a3b5cc"
BLUE, CYAN, GREEN = "#1769e0", "#22c8f0", "#25d976"
IMAGE = Path(__file__).with_name("assets") / "sporcu.png"


def apply_theme(master: tk.Tk) -> None:
    master.configure(bg=BG)
    for option, value in (("font", FONT), ("background", FIELD), ("foreground", TEXT),
                          ("selectBackground", BLUE), ("selectForeground", TEXT)):
        master.option_add(f"*TCombobox*Listbox.{option}", value)
    s = ttk.Style(master)
    s.theme_use("clam")
    s.configure(".", font=FONT, background=BG, foreground=TEXT, bordercolor=LINE,
                lightcolor=LINE, darkcolor=LINE, troughcolor=BG, focuscolor=CYAN)
    s.configure("Card.TFrame", background=CARD)
    for name, color, font in (("Card", TEXT, FONT), ("Muted.Card", MUTED, FONT),
                              ("Head.Card", TEXT, ("Segoe UI", 13, "bold")),
                              ("Value.Card", CYAN, ("Segoe UI", 17, "bold"))):
        s.configure(f"{name}.TLabel", background=CARD, foreground=color, font=font)
    s.configure("Muted.TLabel", foreground=MUTED)
    s.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
    s.configure("Cheer.TLabel", foreground=GREEN, font=("Segoe UI", 11, "bold"))
    for name in ("TEntry", "TCombobox"):
        s.configure(name, fieldbackground=FIELD, foreground=TEXT, insertcolor=TEXT, padding=5,
                    background=FIELD, arrowcolor=CYAN, selectbackground=BLUE, selectforeground=TEXT)
        s.map(name, bordercolor=[("focus", CYAN)], lightcolor=[("focus", CYAN)])
    s.map("TCombobox", fieldbackground=[("readonly", FIELD)], foreground=[("readonly", TEXT)],
          background=[("active", LINE)], selectbackground=[("readonly", FIELD)])
    s.configure("TCheckbutton", background=CARD, foreground=TEXT, indicatorbackground=FIELD,
                indicatorforeground=TEXT)
    s.map("TCheckbutton", background=[("active", CARD)],
          indicatorbackground=[("selected", BLUE)])
    s.configure("TButton", background=FIELD, foreground=TEXT, padding=(12, 6))
    s.map("TButton", background=[("active", LINE)])
    s.configure("Accent.TButton", background=BLUE, font=("Segoe UI", 11, "bold"), bordercolor=BLUE)
    s.map("Accent.TButton", background=[("active", "#2b7bf0")])
    s.configure("TNotebook", borderwidth=0, tabmargins=0)
    s.configure("TNotebook.Tab", background=BG, foreground=MUTED, padding=(16, 8),
                font=("Segoe UI", 10, "bold"), bordercolor=BG, lightcolor=BG)
    s.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", CYAN)],
          lightcolor=[("selected", CYAN)], bordercolor=[("selected", LINE)],
          padding=[("selected", (16, 8))])
    s.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT,
                rowheight=round(26 * scale(master)), borderwidth=0)
    s.map("Treeview", background=[("selected", BLUE)], foreground=[("selected", TEXT)])
    s.configure("Treeview.Heading", background=FIELD, foreground=CYAN, padding=(4, 6),
                font=(*FONT, "bold"), relief="flat")
    s.map("Treeview.Heading", background=[("active", FIELD)])
    s.configure("Vertical.TScrollbar", background=LINE, arrowcolor=MUTED)
    s.map("Vertical.TScrollbar", background=[("disabled", CARD)], arrowcolor=[("disabled", CARD)])


def scale(widget: tk.Misc) -> float:
    """Ekran ölçeği (%100 = 1); çizimler yazılarla birlikte büyür."""
    return widget.winfo_fpixels("1i") / 96


class HyperCoachApp(ttk.Frame):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self.facade = HyperCoachFacade()
        self.logs: list = []
        self.targets: dict[str, dict[str, int]] = {}
        self.show_error: Callable[[str], object] = lambda m: messagebox.showerror("HyperCoach", m)
        apply_theme(master)
        self.k = scale(master)
        master.title("HyperCoach - Antrenman ve Takviye Asistanı")
        master.minsize(min(round(1060 * self.k), master.winfo_screenwidth() - 40),
                       min(round(690 * self.k), master.winfo_screenheight() - 90))
        self.pack(fill="both", expand=True)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        self._build_header()
        self._build_form()
        self._build_results()
        self._build_welcome()

    # ---- üst bant ve karşılama ----
    def _build_header(self) -> None:
        k = self.k
        self.header = tk.Canvas(self, height=74 * k, bg=BG, highlightthickness=0)
        self.header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=16 * k)
        for x, color in ((4, BLUE), (28, CYAN)):  # logodaki H'nin iki eğik kolu
            self.header.create_polygon(*(v * k for v in (x + 10, 18, x + 21, 18, x + 11, 56, x, 56)),
                                       fill=color)
        self.header.create_polygon(*(v * k for v in (17, 41, 42, 29, 40, 37, 15, 49)), fill=CYAN)
        self.header.create_text(66 * k, 28 * k, text="HyperCoach", anchor="w", fill=TEXT,
                                font=("Segoe UI", 18, "bold"))
        self.header.create_text(67 * k, 53 * k, text="Stronger. Healthier. You.", anchor="w",
                                fill=MUTED, font=("Segoe UI", 9))
        self.quote = self.header.create_text(0, 38 * k, text=motivation.WELCOME, anchor="e",
                                             fill=GREEN, font=("Segoe UI", 12, "bold italic"))
        self.header.bind("<Configure>",
                         lambda e: self.header.coords(self.quote, e.width - 4, 38 * k))

    def _build_welcome(self) -> None:
        """Program oluşturulana kadar sonuç sekmelerinin üstünde duran ekran."""
        self.welcome = ttk.Frame(self, style="Card.TFrame", padding=24)
        self.welcome.grid(row=1, column=1, sticky="nsew", padx=(0, 16), pady=(0, 16))
        self.welcome.columnconfigure(0, weight=1)
        self.welcome.rowconfigure(0, weight=1)
        text = ttk.Frame(self.welcome, style="Card.TFrame")
        text.grid(row=0, column=0, sticky="w")
        ttk.Label(text, text="Daha güçlü bir sen,\nbugün başlıyor.", style="Card.TLabel",
                  font=("Segoe UI", 27, "bold")).pack(anchor="w")
        ttk.Label(text, text="Bilgilerini gir, sana uygun programı birlikte kuralım.",
                  style="Muted.Card.TLabel", font=("Segoe UI", 11)).pack(anchor="w", pady=(8, 20))
        for title, detail in (("Programın", "Seviyene ve hedefine göre haftalık plan"),
                              ("Takviyen", "Kilona ve beslenmene göre doz önerisi"),
                              ("Gelişimin", "Her setten sonra yeni ağırlık önerisi")):
            row = ttk.Frame(text, style="Card.TFrame")
            row.pack(anchor="w", pady=7)
            tk.Frame(row, bg=GREEN, width=round(4 * self.k)).pack(side="left", fill="y", padx=(0, 12))
            ttk.Label(row, text=title, style="Head.Card.TLabel").pack(anchor="w")
            ttk.Label(row, text=detail, style="Muted.Card.TLabel").pack(anchor="w")
        try:
            self.photo = tk.PhotoImage(master=self, file=IMAGE)
        except tk.TclError:  # görsel bulunamazsa uygulama yine açılır
            return
        tk.Label(self.welcome, image=self.photo, bg=CARD, bd=0).grid(row=0, column=1, padx=(16, 8))

    # ---- bilgi girişi ----
    def _build_form(self) -> None:
        box = ttk.Frame(self, style="Card.TFrame", padding=16)
        box.grid(row=1, column=0, sticky="ns", padx=16, pady=(0, 16))
        box.columnconfigure((0, 1, 2), weight=1, uniform="form")
        self.fields: dict[str, tk.StringVar] = {}
        ttk.Label(box, text="Seni tanıyalım", style="Head.Card.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w")

        def add(key: str, label: str, row: int, options=None, column: int = 0, span: int = 3) -> None:
            var = self.fields[key] = tk.StringVar()
            pad = (0 if column == 0 else 4, 0 if column + span == 3 else 4)
            ttk.Label(box, text=label, style="Muted.Card.TLabel").grid(
                row=row, column=column, columnspan=span, sticky="w", padx=pad, pady=(11, 2))
            if options:
                widget = ttk.Combobox(box, textvariable=var, values=list(options), state="readonly",
                                      width=26, font=FONT)
            else:
                widget = ttk.Entry(box, textvariable=var, width=8, font=FONT)
                widget.bind("<Return>", lambda _e: self.create_program())
            widget.grid(row=row + 1, column=column, columnspan=span, sticky="ew", padx=pad)

        add("age", "Yaş", 1, span=1)
        add("weight", "Kilo (kg)", 1, column=1, span=1)
        add("height", "Boy (cm)", 1, column=2, span=1)
        add("sex", "Cinsiyet", 3, forms.SEXES)
        add("level", "Antrenman seviyesi", 5, forms.LEVELS)
        add("goal", "Hedef", 7, forms.GOALS)
        add("activity", "Günlük hareket", 9, forms.ACTIVITIES)
        add("protein", "Beslenmeyle alınan protein (g/gün)", 11)
        ttk.Label(box, text="Sakatlık (varsa)", style="Muted.Card.TLabel").grid(
            row=13, column=0, columnspan=3, sticky="w", pady=(11, 2))
        self.injuries = {name: tk.BooleanVar() for name in forms.INJURIES}
        for column, (name, var) in enumerate(self.injuries.items()):
            ttk.Checkbutton(box, text=name, variable=var).grid(row=14, column=column, sticky="w")
        self.supersets = tk.BooleanVar()
        ttk.Checkbutton(box, text="Süperset kullan (daha kısa antrenman)", variable=self.supersets).grid(
            row=15, column=0, columnspan=3, sticky="w", pady=(8, 0))
        ttk.Button(box, text="Programımı Oluştur", style="Accent.TButton",
                   command=self.create_program).grid(row=16, column=0, columnspan=3, sticky="ew",
                                                     pady=(12, 0), ipady=5)

    # ---- sonuçlar ----
    def _build_results(self) -> None:
        self.tabs = ttk.Notebook(self)
        self.tabs.grid(row=1, column=1, sticky="nsew", padx=(0, 16), pady=(0, 16))
        program, supplements, workout = (ttk.Frame(self.tabs, padding=14) for _ in range(3))
        for frame, title in ((program, "Program"), (supplements, "Takviye ve Enerji"),
                             (workout, "Antrenman Takibi")):
            self.tabs.add(frame, text=title)

        self.program_title = self._label(program, style="Title.TLabel")
        self.program_tiles = self._tiles(program, ("Antrenman günü / hafta", "Toplam set / hafta",
                                                   "Tahmini dakika / hafta", "Ağırlık (1TM’nin yüzdesi)"))
        self.program_info = self._label(program, style="Muted.TLabel")
        self.program_table = self._table(program, (("Gün", 110), ("Egzersiz", 220), ("Set", 60),
                                                   ("Tekrar", 80), ("Dinlenme", 90)))

        self._label(supplements, "Vücudunun yakıtı", "Title.TLabel")
        self.energy_tiles = self._tiles(supplements, ("Bazal metabolizma (kcal/gün)",
                                                      "Günlük enerji gereksinimi (kcal/gün)"))
        self.supplement_table = self._table(supplements, (("Takviye", 170), ("Doz", 170),
                                                          ("Zamanlama", 300)), height=4, expand=False)
        self._label(supplements, "Öneriler sağlıklı yetişkinler içindir ve hekim ya da diyetisyen "
                    "görüşünün yerine geçmez. Hastalık, ilaç kullanımı, gebelik veya emzirme "
                    "durumunda takviye kullanmadan önce hekime danış. Hesaplanan aralık daha "
                    "yüksek olsa da kafeinde günlük toplam 400 mg’ı aşma.", "Muted.TLabel")
        self._build_workout(workout)

    def _build_workout(self, workout: ttk.Frame) -> None:
        k = self.k
        top = ttk.Frame(workout, style="Card.TFrame", padding=12)
        top.pack(fill="x", pady=(0, 8))
        top.columnconfigure(1, weight=1)
        self.ring = tk.Canvas(top, width=112 * k, height=112 * k, bg=CARD, highlightthickness=0)
        self.ring.grid(row=0, column=0, rowspan=3, padx=(0, 16))
        circle = (10 * k, 10 * k, 102 * k, 102 * k)
        self.ring.create_oval(*circle, outline=FIELD, width=10 * k)
        self.ring_arc = self.ring.create_arc(*circle, start=90, extent=0, style="arc",
                                             outline=CYAN, width=10 * k)
        self.ring_text = self.ring.create_text(56 * k, 56 * k, fill=TEXT, font=("Segoe UI", 16, "bold"))
        self.cheer = ttk.Label(top, style="Head.Card.TLabel")
        self.cheer.grid(row=0, column=1, sticky="w")
        self.progress = ttk.Label(top, style="Muted.Card.TLabel")
        self.progress.grid(row=1, column=1, sticky="w")
        pick = ttk.Frame(top, style="Card.TFrame")
        pick.grid(row=2, column=1, sticky="w")
        ttk.Label(pick, text="Bugünün antrenmanı", style="Muted.Card.TLabel").pack(side="left", padx=(0, 8))
        self.day = tk.StringVar()
        self.day_box = ttk.Combobox(pick, textvariable=self.day, state="readonly", width=14, font=FONT)
        self.day_box.pack(side="left")
        self.day_box.bind("<<ComboboxSelected>>", lambda _e: self._select_day())

        entry = ttk.Frame(workout)
        entry.pack(fill="x", pady=(2, 0))
        self.set_fields = {k: tk.StringVar() for k in ("exercise", "weight", "reps", "rpe")}
        self.exercise_box = ttk.Combobox(entry, textvariable=self.set_fields["exercise"],
                                         state="readonly", width=22, font=FONT)
        widgets = [("Egzersiz", self.exercise_box)] + [
            (label, ttk.Entry(entry, textvariable=self.set_fields[key], width=9, font=FONT))
            for key, label in (("weight", "Ağırlık (kg)"), ("reps", "Tekrar"), ("rpe", "RPE (1-10)"))]
        for col, (label, widget) in enumerate(widgets):
            ttk.Label(entry, text=label, style="Muted.TLabel").grid(row=0, column=col, sticky="w")
            widget.grid(row=1, column=col, padx=(0, 8), sticky="ns")
            widget.bind("<Return>", lambda _e: self.log_set())
        ttk.Button(entry, text="Seti Kaydet", style="Accent.TButton", command=self.log_set).grid(
            row=1, column=4)
        ttk.Button(entry, text="Geri Al", command=self.undo).grid(row=1, column=5, padx=8, sticky="ns")
        self._label(workout, "RPE setin zorluğudur: 10 = başka tekrar yapamazdım, "
                             "8 = iki tekrar daha yapardım.", "Muted.TLabel")
        self.advice = self._label(workout, style="Cheer.TLabel")
        self.set_table = self._table(workout, (("Egzersiz", 220), ("Ağırlık (kg)", 110),
                                               ("Tekrar", 80), ("RPE", 70)), height=5)
        self.totals = self._label(workout)

    @staticmethod
    def _label(parent: ttk.Frame, text: str = "", style: str = "TLabel") -> ttk.Label:
        label = ttk.Label(parent, text=text, style=style, justify="left", wraplength=640)
        label.pack(anchor="w", fill="x", pady=4)
        label.bind("<Configure>", lambda e: label.configure(wraplength=max(e.width - 8, 200)))
        return label

    @staticmethod
    def _tiles(parent: ttk.Frame, captions) -> list[ttk.Label]:
        """Yan yana sayı kartları; değer etiketlerini döndürür."""
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=6)
        values = []
        for column, caption in enumerate(captions):
            row.columnconfigure(column, weight=1, uniform="tile")
            card = ttk.Frame(row, style="Card.TFrame", padding=(12, 8))
            card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0))
            values.append(ttk.Label(card, style="Value.Card.TLabel"))
            values[-1].pack(anchor="w")
            ttk.Label(card, text=caption, style="Muted.Card.TLabel", font=("Segoe UI", 9)).pack(anchor="w")
        return values

    @staticmethod
    def _table(parent: ttk.Frame, columns, height: int = 10, expand: bool = True) -> ttk.Treeview:
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=expand, pady=5)
        table = ttk.Treeview(frame, columns=[c for c, _ in columns], show="headings", height=height)
        for name, width in columns:
            table.heading(name, text=name, anchor="w")
            table.column(name, width=width, anchor="w")
        table.tag_configure("band", background="#13233a")
        bar = ttk.Scrollbar(frame, command=table.yview)

        def on_scroll(first: str, last: str) -> None:  # tüm satırlar görünüyorsa çubuk gizlenir
            bar.set(first, last)
            if float(first) <= 0 and float(last) >= 1:
                bar.grid_remove()
            else:
                bar.grid()

        table.configure(yscrollcommand=on_scroll)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        table.grid(row=0, column=0, sticky="nsew")
        bar.grid(row=0, column=1, sticky="ns")
        return table

    @staticmethod
    def _fill(table: ttk.Treeview, rows) -> None:
        """Satırları yazar; ilk sütunu dolu her satır yeni bir renk grubunu başlatır."""
        table.delete(*table.get_children())
        group = 0
        for row in rows:
            group += bool(row[0])
            table.insert("", "end", values=row, tags=() if group % 2 else ("band",))

    # ---- olaylar ----
    def create_program(self) -> None:
        f = {k: v.get() for k, v in self.fields.items()}
        try:
            user = forms.build_profile(f["age"], f["weight"], f["height"], f["sex"], f["level"],
                                       f["goal"], f["activity"],
                                       [n for n, v in self.injuries.items() if v.get()])
            protein = forms.parse_number(f["protein"], "Protein", 0, 500)
        except ValueError as error:
            self.show_error(str(error))
            return
        program = self.facade.create_program(user, use_supersets=self.supersets.get())
        p = program.prescription
        self.program_title.configure(text=f"Programın hazır: {program.plan.split_name}")
        low, high = (round(x * 100) for x in p.intensity_pct)
        for label, value in zip(self.program_tiles, (
                program.plan.days_per_week(), f"{program.schedule.total_sets():g}",
                f"{program.schedule.estimated_minutes():.0f}", f"%{low}-{high}")):
            label.configure(text=value)
        self.program_info.configure(text="\n".join(
            ("1TM: tek seferde kaldırabildiğin en yüksek ağırlık.", *p.notes)))
        self._fill(self.program_table, forms.program_rows(program))
        for label, value in zip(self.energy_tiles, (program.bmr, program.tdee)):
            label.configure(text=f"{value:.0f}")
        self._fill(self.supplement_table, [(r.name, r.dose, r.timing.split(" (")[0])
                                           for r in self.facade.supplement_plan(user, protein)])
        self.header.itemconfigure(self.quote, text=motivation.GOAL_MESSAGES[user.goal])
        self.facade.start_workout(program)
        self.logs = []
        self.targets = forms.daily_targets(program)
        self.day_box.configure(values=list(self.targets))
        self.day.set(next(iter(self.targets)))
        self._select_day()
        self.welcome.grid_remove()
        self.tabs.select(0)

    def _select_day(self) -> None:
        exercises = list(self.targets[self.day.get()])
        self.exercise_box.configure(values=exercises)
        self.set_fields["exercise"].set(exercises[0])
        self._refresh_sets()

    def log_set(self) -> None:
        if not self.targets:
            self.show_error("Önce programını oluştur.")
            return
        try:
            log = forms.build_set(*(self.set_fields[k].get() for k in ("exercise", "weight", "reps", "rpe")))
        except ValueError as error:
            self.show_error(str(error))
            return
        before = self.facade.summary().best_one_rep_max.get(log.exercise)
        self.facade.log_set(log.exercise, log.weight_kg, log.reps, log.rpe)
        self.logs.append(log)
        after = self.facade.summary().best_one_rep_max.get(log.exercise)
        self._refresh_sets(new_best=before is not None and after is not None and after > before)

    def undo(self) -> None:
        if self.logs and self.facade.undo():
            self.logs.pop()
            self._refresh_sets()

    def _refresh_sets(self, new_best: bool = False) -> None:
        self._fill(self.set_table, [(s.exercise, f"{s.weight_kg:g}", s.reps, f"{s.rpe:g}")
                                    for s in self.logs])
        self.advice.configure(text=forms.next_set_advice(self.logs[-1]) if self.logs else "")
        targets = self.targets[self.day.get()]
        done, target = motivation.completed_sets(self.logs, targets), sum(targets.values())
        color = GREEN if done >= target else CYAN
        # tam 360 derecelik yay tkinter'da çizilmez
        self.ring.itemconfigure(self.ring_arc, extent=-min(359.9, 360 * done / target), outline=color)
        self.ring.itemconfigure(self.ring_text, text=f"%{100 * done // target}")
        self.progress.configure(text=f"Bugünkü hedef: {done} / {target} set tamamlandı")
        self.cheer.configure(text=motivation.workout_message(self.logs, done, target, new_best))
        summary = self.facade.summary()
        best = ", ".join(f"{k} {v:.1f} kg".replace(".", ",") for k, v in summary.best_one_rep_max.items())
        self.totals.configure(text=f"Toplam hacim: {summary.volume_kg:.0f} kg"
                                   + (f"\nTahmini bir tekrar maksimumu: {best}" if best else ""))


def main() -> None:
    try:  # Windows'ta yüksek çözünürlüklü ekranda bulanıklığı önler
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (ImportError, AttributeError, OSError):
        pass
    root = tk.Tk()
    HyperCoachApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
