from fastapi import FastAPI

from src.api.ai_routes import router as ai_router
from src.api.item_routes import router as item_router
from src.infrastructure.database import init_db


app = FastAPI(
    title="Akıllı Tarif ve Buzdolabı Stok Takibi",
    description="Buzdolabı stoklarını takip eden ve tarif öneren uygulama API'si",
    version="1.0.0",
)

app.include_router(item_router)
app.include_router(ai_router)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def home():
    return {"message": "Akıllı Tarif API'si çalışıyor!", "status": "success"}


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
