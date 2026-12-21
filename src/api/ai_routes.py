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
from src.services.scoring_service import rank_recipes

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


def _score_and_rank_recipes(
    recipes: List[dict[str, Any]],
    expiring_items: List[str],
    diet_preference: Optional[str],
) -> List[dict[str, Any]]:
    target_items = [item.strip().lower() for item in expiring_items if item.strip()]
    enriched = []

    for recipe in recipes:
        ingredients = [str(x).strip().lower() for x in recipe.get("ingredients_used", [])]

        # I: İsraf Kurtarma (%40)
        if target_items:
            matched_expiring = sum(
                1 for exp in target_items
                if any(exp in ing or ing in exp for ing in ingredients)
            )
            i_score = min(1.0, matched_expiring / len(target_items))
        else:
            i_score = 0.0

        # M: Evdeki Malzeme Uyumu (%25)
        if ingredients and target_items:
            matched_recipe = sum(
                1 for ing in ingredients
                if any(exp in ing or ing in exp for exp in target_items)
            )
            m_score = min(1.0, matched_recipe / len(ingredients))
        else:
            m_score = 0.5

        # T: Diyet Tercihi (%20)
        if not diet_preference:
            t_score = 1.0
        else:
            note = str(recipe.get("dietary_note", "")).lower()
            t_score = 1.0 if diet_preference.lower() in note else 0.7

        # H: Hazırlama Süresi (%15)
        prep = int(recipe.get("prep_time_minutes") or 20)
        if prep <= 15:
            h_score = 1.0
        elif prep <= 30:
            h_score = 0.8
        elif prep <= 45:
            h_score = 0.6
        elif prep <= 60:
            h_score = 0.4
        else:
            h_score = 0.2

        enriched.append({
            **recipe,
            "I": round(i_score, 4),
            "M": round(m_score, 4),
            "T": round(t_score, 4),
            "H": round(h_score, 4),
        })

    return rank_recipes(enriched)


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

        ranked_recipes = _score_and_rank_recipes(
            normalized_recipes,
            payload.expiring_items,
            payload.diet_preference,
        )
        return ranked_recipes[:4]

    except (PromptInjectionError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except AIServiceError as exc:
        logger.warning("Gemini fallback devreye girdi: %s", exc)
        fallback_recipes = _build_fallback_recipes(
            payload.expiring_items,
            payload.diet_preference,
        )
        return _score_and_rank_recipes(
            fallback_recipes,
            payload.expiring_items,
            payload.diet_preference,
        )[:4]