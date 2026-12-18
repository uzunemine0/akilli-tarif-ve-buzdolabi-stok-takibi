from datetime import date, timedelta
import logging
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.domain.models import FridgeItem
from src.infrastructure.database import get_db
from src.services.ai_service import (
    AIService,
    AIServiceError,
    PromptInjectionError,
)

logger = logging.getLogger(__name__)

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


def _normalize_recipe_dict(
    recipe: dict[str, Any],
    fallback_items: List[str],
    diet_preference: Optional[str],
) -> dict[str, Any]:
    normalized = dict(recipe)

    raw_ingredients = (
        normalized.get("ingredients_used")
        or normalized.get("used_ingredients")
        or normalized.get("ingredients")
        or fallback_items
    )
    if isinstance(raw_ingredients, str):
        ingredients = [x.strip() for x in raw_ingredients.split(",") if x.strip()]
    elif isinstance(raw_ingredients, list):
        ingredients = [str(x).strip() for x in raw_ingredients if str(x).strip()]
    else:
        ingredients = list(fallback_items)

    if not ingredients:
        ingredients = ["malzeme"]

    normalized["ingredients_used"] = ingredients
    normalized["used_ingredients"] = ingredients
    normalized["ingredients"] = ingredients

    if not normalized.get("prep_time_minutes"):
        normalized["prep_time_minutes"] = 20

    if diet_preference and "dietary_note" not in normalized:
        normalized["dietary_note"] = f"{diet_preference} tercihe uygun hazırlandı."

    steps = normalized.get("steps") or normalized.get("instructions")
    if isinstance(steps, str):
        steps = [s.strip() for s in steps.splitlines() if s.strip()]
    if not steps:
        joined = ", ".join(ingredients)
        steps = [
            f"{joined} malzemelerini hazırlayın.",
            "Uygun ısıda pişirip servis edin.",
        ]
    normalized["steps"] = steps

    return normalized


def _build_fallback_recipes(
    expiring_items: List[str],
    diet_preference: Optional[str],
) -> List[dict[str, Any]]:
    items = [item.strip() for item in expiring_items if item.strip()] or ["malzeme"]
    diet_label = f"{diet_preference} " if diet_preference else ""
    joined = ", ".join(items)

    raw_recipes = [
        {
            "title": f"{diet_label}Pratik Tava Tarifi".strip(),
            "prep_time_minutes": 20,
            "dietary_note": "Gemini servisi geçici olarak yoğun olduğu için yedek tarif üretildi.",
            "ingredients_used": items,
            "used_ingredients": items,
            "ingredients": items,
            "steps": [
                f"{joined} malzemelerini yıkayıp hazırlayın.",
                "Az yağ ile tavada orta ateşte 10-12 dakika pişirin.",
                "Baharat ekleyip sıcak servis edin.",
            ],
        },
        {
            "title": f"{diet_label}Fırın / Omlet Alternatifi".strip(),
            "prep_time_minutes": 25,
            "dietary_note": "Çevrimdışı/yedek öneri olarak oluşturuldu.",
            "ingredients_used": items,
            "used_ingredients": items,
            "ingredients": items,
            "steps": [
                "Malzemeleri bir kapta karıştırın.",
                "180 derece fırında veya kapaklı tavada kıvam alana kadar pişirin.",
            ],
        },
    ]

    return [
        _normalize_recipe_dict(recipe, items, diet_preference)
        for recipe in raw_recipes
    ]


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

        normalized_recipes = [
            _normalize_recipe_dict(
                recipe if isinstance(recipe, dict) else {},
                payload.expiring_items,
                payload.diet_preference,
            )
            for recipe in recipes
        ]

        return normalized_recipes[:4]

    except (PromptInjectionError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except AIServiceError as exc:
        logger.warning("Gemini fallback devreye girdi: %s", exc)
        return _build_fallback_recipes(
            payload.expiring_items,
            payload.diet_preference,
        )[:4]
