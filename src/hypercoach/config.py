"""SINGLETON kalıbı: ConfigurationManager.

Problem: Fizyolojik eşikler (RIR eşiği, deload oranı, kreatin dozu, protein/kg ...)
uygulamanın tüm modüllerinde aynı değerlerle kullanılmalıdır. Her modül kendi kopyasını
oluşturursa bir modülde yapılan değişiklik diğerlerine yansımaz ve tutarsız öneriler
üretilir. Tek ve global erişilebilir bir örnek bu tutarlılığı garanti eder.

Roller: Singleton = ConfigurationManager.
"""
from __future__ import annotations

import threading
from typing import Any, ClassVar, Optional

_DEFAULTS: dict[str, Any] = {
    "rir_increase_threshold": 3,      # RIR > 3 -> yük artır
    "increase_min_pct": 2.5,
    "increase_max_pct": 5.0,
    "deload_volume_factor": 0.90,     # hacim %10 düşürülür
    "creatine_daily_g": 5.0,
    "protein_g_per_kg": 2.0,
    "caffeine_mg_per_kg_min": 3.0,
    "caffeine_mg_per_kg_max": 6.0,
    "caffeine_lead_minutes": 45,
    "set_work_seconds": 40,           # bir setin ortalama çalışma süresi (süre tahmini için)
}


class ConfigurationManager:
    _instance: ClassVar[Optional["ConfigurationManager"]] = None
    _lock: ClassVar[threading.Lock] = threading.Lock()

    def __new__(cls) -> "ConfigurationManager":
        if cls._instance is None:
            with cls._lock:  # çift kontrollü kilitleme: çoklu thread güvenliği
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst._values = dict(_DEFAULTS)
                    cls._instance = inst
        return cls._instance

    def get(self, key: str) -> Any:
        try:
            return self._values[key]
        except KeyError:
            raise KeyError(f"Bilinmeyen konfigürasyon anahtarı: {key}") from None

    def set(self, key: str, value: Any) -> None:
        if key not in _DEFAULTS:
            raise KeyError(f"Bilinmeyen konfigürasyon anahtarı: {key}")
        self._values[key] = value

    def reset(self) -> None:
        """Varsayılanlara döner (testler için)."""
        self._values = dict(_DEFAULTS)
