from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image

from ..config import ConfigManager


class FileService:
    def __init__(self, config_manager: ConfigManager) -> None:
        self.config_manager = config_manager

    def get_job_output_dir(self, job_id: str) -> Path:
        output_root = self.config_manager.resolve_path(self.config_manager.config.output_dir)
        path = output_root / job_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save_image_bytes(self, job_id: str, filename: str, image_bytes: bytes, output_format: str) -> Path:
        target_dir = self.get_job_output_dir(job_id)
        target_path = target_dir / filename
        if output_format == "png":
            target_path.write_bytes(image_bytes)
            return target_path

        image = Image.open(BytesIO(image_bytes)).convert("RGB")
        image.save(target_path, format="JPEG", quality=95)
        return target_path

    def write_manifest(self, job_id: str, payload: dict[str, Any]) -> Path:
        manifest_path = self.get_job_output_dir(job_id) / "manifest.json"
        manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return manifest_path
