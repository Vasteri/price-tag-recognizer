import logging
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException
from PIL import Image, ImageOps
from pydantic import BaseModel, Field

from .config import (
    ENABLE_OCR,
    OCR_ALLOWED_ROOT,
    OCR_ALLOWED_SUFFIXES,
    OCR_MAX_BATCH_SIZE,
)

logger = logging.getLogger(__name__)


class OCRPredictionRequest(BaseModel):
    paths: list[str] = Field(default_factory=list)


class OCRResultResponse(BaseModel):
    texts: list[str]
    confidences: list[float]


class OCRPredictResponse(BaseModel):
    results: list[OCRResultResponse]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.ocr_service = None
    app.state.ocr_lock = threading.Lock()
    if ENABLE_OCR:
        from .ocr import OCRService

        logger.info("ocr.model.loading")
        app.state.ocr_service = OCRService()
        logger.info("ocr.model.loaded")
    else:
        logger.info("ocr.disabled")
    yield
    app.state.ocr_service = None


app = FastAPI(title="OCR Service", lifespan=lifespan)


def _resolve_allowed_path(raw_path: str) -> Path:
    try:
        path = Path(raw_path).resolve(strict=True)
    except (FileNotFoundError, OSError) as exc:
        raise HTTPException(status_code=400, detail="Файл не найден") from exc

    if not path.is_relative_to(OCR_ALLOWED_ROOT):
        raise HTTPException(status_code=400, detail="Путь вне разрешённого каталога")
    if not path.is_file():
        raise HTTPException(status_code=400, detail="Путь не является файлом")
    if path.suffix.lower() not in OCR_ALLOWED_SUFFIXES:
        raise HTTPException(status_code=400, detail="Неподдерживаемый формат изображения")
    return path


def _load_image(path: Path) -> np.ndarray:
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
        return np.array(image)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    if not ENABLE_OCR:
        return HealthResponse(status="disabled", model_loaded=False)
    loaded = getattr(app.state, "ocr_service", None) is not None
    return HealthResponse(status="ok" if loaded else "starting", model_loaded=loaded)


@app.post("/ocr/predict", response_model=OCRPredictResponse)
def predict(request: OCRPredictionRequest) -> OCRPredictResponse:
    service = getattr(app.state, "ocr_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="OCR выключен")

    if len(request.paths) > OCR_MAX_BATCH_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"Слишком много изображений в запросе (максимум {OCR_MAX_BATCH_SIZE})",
        )
    if not request.paths:
        return OCRPredictResponse(results=[])

    paths = [_resolve_allowed_path(raw_path) for raw_path in request.paths]
    images = []
    for path in paths:
        try:
            images.append(_load_image(path))
        except Exception as exc:
            logger.warning("ocr.image_error path=%s error=%s", path.name, type(exc).__name__)
            raise HTTPException(status_code=400, detail="Не удалось открыть изображение") from exc

    started = time.monotonic()
    try:
        with app.state.ocr_lock:
            raw_results = service.predict(images)
    except Exception as exc:
        logger.exception("ocr.inference_error")
        raise HTTPException(status_code=500, detail="Ошибка OCR") from exc

    results = [
        OCRResultResponse(
            texts=list(result.texts or []),
            confidences=[float(score) for score in (result.confidences or [])],
        )
        for result in raw_results
    ]
    logger.info(
        "ocr.predict count=%d duration_sec=%.3f",
        len(paths),
        round(time.monotonic() - started, 3),
    )
    return OCRPredictResponse(results=results)
