
from typing import Any, List, Optional

from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.services.ai_service import (
    AIService,
    AIServiceError,
    PromptInjectionError,
)

from src.infrastructure.database import get_db
from src.domain.models import FridgeItem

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


class ReceiptSaveItem(BaseModel):
    product_name: str
    category: str
    shelf_life_days: int = Field(default=3, ge=1, le=365)
    quantity: float = Field(default=1.0, gt=0)
    unit: str = "adet"
    price_tl: float = Field(default=0.0, ge=0)


class ReceiptSaveRequest(BaseModel):
    items: List[ReceiptSaveItem] = Field(..., min_length=1)


@router.post("/parse-receipt")
def parse_receipt_endpoint(
    payload: ReceiptRequest,
) -> List[dict[str, Any]]:

    try:
        service = get_ai_service()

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
                raise ValueError("Fiş satırı ayrıştırılamadı.")

        return parsed_items

    except (PromptInjectionError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except AIServiceError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


@router.post("/save-receipt-items")
def save_receipt_items(
    payload: ReceiptSaveRequest,
    db: Session = Depends(get_db),
):
    saved_items = []

    try:
        for item in payload.items:

            new_item = FridgeItem(
                name=item.product_name,
                category=item.category,
                quantity=item.quantity,
                unit=item.unit,
                price_tl=item.price_tl,
                expiration_date=date.today()
                + timedelta(days=item.shelf_life_days),
                is_consumed=False,
                is_wasted=False,
            )

            db.add(new_item)
            db.flush()

            saved_items.append({
                "id": new_item.id,
                "name": new_item.name,
                "category": new_item.category,
                "expiration_date": new_item.expiration_date.isoformat(),
            })

        db.commit()

        return {
            "message": "Fiş ürünleri başarıyla buzdolabına kaydedildi.",
            "saved_count": len(saved_items),
            "items": saved_items,
        }

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Ürünler kaydedilemedi: {exc}",
        ) from exc


@router.post("/generate-recipes")
def generate_recipes_endpoint(
    payload: RecipeRequest,
) -> List[dict[str, Any]]:

    try:
        service = get_ai_service()

        result = service.generate_recipes(
            payload.expiring_items,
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

        elif isinstance(result, dict):
            recipes = [result]

        else:
            raise ValueError("Tarif servisi geçersiz yanıt döndürdü.")

        return recipes[:4]

    except (PromptInjectionError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except AIServiceError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc
