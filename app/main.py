from fastapi import FastAPI

from app.api.routes.health import router as health_router
from app.api.routes.sales import router as sales_router
from app.api.routes.inventory import router as inventory_router
from app.api.routes.feedback import router as feedback_router
from app.api.routes.analytics import router as analytics_router
from app.api.routes.agent import router as agent_router
from app.api.routes.products import router as products_router


app = FastAPI(
    title="BizBuddy BD API",
    description="AI-powered Business Intelligence Backend for Bangladeshi Retail Businesses.",
    version="0.1.0",
)

app.include_router(health_router)
app.include_router(products_router)
app.include_router(sales_router)
app.include_router(inventory_router)
app.include_router(feedback_router)
app.include_router(analytics_router)
app.include_router(agent_router)


@app.get("/", tags=["Root"])
def root():
    return {
        "message": "Welcome to BizBuddy BD API",
        "docs": "/docs",
        "health": "/health",
    }
