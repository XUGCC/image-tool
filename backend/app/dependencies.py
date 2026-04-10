from __future__ import annotations

from fastapi import HTTPException, Request

from .config import ConfigManager
from .db.repository import JobRepository
from .models.schemas import SystemConfig
from .services.comfy_client import ComfyUIClient
from .services.download_service import DownloadService
from .services.file_service import FileService
from .services.filename_service import FilenameService
from .services.job_service import JobService
from .services.parser_service import ParserService
from .services.prompt_service import PromptService
from .services.workflow_service import WorkflowService


class ServiceContainer:
    def __init__(self) -> None:
        self.config_manager = ConfigManager()
        self.parser_service = ParserService()
        self.prompt_service = PromptService()
        self.filename_service = FilenameService()
        self.repository: JobRepository | None = None
        self.workflow_service: WorkflowService | None = None
        self.comfy_client: ComfyUIClient | None = None
        self.file_service: FileService | None = None
        self.download_service: DownloadService | None = None
        self.job_service: JobService | None = None

    async def start(self) -> None:
        config = self.config_manager.load_config()
        await self._build_runtime(config)

    async def stop(self) -> None:
        if self.job_service:
            await self.job_service.stop()
        if self.comfy_client:
            await self.comfy_client.close()

    async def _build_runtime(self, config: SystemConfig) -> None:
        self.repository = JobRepository(self.config_manager.resolve_path(config.job_store))
        self.workflow_service = WorkflowService(self.config_manager)
        self.comfy_client = ComfyUIClient(config.comfyui_base_url)
        self.file_service = FileService(self.config_manager)
        self.download_service = DownloadService(self.config_manager)
        self.job_service = JobService(
            config_manager=self.config_manager,
            repository=self.repository,
            parser_service=self.parser_service,
            prompt_service=self.prompt_service,
            filename_service=self.filename_service,
            workflow_service=self.workflow_service,
            comfy_client=self.comfy_client,
            file_service=self.file_service,
            download_service=self.download_service,
        )
        await self.job_service.start()

    async def reconfigure(self, config: SystemConfig) -> SystemConfig:
        if self.job_service and (self.job_service.current_job_id is not None or not self.job_service.queue.empty()):
            raise HTTPException(status_code=409, detail="有任务运行或排队时不能修改系统配置。")
        self.config_manager.validate_config(config)
        await self.stop()
        saved_config = self.config_manager.save_config(config)
        await self._build_runtime(saved_config)
        return saved_config


def get_container(request: Request) -> ServiceContainer:
    return request.app.state.container
