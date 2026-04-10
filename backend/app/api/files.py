from __future__ import annotations

from mimetypes import guess_type

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from ..dependencies import ServiceContainer, get_container


router = APIRouter(prefix="/files", tags=["files"])


@router.get("/{image_id}/preview")
async def preview_image(image_id: str, container: ServiceContainer = Depends(get_container)) -> FileResponse:
    path = container.job_service.get_image_path(image_id)
    media_type = guess_type(path.name)[0] or "application/octet-stream"
    return FileResponse(path=path, media_type=media_type)


@router.get("/{image_id}/download")
async def download_image(image_id: str, container: ServiceContainer = Depends(get_container)) -> FileResponse:
    path = container.job_service.get_image_path(image_id)
    media_type = guess_type(path.name)[0] or "application/octet-stream"
    return FileResponse(path=path, filename=path.name, media_type=media_type)
