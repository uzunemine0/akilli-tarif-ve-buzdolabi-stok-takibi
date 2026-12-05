
from typing import Any, List, Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from src.services.ai_service import (
    AIService,
    AIServiceError,
    PromptInjectionError,
)

router = APIRouter(prefix="/ai", tags=["AI"])

_ai_service: Optional[AIService] = None


def get_ai_service() -> AIService:
    global _ai_service

    if _ai_service is None:
        _ai_service = AIService()

    return _ai_service


class ReceiptRequest(BaseModel):
    receipt_text: str = Field(..., min_length=1)


class RecipeRequest(BaseModel):
    expiring_items: List[str] = Field(..., min_length=1)
    diet_preference: Optional[str] = None


@router.post("/parse-receipt")
def parse_receipt_endpoint(
    payload: ReceiptRequest,
) -> List[dict[str, Any]]:

    try:
        service = get_ai_service()

        # Eski parse_receipt metodu varsa onu kullan.
        # Böylece mevcut API testleriyle geriye dönük uyum korunur.
        legacy_parser = getattr(service, "parse_receipt", None)

        if callable(legacy_parser):
            return legacy_parser(payload.receipt_text)

        # Gerçek AIService için satır satır ayrıştırma.
        lines = [
            line.strip()
            for line in payload.receipt_text.splitlines()
            if line.strip()
        ]

        if not lines:
            raise ValueError("Fiş metni boş olamaz.")

        parsed_items = []

        for line in lines:
            item = service.parse_receipt_line(line)

            if hasattr(item, "model_dump"):
                parsed_items.append(item.model_dump())
            elif isinstance(item, dict):
                parsed_items.append(item)
            else:
                raise ValueError("Fiş satırı beklenen formatta ayrıştırılamadı.")

        return parsed_items

    except (PromptInjectionError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.post("/generate-recipes")
def generate_recipes_endpoint(
    payload: RecipeRequest,
) -> List[dict[str, Any]]:

    try:
        service = get_ai_service()

        if hasattr(service, "generate_recipes"):
            recipes = service.generate_recipes(
                payload.expiring_items
            )

        else:
            result = service.generate_urgent_recipe(
                urgent_ingredients=payload.expiring_items,
                dietary_preference=payload.diet_preference,
            )

            if isinstance(result, list):
                recipes = [
                    item.model_dump()
                    if hasattr(item, "model_dump")
                    else item
                    for item in result
                ]

            elif hasattr(result, "model_dump"):
                recipes = [result.model_dump()]

            else:
                recipes = [dict(result)]

        return recipes[:4]

    except (PromptInjectionError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
