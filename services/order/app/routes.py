"""HTTP routes for the order service.

Put every route under /orders so the gateway can forward /api/orders/... here.
Raise app.errors.ApiError for errors, and give every route a summary and a description.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/orders")