"""Pydantic schemas for request/response validation."""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


# --- Vendor Schemas ---
class VendorCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    contact: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    rating: Optional[float] = Field(0.0, ge=0, le=5)


class VendorUpdate(BaseModel):
    name: Optional[str] = None
    contact: Optional[str] = None
    email: Optional[EmailStr] = None
    rating: Optional[float] = Field(None, ge=0, le=5)


class VendorResponse(BaseModel):
    id: int
    name: str
    contact: str
    email: str
    rating: float
    created_at: datetime

    class Config:
        from_attributes = True


# --- Product Schemas ---
class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    sku: str = Field(..., min_length=1, max_length=100)
    category: Optional[str] = "General"
    unit_price: float = Field(..., gt=0)
    stock_level: Optional[int] = Field(0, ge=0)
    description: Optional[str] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    sku: Optional[str] = None
    category: Optional[str] = None
    unit_price: Optional[float] = Field(None, gt=0)
    stock_level: Optional[int] = Field(None, ge=0)
    description: Optional[str] = None


class ProductResponse(BaseModel):
    id: int
    name: str
    sku: str
    category: str
    unit_price: float
    stock_level: int
    description: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# --- Purchase Order Schemas ---
class POItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0)


class POItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: Optional[str] = None
    quantity: int
    unit_price: float
    line_total: float

    class Config:
        from_attributes = True


class PurchaseOrderCreate(BaseModel):
    vendor_id: int
    notes: Optional[str] = None
    items: list[POItemCreate] = Field(..., min_length=1)


class PurchaseOrderUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None


class PurchaseOrderResponse(BaseModel):
    id: int
    reference_no: str
    vendor_id: int
    vendor_name: Optional[str] = None
    subtotal: float
    tax_amount: float
    total_amount: float
    status: str
    notes: Optional[str]
    items: list[POItemResponse] = []
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


# --- Auth Schemas ---
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_email: str
    user_name: str


class UserInfo(BaseModel):
    email: str
    name: str
    picture: Optional[str] = None


# --- AI Schemas ---
class AIDescriptionRequest(BaseModel):
    product_name: str
    category: str = "General"


class AIDescriptionResponse(BaseModel):
    description: str
    source: str  # "ai" or "simulated"
