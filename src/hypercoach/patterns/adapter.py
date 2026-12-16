"""ADAPTER kalıbı (yapısal): farklı dış servis verilerinin iç formata dönüştürülmesi.

Problem: Apple Health, Strava ve takviye veritabanı farklı alan adları/birimler sunar.
İş mantığının her servise özel kod içermesi yerine, her servis ortak bir hedef arayüze
uyarlanır (Object Adapter: composition).

Roller:
  Target   -> FitnessDataTarget, SupplementCatalogTarget (ABC)
  Adaptee  -> AppleHealthService, StravaService, GarminConnectService, FitbitService,
              CsvActivityExport, ExternalSupplementAPI
  Adapter  -> AppleHealthAdapter, StravaAdapter, GarminAdapter, FitbitAdapter,
              CsvActivityAdapter, SupplementAPIAdapter
  Client   -> ActivityAggregator

NormalizedActivity.burned_calories her zaman AKTİF kalori (bazal metabolizma hariç) demektir;
bu yüzden Fitbit'in toplam 'caloriesOut' değeri değil 'activityCalories' alanı kullanılır.
Garmin, Fitbit ve Strava servisleri bu projede sabit veri döndüren simülasyonlardır.
"""
from __future__ import annotations

import csv
import io
from abc import ABC, abstractmethod

from ..models import NormalizedActivity, SupplementInfo

# ---------------- Adaptee'ler (dış servisleri taklit eden sınıflar) ----------------


class AppleHealthService:
    def get_step_and_calorie_data(self) -> dict:
        return {"steps": 10450, "active_kcal": 480}


class StravaService:
    """Adım değil mesafe (metre) ve 'calories' alanını döndürür."""

    def fetch_latest_activity(self) -> dict:
        return {"distance_m": 5200.0, "calories": 410, "moving_time_s": 1800}


class GarminConnectService:
    def get_daily_summary(self) -> dict:
        return {"totalSteps": 9800, "activeKilocalories": 520}


class FitbitService:
    """İç içe (nested) JSON döndürür; 'caloriesOut' bazal dahil toplam kaloridir."""

    def get_daily_activity(self) -> dict:
        return {"summary": {"steps": 8700, "caloriesOut": 2400, "activityCalories": 610}}


class CsvActivityExport:
    """Kullanıcının elle aktardığı CSV (başlık: date,steps,active_kcal) - tüm değerler metindir."""

    def __init__(self, text: str) -> None:
        self._text = text

    def read_rows(self) -> list[dict[str, str]]:
        return list(csv.DictReader(io.StringIO(self._text.strip())))


class ExternalSupplementAPI:
    def fetch_vendor_data(self) -> dict:
        return {"supp_name": "Creatine Monohydrate", "dosage_mg": 5000}


# ---------------- Target arayüzleri ----------------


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
    STEP_LENGTH_M = 0.762  # ortalama adım uzunluğu ile mesafeden adım tahmini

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
    """CSV'deki en son satırı normalize eder; metin -> int dönüşümünü ve doğrulamayı yapar."""

    REQUIRED = ("steps", "active_kcal")

    def __init__(self, export: CsvActivityExport) -> None:
        self._export = export

    def get_normalized_activity(self) -> NormalizedActivity:
        rows = self._export.read_rows()
        if not rows:
            raise ValueError("CSV dosyasında veri satırı yok.")
        row = rows[-1]
        for col in self.REQUIRED:
            if col not in row or row[col] is None or not row[col].strip():
                raise ValueError(f"CSV'de '{col}' sütunu eksik veya boş.")
        try:
            steps, kcal = int(row["steps"]), int(row["active_kcal"])
        except ValueError:
            raise ValueError("CSV'de adım ve kalori değerleri tam sayı olmalıdır.") from None
        if steps < 0 or kcal < 0:
            raise ValueError("CSV'de negatif değer olamaz.")
        return NormalizedActivity(steps, kcal, "CSV")


class SupplementAPIAdapter(SupplementCatalogTarget):
    def __init__(self, api: ExternalSupplementAPI) -> None:
        self._api = api

    def get_supplement_info(self) -> SupplementInfo:
        raw = self._api.fetch_vendor_data()
        return SupplementInfo(raw["supp_name"], raw["dosage_mg"] / 1000)  # mg -> g


class ActivityAggregator:
    """Client: kaynak sayısından bağımsız, yalnızca Target arayüzünü bilir."""

    def __init__(self, sources: list[FitnessDataTarget]) -> None:
        self._sources = list(sources)

    def collect(self) -> list[NormalizedActivity]:
        return [s.get_normalized_activity() for s in self._sources]

    def total_burned_calories(self) -> int:
        return sum(a.burned_calories for a in self.collect())

    def consolidate(self) -> NormalizedActivity:
        """Kaynaklar AYNI günü raporladığı için toplam değil ortalama alınır (çift sayımı önler)."""
        acts = self.collect()
        if not acts:
            raise ValueError("Birleştirilecek aktivite kaynağı yok.")
        n = len(acts)
        return NormalizedActivity(round(sum(a.daily_steps for a in acts) / n),
                                  round(sum(a.burned_calories for a in acts) / n),
                                  "+".join(a.source for a in acts))
