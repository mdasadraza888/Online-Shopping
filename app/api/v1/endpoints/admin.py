from fastapi import APIRouter, Depends, HTTPException, Request, status, BackgroundTasks
from sqlalchemy.orm import Session


admin_router = APIRouter()

@admin_router.get("/app/api/v1/endpoints/admin")
def list_of_all_orders():
    pass

@admin_router.patch("/app/api/v1/endpoints/admin/update-order-status")
def update_order_status():
    pass

@admin_router.get("/app/api/v1/endpoints/admin/sales-analytics-summary")
def sales_analytics_summary():
    pass

@admin_router.post("/app/api/v1/endpoints/admin/create-a-coupon")
def create_a_coupon():
    pass