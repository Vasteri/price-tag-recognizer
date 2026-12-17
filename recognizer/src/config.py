import os

from dotenv import load_dotenv

load_dotenv()

CELERY_NAME = os.getenv("CELERY_NAME", "backend")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "/shared/uploads")
RESULT_DIR = os.getenv("RESULT_DIR", "/shared/results")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://llama-cpp-server:8000/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "Qwen3-VL-2B-Instruct-GGUF")
ENABLE_OCR = os.getenv("ENABLE_OCR", "false").strip().lower() in {"1", "true", "yes", "on"}
OCR_URL = os.getenv("OCR_URL", "http://ocr-svc:8000").rstrip("/")
OCR_TIMEOUT = float(os.getenv("OCR_TIMEOUT", "120"))
OCR_RETRIES = int(os.getenv("OCR_RETRIES", "1"))
YOLO_MODEL = os.getenv("YOLO_MODEL", "/models/yolo-price-tag-detection.pt")
QR_MODEL = os.getenv("QR_MODEL", "/models/qrdet-n.pt")
QR_CONFIDENCE = float(os.getenv("QR_CONFIDENCE", "0.5"))
QR_DEVICE = os.getenv("QR_DEVICE", "cpu")
