"""ADAPTER kalibi (yapisal): farkli dis servis verilerinin ic formata donusturulmesi.

Problem: Apple Health, Strava ve takviye veritabani farkli alan adlari/birimler sunar.
Is mantiginin her servise ozel kod icermesi yerine, her servis ortak bir hedef arayuze
uyarlanir (Object Adapter: composition).

Roller:
  Target   -> FitnessDataTarget, SupplementCatalogTarget (ABC)
  Adaptee  -> AppleHealthService, StravaService, GarminConnectService, FitbitService,
              CsvActivityExport, ExternalSupplementAPI
  Adapter  -> AppleHealthAdapter, StravaAdapter, GarminAdapter, FitbitAdapter,
              CsvActivityAdapter, SupplementAPIAdapter
  Client   -> ActivityAggregator

NormalizedActivity.burned_calories her zaman AKTIF kalori (bazal metabolizma haric) demektir;
bu yuzden Fitbit'in toplam 'caloriesOut' degeri degil 'activityCalories' alani kullanilir.
Garmin, Fitbit ve Strava servisleri bu projede sabit veri donduren simulasyonlardir.
"""
from __future__ import annotations

import csv
import io
from abc import ABC, abstractmethod

from ..models import NormalizedActivity, SupplementInfo

# ---------------- Adaptee'ler (dis servisleri taklit eden sinifler) ----------------


class AppleHealthService:
    def get_step_and_calorie_data(self) -> dict:
        return {"steps": 10450, "active_kcal": 480}


class StravaService:
    """Adim degil mesafe (metre) ve 'calories' alanini dondurur."""

    def fetch_latest_activity(self) -> dict:
        return {"distance_m": 5200.0, "calories": 410, "moving_time_s": 1800}


class GarminConnectService:
    def get_daily_summary(self) -> dict:
        return {"totalSteps": 9800, "activeKilocalories": 520}


class FitbitService:
    """Ic ice (nested) JSON dondurur; 'caloriesOut' bazal dahil toplam kaloridir."""

    def get_daily_activity(self) -> dict:
        return {"summary": {"steps": 8700, "caloriesOut": 2400, "activityCalories": 610}}


class CsvActivityExport:
    """Kullanicinin elle aktardigi CSV (baslik: date,steps,active_kcal) - tum degerler metindir."""

    def __init__(self, text: str) -> None:
        self._text = text

    def read_rows(self) -> list[dict[str, str]]:
        return list(csv.DictReader(io.StringIO(self._text.strip())))


class ExternalSupplementAPI:
    def fetch_vendor_data(self) -> dict:
        return {"supp_name": "Creatine Monohydrate", "dosage_mg": 5000}


# ---------------- Target arayuzleri ----------------


class FitnessDataTarget(ABC):
    @abstractmethod
    def get_normalized_activity(self) -> NormalizedActivity: ...


class SupplementCatalogTarget(ABC):
    @abstractmethod
    def get_supplement_info(self) -> SupplementInfo: ...


# ---------------- Adapter'ler ----------------


class AppleHealthAdapter(FitnessDataTarget):
    def __init__(self, service: AppleHealthService) -> None:
        self._service = service

    def get_normalized_activity(self) -> NormalizedActivity:
        raw = self._service.get_step_and_calorie_data()
        return NormalizedActivity(raw["steps"], raw["active_kcal"], "AppleHealth")


class StravaAdapter(FitnessDataTarget):
    STEP_LENGTH_M = 0.762  # ortalama adim uzunlugu ile mesafeden adim tahmini

    def __init__(self, service: StravaService) -> None:
        self._service = service

    def get_normalized_activity(self) -> NormalizedActivity:
        raw = self._service.fetch_latest_activity()
        steps = round(raw["distance_m"] / self.STEP_LENGTH_M)
        return NormalizedActivity(steps, int(raw["calories"]), "Strava")


class GarminAdapter(FitnessDataTarget):
    def __init__(self, service: GarminConnectService) -> None:
        self._service = service

    def get_normalized_activity(self) -> NormalizedActivity:
        raw = self._service.get_daily_summary()
        return NormalizedActivity(raw["totalSteps"], raw["activeKilocalories"], "Garmin")


class FitbitAdapter(FitnessDataTarget):
    def __init__(self, service: FitbitService) -> None:
        self._service = service

    def get_normalized_activity(self) -> NormalizedActivity:
        summary = self._service.get_daily_activity()["summary"]
        return NormalizedActivity(summary["steps"], summary["activityCalories"], "Fitbit")


class CsvActivityAdapter(FitnessDataTarget):
    """CSV'deki en son satiri normalize eder; metin -> int donusumunu ve dogrulamayi yapar."""

    REQUIRED = ("steps", "active_kcal")

    def __init__(self, export: CsvActivityExport) -> None:
        self._export = export

    def get_normalized_activity(self) -> NormalizedActivity:
        rows = self._export.read_rows()
        if not rows:
            raise ValueError("CSV dosyasinda veri satiri yok.")
        row = rows[-1]
        for col in self.REQUIRED:
            if col not in row or row[col] is None or not row[col].strip():
                raise ValueError(f"CSV'de '{col}' sutunu eksik veya bos.")
        try:
            steps, kcal = int(row["steps"]), int(row["active_kcal"])
        except ValueError:
            raise ValueError("CSV'de adim ve kalori degerleri tam sayi olmalidir.") from None
        if steps < 0 or kcal < 0:
            raise ValueError("CSV'de negatif deger olamaz.")
        return NormalizedActivity(steps, kcal, "CSV")


class SupplementAPIAdapter(SupplementCatalogTarget):
    def __init__(self, api: ExternalSupplementAPI) -> None:
        self._api = api

    def get_supplement_info(self) -> SupplementInfo:
        raw = self._api.fetch_vendor_data()
        return SupplementInfo(raw["supp_name"], raw["dosage_mg"] / 1000)  # mg -> g


class ActivityAggregator:
    """Client: kaynak sayisindan bagimsiz, yalnizca Target arayuzunu bilir."""

    def __init__(self, sources: list[FitnessDataTarget]) -> None:
        self._sources = list(sources)

    def collect(self) -> list[NormalizedActivity]:
        return [s.get_normalized_activity() for s in self._sources]

    def total_burned_calories(self) -> int:
        return sum(a.burned_calories for a in self.collect())

    def consolidate(self) -> NormalizedActivity:
        """Kaynaklar AYNI gunu raporladigi icin toplam degil ortalama alinir (cift sayimi onler)."""
        acts = self.collect()
        if not acts:
            raise ValueError("Birlestirilecek aktivite kaynagi yok.")
        n = len(acts)
        return NormalizedActivity(round(sum(a.daily_steps for a in acts) / n),
                                  round(sum(a.burned_calories for a in acts) / n),
                                  "+".join(a.source for a in acts))
