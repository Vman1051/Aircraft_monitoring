from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = PROJECT_ROOT / "models"
DEFAULT_MODEL_PATH = MODELS_DIR / "fd001_rul_model.joblib"
DEGRADATION_MODEL_PATH = MODELS_DIR / "fd001_degradation_model.joblib"

BASELINE_MODEL_NAME = "baseline_fd001_cycle_trend"
BASELINE_MODEL_VERSION = "0.1.0"

ML_MODEL_NAME = "sklearn_fd001_gradient_boosting"
ML_MODEL_VERSION = "0.2.0"

DEGRADATION_MODEL_NAME = "sklearn_fd001_degradation_forecaster"
DEGRADATION_MODEL_VERSION = "0.1.0"
