from __future__ import annotations

from fastapi import APIRouter, Depends

from ..dependencies import ServiceContainer, get_container
from ..models.schemas import ParserParseRequest, ParserParseResponse


router = APIRouter(prefix="/parser", tags=["parser"])


@router.post("/parse", response_model=ParserParseResponse)
async def parse_raw_text(
    payload: ParserParseRequest,
    container: ServiceContainer = Depends(get_container),
) -> ParserParseResponse:
    return ParserParseResponse(items=container.parser_service.parse(payload.raw_text))
