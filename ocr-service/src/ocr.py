from dataclasses import dataclass

from paddleocr import PaddleOCR


@dataclass(frozen=True)
class OCRResult:
    """
    Структура данных, содержащая результаты OCR-инференса для одного изображения.

    Attributes:
        texts (List[str]): Список распознанных текстовых строк.
        confidences (List[float]): Соответствующий список коэффициентов уверенности модели.
    """

    texts: list[str]
    confidences: list[float]


class OCRService:
    """
    Сервис для распознавания текста на изображениях с использованием PaddleOCR.

    Класс инкапсулирует логику инициализации моделей детектирования и
    распознавания текста, а также предоставляет методы для пакетной обработки изображений.
    """

    def __init__(
        self,
        text_detection_model_name="PP-OCRv5_mobile_det",
        text_recognition_model_name="cyrillic_PP-OCRv5_mobile_rec",
        use_doc_orientation_classify=True,
        use_doc_unwarping=True,
        use_textline_orientation=True,
        text_det_thresh=0.3,
        text_det_box_thresh=0.6,
        text_det_unclip_ratio=1.5,
        text_det_limit_side_len=960,
        enable_mkldnn=False,
    ):
        self._model = PaddleOCR(
            text_detection_model_name=text_detection_model_name,
            text_recognition_model_name=text_recognition_model_name,
            use_doc_orientation_classify=use_doc_orientation_classify,
            use_doc_unwarping=use_doc_unwarping,
            use_textline_orientation=use_textline_orientation,
            text_det_thresh=text_det_thresh,
            text_det_box_thresh=text_det_box_thresh,
            text_det_unclip_ratio=text_det_unclip_ratio,
            text_det_limit_side_len=text_det_limit_side_len,
            enable_mkldnn=enable_mkldnn,
        )

    def predict(self, crops) -> list[OCRResult]:
        results = self._model.predict(crops)
        return self._parse_results(results)

    def _parse_results(self, results) -> list[OCRResult]:
        parsed_results = []
        for result in results:
            texts = result.get("rec_texts", [])
            scores = result.get("rec_scores", [])
            parsed_results.append(OCRResult(texts=texts, confidences=scores))
        return parsed_results
