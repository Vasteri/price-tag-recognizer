import logging
import time

import httpx

from .config import OCR_RETRIES, OCR_TIMEOUT, OCR_URL

logger = logging.getLogger(__name__)


class OCRServiceError(RuntimeError):
    pass


def _response_detail(response: httpx.Response) -> str:
    try:
        payload = response.json()
        if isinstance(payload, dict) and payload.get("detail"):
            return str(payload["detail"])[:300]
    except ValueError:
        pass
    return response.text[:300]


class OCRClient:
    def __init__(
        self,
        base_url: str = OCR_URL,
        timeout: float = OCR_TIMEOUT,
        retries: int = OCR_RETRIES,
    ):
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=httpx.Timeout(timeout, connect=min(5.0, timeout)),
        )
        self._retries = max(0, retries)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def close(self):
        self._client.close()

    def predict_paths(self, paths: list[str]) -> list[list[str] | None]:
        if not paths:
            return []

        last_error: Exception | None = None
        for attempt in range(self._retries + 1):
            try:
                response = self._client.post("/ocr/predict", json={"paths": paths})
            except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
                last_error = exc
            except httpx.TimeoutException as exc:
                raise OCRServiceError(f"OCR service timed out: {exc}") from exc
            except httpx.HTTPError as exc:
                raise OCRServiceError(f"OCR request failed: {exc}") from exc
            else:
                if 200 <= response.status_code < 300:
                    return self._parse_response(response, expected=len(paths))
                if response.status_code >= 500:
                    last_error = OCRServiceError(
                        f"OCR service returned {response.status_code}: "
                        f"{_response_detail(response)}"
                    )
                else:
                    raise OCRServiceError(
                        f"OCR service returned {response.status_code}: "
                        f"{_response_detail(response)}"
                    )

            if attempt < self._retries:
                logger.warning(
                    "ocr.request_retry attempt=%d error=%s",
                    attempt + 1,
                    last_error,
                )
                time.sleep(1.0)

        raise OCRServiceError(
            f"OCR request failed after {self._retries + 1} attempts: {last_error}"
        )

    def _parse_response(
        self,
        response: httpx.Response,
        expected: int,
    ) -> list[list[str] | None]:
        try:
            payload = response.json()
        except ValueError as exc:
            raise OCRServiceError("OCR service returned invalid JSON") from exc

        results = payload.get("results") if isinstance(payload, dict) else None
        if not isinstance(results, list) or len(results) != expected:
            raise OCRServiceError("OCR service returned a malformed response")

        normalized: list[list[str] | None] = []
        for item in results:
            texts = item.get("texts") if isinstance(item, dict) else None
            normalized.append(list(texts) if texts else None)
        return normalized
