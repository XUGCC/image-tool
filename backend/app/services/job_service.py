from __future__ import annotations

import asyncio
import json
import secrets
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import HTTPException

from ..config import ConfigManager, model_dump
from ..db.repository import JobRepository
from ..models.schemas import (
    CreateJobRequest,
    CreateJobResponse,
    DeleteJobResponse,
    GenerationSettings,
    ImageAsset,
    JobDetail,
    JobInputItem,
    JobItem,
    JobListItem,
    JobListResponse,
    JobProgress,
    JobStatus,
    PreviewItem,
)
from .comfy_client import ComfyUIClient
from .download_service import DownloadService
from .file_service import FileService
from .filename_service import FilenameService
from .parser_service import ParserService
from .prompt_service import PromptService
from .workflow_service import WorkflowService


ASPECT_RATIO_MAP = {
    "1:1": (1, 1),
    "4:3": (4, 3),
    "3:4": (3, 4),
    "16:9": (16, 9),
    "9:16": (9, 16),
}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def generate_job_id() -> str:
    return f"job_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(3)}"


def generate_item_id() -> str:
    return f"item_{uuid4().hex[:12]}"


def generate_image_id() -> str:
    return f"img_{uuid4().hex[:12]}"


def resolve_seed(settings: GenerationSettings, execution_index: int) -> int:
    if settings.seed_mode == "random":
        return secrets.randbelow(2**63 - 1) + 1
    if settings.seed_mode == "fixed":
        assert settings.base_seed is not None
        return settings.base_seed
    assert settings.base_seed is not None
    return settings.base_seed + execution_index - 1


def aggregate_item_status(image_statuses: list[str]) -> str:
    if not image_statuses:
        return "queued"
    if all(status == "completed" for status in image_statuses):
        return "completed"
    if all(status == "failed" for status in image_statuses):
        return "failed"
    if all(status == "cancelled" for status in image_statuses):
        return "cancelled"
    if any(status == "completed" for status in image_statuses):
        return "partial_success"
    if any(status == "failed" for status in image_statuses):
        return "partial_success"
    return "cancelled"


def aggregate_job_status(item_statuses: list[str], cancel_requested: bool) -> JobStatus:
    if cancel_requested:
        return "cancelled"
    if not item_statuses:
        return "failed"
    if all(status == "completed" for status in item_statuses):
        return "completed"
    if any(status in {"completed", "partial_success"} for status in item_statuses) and any(
        status in {"failed", "partial_success", "cancelled"} for status in item_statuses
    ):
        return "partial_success"
    if any(status == "failed" for status in item_statuses):
        return "failed"
    if any(status == "partial_success" for status in item_statuses):
        return "partial_success"
    return "cancelled"


