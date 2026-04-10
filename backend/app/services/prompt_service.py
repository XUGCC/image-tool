from __future__ import annotations

from ..models.schemas import GenerationSettings


CONSTRAINT_MAPPING = [
    ("avoid_text", "无文字"),
    ("avoid_watermark", "无水印"),
    ("avoid_brand_logo", "无品牌logo"),
    ("avoid_ui_elements", "无UI元素"),
    ("avoid_border", "无边框"),
]


class PromptService:
    def normalize_subject_prompt(self, subject_prompt: str) -> str:
        parts = [segment.strip() for segment in subject_prompt.replace("\r", "\n").split("\n") if segment.strip()]
        return " ".join(parts).strip()

    def get_applied_constraints(self, subject_prompt: str, settings: GenerationSettings) -> list[str]:
        normalized_prompt = self.normalize_subject_prompt(subject_prompt)
        constraints: list[str] = []
        for field_name, phrase in CONSTRAINT_MAPPING:
            if getattr(settings, field_name) and phrase not in normalized_prompt:
                constraints.append(phrase)
        return constraints

    def assemble_prompt(self, subject_prompt: str, settings: GenerationSettings) -> tuple[str, list[str]]:
        normalized_prompt = self.normalize_subject_prompt(subject_prompt)
        if not normalized_prompt:
            return "", []
        constraints = self.get_applied_constraints(normalized_prompt, settings)
        parts = [normalized_prompt, *constraints]
        return "，".join(parts), constraints

