from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


JobStatus = Literal["queued", "running", "completed", "partial_success", "failed", "cancelled"]
ItemStatus = Literal["queued", "running", "completed", "partial_success", "failed", "cancelled"]
ImageStatus = Literal["queued", "running", "completed", "failed", "cancelled"]
AspectRatio = Literal["1:1", "4:3", "3:4", "16:9", "9:16", "custom"]
SeedMode = Literal["random", "fixed", "incremental"]
OutputFormat = Literal["png", "jpg"]


class GenerationSettings(BaseModel):
    images_per_prompt: int = 1
    aspect_ratio: AspectRatio = "4:3"
    width: int = 1024
    height: int = 768
    steps: int = 8
    seed_mode: SeedMode = "random"
    base_seed: int | None = None
    output_format: OutputFormat = "png"
    filename_prefix: str = "z-image-batch"
    continue_on_item_error: bool = True
    avoid_text: bool = True
    avoid_watermark: bool = True
    avoid_brand_logo: bool = True
    avoid_ui_elements: bool = True
    avoid_border: bool = True


class ParsedItem(BaseModel):
    index: int
    filename: str = ""
    subject_prompt: str = ""
    is_valid: bool = True
    validation_errors: list[str] = Field(default_factory=list)


class PreviewItem(ParsedItem):
    assembled_prompt: str = ""
    applied_constraints: list[str] = Field(default_factory=list)


class JobInputItem(BaseModel):
    filename: str = ""
    subject_prompt: str = ""


class ParserParseRequest(BaseModel):
    raw_text: str = ""


class ParserParseResponse(BaseModel):
    items: list[ParsedItem] = Field(default_factory=list)


class JobPreviewRequest(BaseModel):
    items: list[JobInputItem] = Field(default_factory=list)
    settings: GenerationSettings


class JobPreviewResponse(BaseModel):
    items: list[PreviewItem] = Field(default_factory=list)


class CreateJobRequest(BaseModel):
    items: list[JobInputItem] = Field(default_factory=list)
    settings: GenerationSettings


class CreateJobResponse(BaseModel):
    job_id: str
    status: JobStatus


class ImageAsset(BaseModel):
    image_id: str
    filename: str
    status: ImageStatus
    seed: int | None = None
    width: int | None = None
    height: int | None = None
    format: OutputFormat | None = None
    path: str | None = None
    preview_url: str | None = None
    download_url: str | None = None
    comfy_prompt_id: str | None = None
    error_message: str | None = None
    created_at: str | None = None
    finished_at: str | None = None


class JobItem(BaseModel):
    item_id: str
    index: int
    filename: str
    subject_prompt: str
    assembled_prompt: str
    applied_constraints: list[str] = Field(default_factory=list)
    status: ItemStatus
    error_message: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    images: list[ImageAsset] = Field(default_factory=list)


class JobProgress(BaseModel):
    total_items: int = 0
    completed_items: int = 0
    failed_items: int = 0
    total_images: int = 0
    completed_images: int = 0
    failed_images: int = 0


class JobDetail(BaseModel):
    job_id: str
    status: JobStatus
    cancel_requested: bool = False
    progress: JobProgress = Field(default_factory=JobProgress)
    settings: GenerationSettings
    items: list[JobItem] = Field(default_factory=list)
    download_url: str | None = None
    can_download: bool = False
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None
    error_message: str | None = None
    current_item_id: str | None = None
    current_image_id: str | None = None


class JobListItem(BaseModel):
    job_id: str
    status: JobStatus
    cancel_requested: bool = False
    created_at: str
    finished_at: str | None = None
    total_items: int = 0
    completed_items: int = 0
    failed_items: int = 0
    completed_images: int = 0


class JobListResponse(BaseModel):
    items: list[JobListItem] = Field(default_factory=list)
    page: int = 1
    page_size: int = 20
    total: int = 0


class NodeMapping(BaseModel):
    prompt_node_id: str = "57:27"
    ksampler_node_id: str = "57:3"
    latent_node_id: str = "57:13"
    save_node_id: str = "9"


class SystemConfig(BaseModel):
    comfyui_base_url: str = "http://127.0.0.1:8188"
    workflow_path: str = "./image_z_image_turbo.json"
    output_dir: str = "./backend/outputs"
    temp_dir: str = "./backend/temp"
    job_store: str = "./backend/data/jobs.sqlite"
    node_mapping: NodeMapping = Field(default_factory=NodeMapping)
    defaults: GenerationSettings = Field(default_factory=GenerationSettings)


class HealthResponse(BaseModel):
    ok: bool
    config_loaded: bool
    workflow_valid: bool
    comfyui_reachable: bool
    checked_at: str
    message: str


class TestComfyUIResponse(BaseModel):
    ok: bool
    message: str
    base_url: str


class DeleteJobResponse(BaseModel):
    success: bool
    removed_files: bool
    removed_output_dir: str | None = None

