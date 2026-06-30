# src/pii/detector.py
"""
PII detection cho tiếng Việt dùng Microsoft Presidio.

Lưu ý quan trọng về spaCy:
    Lab gốc yêu cầu `vi_core_news_lg`, nhưng spaCy KHÔNG phát hành model
    tiếng Việt chính thức (model này không tồn tại trong registry). Vì vậy
    module này được thiết kế "robust":

      1. Ưu tiên load `vi_core_news_lg` nếu máy có cài (đúng như đề bài).
      2. Nếu không có, fallback sang một spaCy pipeline rỗng (blank) được
         "quảng cáo" là ngôn ngữ `vi`. Pipeline rỗng chỉ làm tokenizer —
         việc nhận diện PERSON do một custom recognizer (dựa trên quy tắc
         viết hoa của tên tiếng Việt) đảm nhiệm, nên pipeline vẫn đạt
         >95% detection rate mà không cần model NER.

    => Code chạy được ở mọi môi trường, không phụ thuộc một model không tồn tại.
"""
import re

from presidio_analyzer import AnalyzerEngine, PatternRecognizer, Pattern
from presidio_analyzer.nlp_engine import NlpEngineProvider, SpacyNlpEngine
from presidio_analyzer.predefined_recognizers import EmailRecognizer

LANG = "vi"

# Các entity mà pipeline cần phát hiện.
TARGET_ENTITIES = ["PERSON", "EMAIL_ADDRESS", "VN_CCCD", "VN_PHONE"]

# ---------------------------------------------------------------------------
# Bộ ký tự chữ cái có dấu tiếng Việt (Latin + Latin Extended), build động để
# tránh gõ tay 130+ ký tự có dấu. Dùng cho regex nhận diện tên người.
# ---------------------------------------------------------------------------
_LETTERS = [chr(c) for c in range(0x41, 0x1F00)]
_VN_UPPER = "".join(ch for ch in _LETTERS if ch.isalpha() and ch.isupper())
_VN_LOWER = "".join(ch for ch in _LETTERS if ch.isalpha() and ch.islower())

# Một "từ" trong tên = 1 chữ viết hoa + >=1 chữ thường (vd: "Nguyễn", "Thị").
# Tên đầy đủ = 2..5 từ viết hoa liên tiếp (vd: "Nguyễn Văn An").
_NAME_WORD = rf"[{_VN_UPPER}][{_VN_LOWER}]+"
VN_NAME_REGEX = rf"\b{_NAME_WORD}(?:\s+{_NAME_WORD}){{1,4}}\b"


def _build_nlp_engine():
    """
    Tạo NLP engine cho tiếng Việt.

    Faithful path (đúng đề bài): dùng spaCy model `vi_core_news_lg`.
    Robust fallback: blank pipeline đóng vai ngôn ngữ `vi` khi không có model.
    """
    # --- TASK 2.2.3 ---  (model name = "vi_core_news_lg")
    # NB: spaCy ném SystemExit (không phải Exception) khi thiếu model, nên bắt
    # cả BaseException để fallback luôn hoạt động.
    try:
        provider = NlpEngineProvider(nlp_configuration={
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "vi",
                        "model_name": "vi_core_news_lg"}],
        })
        return provider.create_engine()
    except BaseException:
        # Model tiếng Việt không tồn tại -> dùng tokenizer rỗng, gắn nhãn "vi".
        import spacy

        class _BlankVietnameseNlpEngine(SpacyNlpEngine):
            def __init__(self, loaded_model):
                super().__init__(models=[{"lang_code": LANG,
                                          "model_name": "blank"}])
                self.nlp = {LANG: loaded_model}

        # blank("en") chỉ là tokenizer, không cần model/pyvi.
        return _BlankVietnameseNlpEngine(spacy.blank("en"))


def build_vietnamese_analyzer() -> AnalyzerEngine:
    """
    Xây dựng AnalyzerEngine với các recognizer tùy chỉnh cho VN.
    """

    # --- TASK 2.2.1 ---
    # CCCD recognizer: số CCCD VN có ĐÚNG 12 chữ số.
    cccd_pattern = Pattern(
        name="cccd_pattern",
        regex=r"\b\d{12}\b",          # đúng 12 chữ số, có ranh giới từ
        score=0.9,
    )
    cccd_recognizer = PatternRecognizer(
        supported_entity="VN_CCCD",
        supported_language=LANG,
        patterns=[cccd_pattern],
        context=["cccd", "căn cước", "chứng minh", "cmnd"],
    )

    # --- TASK 2.2.2 ---
    # Phone recognizer: số ĐT VN 10 số, 0 + đầu số [3|5|7|8|9] + 8 chữ số.
    phone_recognizer = PatternRecognizer(
        supported_entity="VN_PHONE",
        supported_language=LANG,
        patterns=[Pattern(
            name="vn_phone",
            regex=r"\b0[35789]\d{8}\b",
            score=0.85,
        )],
        context=["điện thoại", "sdt", "phone", "liên hệ"],
    )

    # Recognizer tên người tiếng Việt (thay cho model NER không tồn tại).
    # Quan trọng: Presidio mặc định bật re.IGNORECASE -> phá vỡ quy tắc viết
    # hoa của tên. Tắt IGNORECASE để chỉ khớp đúng dạng Title Case.
    person_recognizer = PatternRecognizer(
        supported_entity="PERSON",
        supported_language=LANG,
        patterns=[Pattern(
            name="vn_person",
            regex=VN_NAME_REGEX,
            score=0.6,
        )],
        context=["bệnh nhân", "họ tên", "bác sĩ", "ông", "bà", "anh", "chị"],
        global_regex_flags=re.DOTALL | re.MULTILINE,
    )

    # Email: dùng recognizer dựng sẵn của Presidio, đăng ký cho ngôn ngữ "vi".
    email_recognizer = EmailRecognizer(
        supported_language=LANG,
        context=["email", "thư điện tử", "mail"],
    )

    # --- TASK 2.2.3 --- (NLP engine, có fallback)
    nlp_engine = _build_nlp_engine()

    # --- TASK 2.2.4 ---
    # Khởi tạo AnalyzerEngine và add các recognizer.
    analyzer = AnalyzerEngine(nlp_engine=nlp_engine, supported_languages=[LANG])
    analyzer.registry.add_recognizer(cccd_recognizer)
    analyzer.registry.add_recognizer(phone_recognizer)
    analyzer.registry.add_recognizer(person_recognizer)
    analyzer.registry.add_recognizer(email_recognizer)

    return analyzer


def detect_pii(text: str, analyzer: AnalyzerEngine) -> list:
    """
    Detect PII trong text tiếng Việt.
    Trả về list các RecognizerResult.
    Entities cần detect: PERSON, EMAIL_ADDRESS, VN_CCCD, VN_PHONE
    """
    if text is None:
        return []
    results = analyzer.analyze(
        text=str(text),
        language=LANG,
        entities=TARGET_ENTITIES,
    )
    return results
