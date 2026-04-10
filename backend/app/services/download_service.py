from __future__ import annotations

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from ..config import ConfigManager


class DownloadService:
    def __init__(self, config_manager: ConfigManager) -> None:
        self.config_manager = config_manager

    def get_zip_path(self, job_id: str) -> Path:
        temp_dir = self.config_manager.resolve_path(self.config_manager.config.temp_dir)
        zip_dir = temp_dir / "zips"
        zip_dir.mkdir(parents=True, exist_ok=True)
        return zip_dir / f"{job_id}.zip"

    def build_zip(self, job_id: str, manifest_path: Path, image_paths: list[Path]) -> Path:
        zip_path = self.get_zip_path(job_id)
        with ZipFile(zip_path, "w", compression=ZIP_DEFLATED) as archive:
            archive.write(manifest_path, arcname="manifest.json")
            for image_path in image_paths:
                archive.write(image_path, arcname=image_path.name)
        return zip_path