class JobService:
    def __init__(
        self,
        config_manager: ConfigManager,
        repository: JobRepository,
        parser_service: ParserService,
        prompt_service: PromptService,
        filename_service: FilenameService,
        workflow_service: WorkflowService,
        comfy_client: ComfyUIClient,
        file_service: FileService,
        download_service: DownloadService,
    ) -> None:
        self.config_manager = config_manager
        self.repository = repository
        self.parser_service = parser_service
        self.prompt_service = prompt_service
        self.filename_service = filename_service
        self.workflow_service = workflow_service
        self.comfy_client = comfy_client
        self.file_service = file_service
        self.download_service = download_service
        self.queue: asyncio.Queue[str] = asyncio.Queue()
        self.worker_task: asyncio.Task[None] | None = None
        self.stop_event = asyncio.Event()
        self.current_job_id: str | None = None
        self.current_item_id: str | None = None
        self.current_image_id: str | None = None

    async def start(self) -> None:
        self.repository.init_db()
        self.repository.recover_interrupted_jobs("服务重启导致任务中断。", now_iso())
        self.worker_task = asyncio.create_task(self._worker_loop())

    async def stop(self) -> None:
        self.stop_event.set()
        if self.worker_task:
            self.worker_task.cancel()
            try:
                await self.worker_task
            except asyncio.CancelledError:
                pass

    def validate_settings(self, settings: GenerationSettings) -> GenerationSettings:
        if not 1 <= settings.images_per_prompt <= 9:
            raise HTTPException(status_code=422, detail="images_per_prompt 必须在 1 到 9 之间。")
        if not 1 <= settings.steps <= 50:
            raise HTTPException(status_code=422, detail="steps 必须在 1 到 50 之间。")
        if settings.width <= 0 or settings.height <= 0:
            raise HTTPException(status_code=422, detail="width 和 height 必须为正整数。")
        if settings.aspect_ratio != "custom":
            ratio_w, ratio_h = ASPECT_RATIO_MAP[settings.aspect_ratio]
            if settings.width * ratio_h != settings.height * ratio_w:
                raise HTTPException(status_code=422, detail="width/height 与 aspect_ratio 不一致。")
        if settings.seed_mode in {"fixed", "incremental"} and settings.base_seed is None:
            raise HTTPException(status_code=422, detail="固定或递增种子模式必须传 base_seed。")
        if settings.seed_mode == "random":
            settings = settings.model_copy(update={"base_seed": None}) if hasattr(settings, "model_copy") else settings.copy(update={"base_seed": None})
        if not settings.filename_prefix.strip():
            settings = settings.model_copy(update={"filename_prefix": "z-image-batch"}) if hasattr(settings, "model_copy") else settings.copy(update={"filename_prefix": "z-image-batch"})
        return settings

    def preview_items(self, items: list[JobInputItem], settings: GenerationSettings) -> list[PreviewItem]:
        active_settings = self.validate_settings(settings)
        parsed_items = self.parser_service.from_inputs(items)
        normalized_items = self.filename_service.normalize_item_filenames(parsed_items, active_settings)
        previews: list[PreviewItem] = []
        for item in normalized_items:
            assembled_prompt, constraints = self.prompt_service.assemble_prompt(item.subject_prompt, active_settings)
            previews.append(
                PreviewItem(
                    **model_dump(item),
                    assembled_prompt=assembled_prompt,
                    applied_constraints=constraints if item.is_valid else [],
                )
            )
        return previews

    async def create_job(self, request: CreateJobRequest) -> CreateJobResponse:
        previews = self.preview_items(request.items, request.settings)
        valid_items = [item for item in previews if item.is_valid]
        invalid_items = [item for item in previews if not item.is_valid]
        if invalid_items:
            raise HTTPException(status_code=422, detail=f"存在 {len(invalid_items)} 条无效任务，请修正后再提交。")
        if not valid_items:
            raise HTTPException(status_code=422, detail="没有可提交的有效任务。")

        job_id = generate_job_id()
        output_dir = str(self.file_service.get_job_output_dir(job_id))
        created_at = now_iso()
        settings = self.validate_settings(request.settings)

        self.repository.create_job(
            job_id=job_id,
            status="queued",
            created_at=created_at,
            settings_json=json.dumps(model_dump(settings), ensure_ascii=False),
            output_dir=output_dir,
        )

        item_rows: list[tuple[Any, ...]] = []
        image_rows: list[tuple[Any, ...]] = []
        for preview in valid_items:
            item_id = generate_item_id()
            item_rows.append(
                (
                    item_id,
                    job_id,
                    preview.index,
                    preview.filename,
                    preview.subject_prompt,
                    preview.assembled_prompt,
                    json.dumps(preview.applied_constraints, ensure_ascii=False),
                    "queued",
                    None,
                    None,
                    None,
                )
            )
            for image_index in range(1, settings.images_per_prompt + 1):
                image_rows.append(
                    (
                        generate_image_id(),
                        item_id,
                        image_index,
                        self.filename_service.build_image_filename(
                            preview.filename,
                            image_index,
                            settings.images_per_prompt,
                            settings.output_format,
                        ),
                        "queued",
                        None,
                        settings.width,
                        settings.height,
                        settings.output_format,
                        None,
                        None,
                        created_at,
                        None,
                        None,
                    )
                )

        self.repository.create_items(item_rows)
        self.repository.create_images(image_rows)
        await self.queue.put(job_id)
        return CreateJobResponse(job_id=job_id, status="queued")

    async def _worker_loop(self) -> None:
        while not self.stop_event.is_set():
            job_id = await self.queue.get()
            try:
                await self.execute_job(job_id)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001
                self.repository.update_job(job_id, status="failed", finished_at=now_iso(), error_message=str(exc))
            finally:
                self.queue.task_done()

    async def execute_job(self, job_id: str) -> None:
        job_row = self.repository.get_job(job_id)
        if not job_row:
            return

        settings = GenerationSettings(**json.loads(job_row["settings_json"]))
        self.current_job_id = job_id
        self.current_item_id = None
        self.current_image_id = None
        self.repository.update_job(job_id, status="running", started_at=now_iso(), error_message=None, download_ready=0)

        execution_index = 0
        item_rows = self.repository.get_items_for_job(job_id)
        try:
            for item_row in item_rows:
                job_snapshot = self.repository.get_job(job_id)
                if not job_snapshot:
                    return
                if job_snapshot["cancel_requested"]:
                    self.repository.update_item(item_row["item_id"], status="cancelled", finished_at=now_iso())
                    self.repository.cancel_pending_images_for_item(item_row["item_id"])
                    continue

                self.current_item_id = item_row["item_id"]
                self.repository.update_item(item_row["item_id"], status="running", started_at=now_iso(), error_message=None)

                image_rows = self.repository.get_images_for_item(item_row["item_id"])
                for image_row in image_rows:
                    latest_job = self.repository.get_job(job_id)
                    if latest_job and latest_job["cancel_requested"]:
                        self.repository.cancel_pending_images_for_item(item_row["item_id"])
                        break

                    execution_index += 1
                    self.current_image_id = image_row["image_id"]
                    self.repository.update_image(image_row["image_id"], status="running", error_message=None)

                    seed = resolve_seed(settings, execution_index)
                    comfy_prefix = (
                        f"{settings.filename_prefix}/{job_id}/{item_row['item_index']}_{image_row['image_index']}"
                    )
                    try:
                        workflow = self.workflow_service.build_workflow(
                            assembled_prompt=item_row["assembled_prompt"],
                            settings=settings,
                            seed=seed,
                            filename_prefix=comfy_prefix,
                        )
                        prompt_id = await self.comfy_client.submit_prompt(workflow)
                        self.repository.update_image(image_row["image_id"], comfy_prompt_id=prompt_id, seed=seed)
                        history_entry = await self.comfy_client.wait_for_history(prompt_id)
                        images = self.comfy_client.extract_images(history_entry)
                        if not images:
                            raise RuntimeError("ComfyUI history 中未找到输出图像。")
                        image_bytes = await self.comfy_client.download_image(images[0])
                        output_path = self.file_service.save_image_bytes(
                            job_id=job_id,
                            filename=image_row["filename"],
                            image_bytes=image_bytes,
                            output_format=settings.output_format,
                        )
                        self.repository.update_image(
                            image_row["image_id"],
                            status="completed",
                            seed=seed,
                            width=settings.width,
                            height=settings.height,
                            format=settings.output_format,
                            path=str(output_path),
                            finished_at=now_iso(),
                        )
                    except Exception as exc:  # noqa: BLE001
                        self.repository.update_image(
                            image_row["image_id"],
                            status="failed",
                            seed=seed,
                            width=settings.width,
                            height=settings.height,
                            format=settings.output_format,
                            finished_at=now_iso(),
                            error_message=str(exc),
                        )

                image_statuses = [row["status"] for row in self.repository.get_images_for_item(item_row["item_id"])]
                item_status = aggregate_item_status(image_statuses)
                image_errors = [
                    row["error_message"]
                    for row in self.repository.get_images_for_item(item_row["item_id"])
                    if row["error_message"]
                ]
                self.repository.update_item(
                    item_row["item_id"],
                    status=item_status,
                    finished_at=now_iso(),
                    error_message=image_errors[0] if image_errors else None,
                )

                if not settings.continue_on_item_error and item_status in {"failed", "partial_success"}:
                    self.repository.cancel_pending_after_item(job_id, item_row["item_index"])
                    break
        finally:
            job_snapshot = self.repository.get_job(job_id)
            item_statuses = [row["status"] for row in self.repository.get_items_for_job(job_id)]
            final_status = aggregate_job_status(item_statuses, bool(job_snapshot and job_snapshot["cancel_requested"]))
            self.repository.update_job(job_id, status=final_status, finished_at=now_iso())
            await self.rebuild_manifest(job_id)
            self.current_job_id = None
            self.current_item_id = None
            self.current_image_id = None

    async def rebuild_manifest(self, job_id: str) -> Path:
        detail = self.get_job_detail(job_id)
        payload = model_dump(detail)
        payload["download_url"] = None
        return self.file_service.write_manifest(job_id, payload)

    def get_job_detail(self, job_id: str) -> JobDetail:
        job_row = self.repository.get_job(job_id)
        if not job_row:
            raise HTTPException(status_code=404, detail="任务不存在。")

        settings = GenerationSettings(**json.loads(job_row["settings_json"]))
        item_rows = self.repository.get_items_for_job(job_id)
        job_items: list[JobItem] = []
        completed_items = 0
        failed_items = 0
        completed_images = 0
        failed_images = 0
        total_images = 0

        for item_row in item_rows:
            image_rows = self.repository.get_images_for_item(item_row["item_id"])
            images: list[ImageAsset] = []
            for image_row in image_rows:
                total_images += 1
                if image_row["status"] == "completed":
                    completed_images += 1
                if image_row["status"] == "failed":
                    failed_images += 1
                images.append(
                    ImageAsset(
                        image_id=image_row["image_id"],
                        filename=image_row["filename"],
                        status=image_row["status"],
                        seed=image_row["seed"],
                        width=image_row["width"],
                        height=image_row["height"],
                        format=image_row["format"],
                        path=image_row["path"],
                        preview_url=f"/api/files/{image_row['image_id']}/preview" if image_row["path"] else None,
                        download_url=f"/api/files/{image_row['image_id']}/download" if image_row["path"] else None,
                        comfy_prompt_id=image_row["comfy_prompt_id"],
                        error_message=image_row["error_message"],
                        created_at=image_row["created_at"],
                        finished_at=image_row["finished_at"],
                    )
                )

            if item_row["status"] == "completed":
                completed_items += 1
            if item_row["status"] == "failed":
                failed_items += 1

            job_items.append(
                JobItem(
                    item_id=item_row["item_id"],
                    index=item_row["item_index"],
                    filename=item_row["filename"],
                    subject_prompt=item_row["subject_prompt"],
                    assembled_prompt=item_row["assembled_prompt"],
                    applied_constraints=json.loads(item_row["applied_constraints_json"] or "[]"),
                    status=item_row["status"],
                    error_message=item_row["error_message"],
                    started_at=item_row["started_at"],
                    finished_at=item_row["finished_at"],
                    images=images,
                )
            )

        can_download = completed_images > 0
        return JobDetail(
            job_id=job_id,
            status=job_row["status"],
            cancel_requested=bool(job_row["cancel_requested"]),
            progress=JobProgress(
                total_items=len(job_items),
                completed_items=completed_items,
                failed_items=failed_items,
                total_images=total_images,
                completed_images=completed_images,
                failed_images=failed_images,
            ),
            settings=settings,
            items=job_items,
            download_url=f"/api/jobs/{job_id}/download" if can_download else None,
            can_download=can_download,
            created_at=job_row["created_at"],
            started_at=job_row["started_at"],
            finished_at=job_row["finished_at"],
            error_message=job_row["error_message"],
            current_item_id=self.current_item_id if self.current_job_id == job_id else None,
            current_image_id=self.current_image_id if self.current_job_id == job_id else None,
        )

    def list_jobs(self, page: int, page_size: int, status: str | None = None) -> JobListResponse:
        rows, total = self.repository.list_jobs(page, page_size, status)
        items = [
            JobListItem(
                job_id=row["job_id"],
                status=row["status"],
                cancel_requested=bool(row["cancel_requested"]),
                created_at=row["created_at"],
                finished_at=row["finished_at"],
                total_items=row["total_items"],
                completed_items=row["completed_items"],
                failed_items=row["failed_items"],
                completed_images=row["completed_images"],
            )
            for row in rows
        ]
        return JobListResponse(items=items, page=page, page_size=page_size, total=total)

    async def cancel_job(self, job_id: str) -> JobDetail:
        job_row = self.repository.get_job(job_id)
        if not job_row:
            raise HTTPException(status_code=404, detail="任务不存在。")
        if job_row["status"] in {"completed", "partial_success", "failed", "cancelled"}:
            return self.get_job_detail(job_id)
        self.repository.set_cancel_requested(job_id)
        self.repository.cancel_pending_after_item(job_id, 0)

        if self.current_job_id == job_id and self.current_item_id:
            self.repository.cancel_pending_images_for_item(self.current_item_id)

        try:
            await self.comfy_client.interrupt()
        except RuntimeError:
            pass

        try:
            await self.comfy_client.clear_queue()
        except RuntimeError:
            pass

        return self.get_job_detail(job_id)

    async def rerun_job(self, job_id: str) -> CreateJobResponse:
        detail = self.get_job_detail(job_id)
        items = [JobInputItem(filename=item.filename, subject_prompt=item.subject_prompt) for item in detail.items if item.subject_prompt.strip()]
        request = CreateJobRequest(items=items, settings=detail.settings)
        return await self.create_job(request)

    def get_image_path(self, image_id: str) -> Path:
        image_row = self.repository.get_image(image_id)
        if not image_row:
            raise HTTPException(status_code=404, detail="图片不存在。")
        if not image_row["path"]:
            raise HTTPException(status_code=404, detail="图片文件尚未生成。")
        path = Path(image_row["path"])
        if not path.exists():
            raise HTTPException(status_code=404, detail="图片文件不存在。")
        return path

    async def prepare_download(self, job_id: str) -> Path:
        detail = self.get_job_detail(job_id)
        if not detail.can_download:
            raise HTTPException(status_code=400, detail="当前任务没有可下载图片。")
        manifest_path = await self.rebuild_manifest(job_id)
        success_images = self.repository.get_successful_images_for_job(job_id)
        image_paths = [Path(row["path"]) for row in success_images if row["path"]]
        zip_path = self.download_service.build_zip(job_id, manifest_path, image_paths)
        self.repository.update_job(job_id, download_ready=1)
        return zip_path

    def delete_job(self, job_id: str, remove_files: bool) -> DeleteJobResponse:
        job_row = self.repository.get_job(job_id)
        if not job_row:
            raise HTTPException(status_code=404, detail="任务不存在。")
        if job_row["status"] in {"queued", "running"}:
            raise HTTPException(status_code=409, detail="运行中的任务不能删除，请先取消。")

        output_dir = job_row["output_dir"]
        zip_path = self.download_service.get_zip_path(job_id)
        self.repository.delete_job(job_id)
        if zip_path.exists():
            zip_path.unlink()
        removed_files = False
        if remove_files and output_dir:
            shutil.rmtree(output_dir, ignore_errors=True)
            removed_files = True
        return DeleteJobResponse(success=True, removed_files=removed_files, removed_output_dir=output_dir if removed_files else None)
