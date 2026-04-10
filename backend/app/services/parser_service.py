from __future__ import annotations

import re

from ..models.schemas import JobInputItem, ParsedItem


SECTION_PATTERN = re.compile(r"^\d+\.\s+", re.MULTILINE)


class ParserService:
    def parse(self, raw_text: str) -> list[ParsedItem]:
        text = raw_text.strip()
        if not text:
            return []

        matches = list(SECTION_PATTERN.finditer(text))
        if not matches:
            cleaned = " ".join(line.strip() for line in text.splitlines() if line.strip())
            return [
                ParsedItem(
                    index=1,
                    filename="",
                    subject_prompt=cleaned,
                    is_valid=bool(cleaned),
                    validation_errors=[] if cleaned else ["主体描述不能为空"],
                )
            ]

        items: list[ParsedItem] = []
        for index, match in enumerate(matches):
            start = match.end()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            block = text[start:end].strip()
            lines = [line.strip() for line in block.splitlines() if line.strip()]
            filename = lines[0] if lines else ""
            subject_prompt = " ".join(lines[1:]).strip() if len(lines) > 1 else ""
            validation_errors = [] if subject_prompt else ["主体描述不能为空"]
            items.append(
                ParsedItem(
                    index=index + 1,
                    filename=filename,
                    subject_prompt=subject_prompt,
                    is_valid=not validation_errors,
                    validation_errors=validation_errors,
                )
            )
        return items

    def from_inputs(self, items: list[JobInputItem]) -> list[ParsedItem]:
        parsed_items: list[ParsedItem] = []
        for index, item in enumerate(items, start=1):
            subject_prompt = " ".join(part for part in item.subject_prompt.splitlines() if part.strip()).strip()
            validation_errors = [] if subject_prompt else ["主体描述不能为空"]
            parsed_items.append(
                ParsedItem(
                    index=index,
                    filename=item.filename.strip(),
                    subject_prompt=subject_prompt,
                    is_valid=not validation_errors,
                    validation_errors=validation_errors,
                )
            )
        return parsed_items

