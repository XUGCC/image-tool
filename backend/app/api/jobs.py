from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse

from ..dependencies import ServiceContainer, get_container
from ..models.schemas import (
    CreateJobRequest,
    CreateJobResponse,
    DeleteJobResponse,
    JobDetail,
    JobListResponse,
    JobPreviewRequest,
    JobPreviewResponse,
)


router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/preview", response_model=JobPreviewResponse)
async def preview_job(
    payload: JobPreviewRequest,
    container: ServiceContainer = Depends(get_container),
) -> JobPreviewResponse:
    return JobPreviewResponse(items=container.job_service.preview_items(payload.items, payload.settings))


@router.post("", response_model=CreateJobResponse)
async def create_job(
    payload: CreateJobRequest,
    container: ServiceContainer = Depends(get_container),
) -> CreateJobResponse:
    return await container.job_service.create_job(payload)


@router.get("", response_model=JobListResponse)
async def list_jobs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None),
    container: ServiceContainer = Depends(get_container),
) -> JobListResponse:
    return container.job_service.list_jobs(page, page_size, status)


@router.get("/{job_id}", response_model=JobDetail)
async def get_job_detail(job_id: str, container: ServiceContainer = Depends(get_container)) -> JobDetail:
    return container.job_service.get_job_detail(job_id)


@router.post("/{job_id}/cancel", response_model=JobDetail)
async def cancel_job(job_id: str, container: ServiceContainer = Depends(get_container)) -> JobDetail:
    return await container.job_service.cancel_job(job_id)


@router.delete("/{job_id}", response_model=DeleteJobResponse)
async def delete_job(
    job_id: str,
    remove_files: bool = Query(default=False),
    container: ServiceContainer = Depends(get_container),
) -> DeleteJobResponse:
    return container.job_service.delete_job(job_id, remove_files)


@router.post("/{job_id}/rerun", response_model=CreateJobResponse)
async def rerun_job(job_id: str, container: ServiceContainer = Depends(get_container)) -> CreateJobResponse:
    return await container.job_service.rerun_job(job_id)


@router.get("/{job_id}/download")
async def download_job(job_id: str, container: ServiceContainer = Depends(get_container)) -> FileResponse:
    zip_path = await container.job_service.prepare_download(job_id)
    return FileResponse(path=zip_path, filename=zip_path.name, media_type="application/zip")
