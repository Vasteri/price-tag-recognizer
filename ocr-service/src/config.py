import os
from pathlib import Path

ENABLE_OCR = os.getenv("ENABLE_OCR", "false").strip().lower() in {"1", "true", "yes", "on"}
OCR_ALLOWED_ROOT = Path(os.getenv("OCR_ALLOWED_ROOT", "/shared")).resolve()
OCR_MAX_BATCH_SIZE = int(os.getenv("OCR_MAX_BATCH_SIZE", "16"))
OCR_ALLOWED_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
