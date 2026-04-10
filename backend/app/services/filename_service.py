from __future__ import annotations

import os
import re
from pathlib import Path

from ..models.schemas import GenerationSettings, ParsedItem


WINDOWS_ILLEGAL_CHARS = re.compile(r'[<>:"/\\|?*]+')


class FilenameService:
    def sanitize_stem(self, stem: str) -> str:
        cleaned = WINDOWS_ILLEGAL_CHARS.sub("-", stem).strip().strip(".")
        cleaned = re.sub(r"\s+", "-", cleaned)
        return cleaned or "task"

    def normalize_item_filenames(
        self,
        items: list[ParsedItem],
        settings: GenerationSettings,
    ) -> list[ParsedItem]:
        ext = settings.output_format
        seen: dict[str, int] = {}
        normalized: list[ParsedItem] = []

        for item in items:
            raw_filename = item.filename.strip()
            if raw_filename:
                source = Path(raw_filename)
                stem = source.stem or source.name
                normalized_ext = ext
            else:
                stem = f"task-{item.index:04d}"
                normalized_ext = ext

            safe_stem = self.sanitize_stem(stem)
            candidate_index = 0
            final_name = f"{safe_stem}.{normalized_ext}"
            while final_name in seen:
                candidate_index += 1
                final_name = f"{safe_stem}_{candidate_index}.{normalized_ext}"
            seen[final_name] = 1

            item_copy = item.model_copy(deep=True) if hasattr(item, "model_copy") else item.copy(deep=True)
            item_copy.filename = final_name
            normalized.append(item_copy)
        return normalized

    def build_image_filename(self, item_filename: str, image_index: int, total_images: int, output_format: str) -> str:
        stem, _ = os.path.splitext(item_filename)
        if total_images == 1:
            return f"{stem}.{output_format}"
        return f"{stem}__{image_index:02d}.{output_format}"
