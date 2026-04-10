from __future__ import annotations

from fastapi import APIRouter, Depends

from ..config import model_dump
from ..dependencies import ServiceContainer, get_container
from ..models.schemas import HealthResponse, SystemConfig, TestComfyUIResponse
from ..services.job_service import now_iso


router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health", response_model=HealthResponse)
async def system_health(container: ServiceContainer = Depends(get_container)) -> HealthResponse:
    config_loaded = True
    workflow_valid = True
    message = "系统配置与工作流校验通过。"
    try:
        container.config_manager.load_config()
        container.config_manager.validate_workflow(container.config_manager.get_workflow_template())
    except Exception as exc:  # noqa: BLE001
        config_loaded = False
        workflow_valid = False
        message = str(exc)

    comfyui_reachable, comfyui_message = await container.comfy_client.check_reachable()
    if not comfyui_reachable:
        message = comfyui_message
    return HealthResponse(
        ok=config_loaded and workflow_valid and comfyui_reachable,
        config_loaded=config_loaded,
        workflow_valid=workflow_valid,
        comfyui_reachable=comfyui_reachable,
        checked_at=now_iso(),
        message=message if config_loaded and workflow_valid else message,
    )


@router.get("/config", response_model=SystemConfig)
async def get_system_config(container: ServiceContainer = Depends(get_container)) -> SystemConfig:
    return container.config_manager.config


@router.put("/config", response_model=SystemConfig)
async def save_system_config(
    payload: SystemConfig,
    container: ServiceContainer = Depends(get_container),
) -> SystemConfig:
    saved = await container.reconfigure(payload)
    return SystemConfig(**model_dump(saved))


@router.post("/test-comfyui", response_model=TestComfyUIResponse)
async def test_comfyui(container: ServiceContainer = Depends(get_container)) -> TestComfyUIResponse:
    ok, message = await container.comfy_client.check_reachable()
    return TestComfyUIResponse(ok=ok, message=message, base_url=container.config_manager.config.comfyui_base_url)
