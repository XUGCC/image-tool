from backend.app.models.schemas import GenerationSettings, ParsedItem
from backend.app.services.filename_service import FilenameService
from backend.app.services.parser_service import ParserService
from backend.app.services.prompt_service import PromptService


def test_parser_can_split_numbered_blocks() -> None:
    service = ParserService()
    raw_text = """
1. food-30001-warm-water.jpg
透明玻璃杯中的温热白开水，桌面静物，轻微热气

2. food-30002-honey-water.jpg
透明杯中浅金色蜂蜜温水
""".strip()

    items = service.parse(raw_text)

    assert len(items) == 2
    assert items[0].filename == "food-30001-warm-water.jpg"
    assert items[0].subject_prompt == "透明玻璃杯中的温热白开水，桌面静物，轻微热气"
    assert items[1].filename == "food-30002-honey-water.jpg"
    assert items[1].is_valid is True


def test_prompt_assembly_deduplicates_constraints() -> None:
    settings = GenerationSettings(
        avoid_text=True,
        avoid_watermark=True,
        avoid_brand_logo=True,
        avoid_ui_elements=True,
        avoid_border=True,
    )
    service = PromptService()

    assembled, constraints = service.assemble_prompt("产品海报，无文字，纯净背景", settings)

    assert assembled == "产品海报，无文字，纯净背景，无水印，无品牌logo，无UI元素，无边框"
    assert constraints == ["无水印", "无品牌logo", "无UI元素", "无边框"]


def test_filename_service_normalizes_extension_and_duplicates() -> None:
    settings = GenerationSettings(output_format="jpg")
    service = FilenameService()
    items = [
        ParsedItem(index=1, filename="a.png", subject_prompt="x", is_valid=True, validation_errors=[]),
        ParsedItem(index=2, filename="a.png", subject_prompt="y", is_valid=True, validation_errors=[]),
        ParsedItem(index=3, filename="", subject_prompt="z", is_valid=True, validation_errors=[]),
    ]

    normalized = service.normalize_item_filenames(items, settings)

    assert normalized[0].filename == "a.jpg"
    assert normalized[1].filename == "a_1.jpg"
    assert normalized[2].filename == "task-0003.jpg"
