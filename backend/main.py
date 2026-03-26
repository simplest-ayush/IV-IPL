"""
Purchase Order Management System - FastAPI Backend
IV Innovations Private Limited
"""

import os
import uuid
from datetime import datetime, timezone
from typing import Optional
from dotenv import load_dotenv

# Load .env file — try multiple paths to ensure it's found
_dir = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(_dir, ".env"))
load_dotenv(os.path.join(_dir, "..", ".env"))
load_dotenv()  # Also try CWD

from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, FileResponse, Response
from sqlalchemy.orm import Session, joinedload

from database import engine, Base, get_db
from models import Vendor, Product, PurchaseOrder, PurchaseOrderItem
from schemas import (
    VendorCreate, VendorUpdate, VendorResponse,
    ProductCreate, ProductUpdate, ProductResponse,
    PurchaseOrderCreate, PurchaseOrderUpdate, PurchaseOrderResponse,
    POItemResponse, TokenResponse,
    AIDescriptionRequest, AIDescriptionResponse,
)
from auth import (
    create_access_token, get_current_user,
    exchange_google_code, GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REDIRECT_URI,
)
from ai_service import generate_description

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="PO Management System",
    description="Purchase Order Management System for IV Innovations",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend static files
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


# ===================== FAVICON =====================

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        '<rect width="32" height="32" rx="6" fill="#2563eb"/>'
        '<text x="16" y="22" text-anchor="middle" fill="#fff" '
        'font-family="Arial" font-weight="bold" font-size="16">IV</text>'
        '</svg>'
    )
    return Response(content=svg, media_type="image/svg+xml")


# ===================== FRONTEND ROUTES =====================

@app.get("/", include_in_schema=False)
async def serve_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


@app.get("/login", include_in_schema=False)
async def serve_login():
    return FileResponse(os.path.join(FRONTEND_DIR, "login.html"))


@app.get("/dashboard", include_in_schema=False)
async def serve_dashboard():
    return FileResponse(os.path.join(FRONTEND_DIR, "dashboard.html"))


@app.get("/create-po", include_in_schema=False)
async def serve_create_po():
    return FileResponse(os.path.join(FRONTEND_DIR, "create-po.html"))


# ===================== AUTH ROUTES =====================

@app.get("/auth/config")
async def auth_config():
    """Return OAuth config status so frontend knows what to show."""
    return {
        "google_enabled": bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET),
        "google_client_id": GOOGLE_CLIENT_ID if GOOGLE_CLIENT_ID else None,
    }


@app.get("/auth/login")
async def google_login():
    """Redirect user to Google OAuth consent screen."""
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=400,
            detail="Google OAuth is not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env"
        )
    google_auth_url = (
        "https://accounts.google.com/o/oauth2/v2/auth"
        f"?client_id={GOOGLE_CLIENT_ID}"
        f"&redirect_uri={GOOGLE_REDIRECT_URI}"
        "&response_type=code"
        "&scope=openid email profile"
        "&access_type=offline"
        "&prompt=consent"
    )
    return RedirectResponse(url=google_auth_url)


@app.get("/auth/callback")
async def google_callback(code: str):
    """Handle Google OAuth callback and issue JWT."""
    try:
        user_info = await exchange_google_code(code)
        token = create_access_token({
            "sub": user_info["email"],
            "name": user_info.get("name", ""),
            "picture": user_info.get("picture", ""),
        })
        # Redirect to frontend callback page which stores the token
        from urllib.parse import quote
        name = quote(user_info.get("name", ""))
        email = quote(user_info["email"])
        return RedirectResponse(url=f"/login?token={token}&name={name}&email={email}")
    except Exception as e:
        return RedirectResponse(url=f"/login?error=OAuth+failed:+{str(e)}")


@app.post("/auth/demo-login", response_model=TokenResponse)
async def demo_login():
    """Demo login for testing without Google OAuth setup."""
    token = create_access_token({
        "sub": "demo@ivinnovations.com",
        "name": "Demo User",
        "picture": "",
    })
    return TokenResponse(
        access_token=token,
        user_email="demo@ivinnovations.com",
        user_name="Demo User",
    )


# ===================== VENDOR ROUTES =====================

@app.get("/api/vendors", response_model=list[VendorResponse])
async def list_vendors(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List all vendors."""
    vendors = db.query(Vendor).offset(skip).limit(limit).all()
    return vendors


@app.get("/api/vendors/{vendor_id}", response_model=VendorResponse)
async def get_vendor(vendor_id: int, db: Session = Depends(get_db)):
    """Get a single vendor by ID."""
    vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    return vendor


@app.post("/api/vendors", response_model=VendorResponse, status_code=201)
async def create_vendor(vendor: VendorCreate, db: Session = Depends(get_db)):
    """Create a new vendor."""
    try:
        db_vendor = Vendor(**vendor.model_dump())
        db.add(db_vendor)
        db.commit()
        db.refresh(db_vendor)
        return db_vendor
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Error creating vendor: {str(e)}")


@app.put("/api/vendors/{vendor_id}", response_model=VendorResponse)
async def update_vendor(
    vendor_id: int, vendor: VendorUpdate, db: Session = Depends(get_db)
):
    """Update an existing vendor."""
    db_vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
    if not db_vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    try:
        for key, value in vendor.model_dump(exclude_unset=True).items():
            setattr(db_vendor, key, value)
        db.commit()
        db.refresh(db_vendor)
        return db_vendor
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@app.delete("/api/vendors/{vendor_id}", status_code=204)
async def delete_vendor(vendor_id: int, db: Session = Depends(get_db)):
    """Delete a vendor."""
    db_vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
    if not db_vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    try:
        db.delete(db_vendor)
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


# ===================== PRODUCT ROUTES =====================

@app.get("/api/products", response_model=list[ProductResponse])
async def list_products(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List all products."""
    products = db.query(Product).offset(skip).limit(limit).all()
    return products


@app.get("/api/products/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int, db: Session = Depends(get_db)):
    """Get a single product by ID."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/api/products", response_model=ProductResponse, status_code=201)
async def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    """Create a new product."""
    try:
        db_product = Product(**product.model_dump())
        db.add(db_product)
        db.commit()
        db.refresh(db_product)
        return db_product
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Error creating product: {str(e)}")


@app.put("/api/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int, product: ProductUpdate, db: Session = Depends(get_db)
):
    """Update an existing product."""
    db_product = db.query(Product).filter(Product.id == product_id).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="Product not found")
    try:
        for key, value in product.model_dump(exclude_unset=True).items():
            setattr(db_product, key, value)
        db.commit()
        db.refresh(db_product)
        return db_product
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@app.delete("/api/products/{product_id}", status_code=204)
async def delete_product(product_id: int, db: Session = Depends(get_db)):
    """Delete a product."""
    db_product = db.query(Product).filter(Product.id == product_id).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="Product not found")
    try:
        db.delete(db_product)
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


# ===================== PURCHASE ORDER ROUTES =====================

TAX_RATE = 0.05  # 5% tax


def calculate_total(items_data: list[dict], db: Session) -> tuple:
    """
    Calculate subtotal, tax, and total for a purchase order.
    Applies 5% tax on the subtotal.
    Returns (subtotal, tax_amount, total_amount, processed_items).
    """
    subtotal = 0.0
    processed_items = []

    for item in items_data:
        product = db.query(Product).filter(Product.id == item["product_id"]).first()
        if not product:
            raise HTTPException(
                status_code=404,
                detail=f"Product with ID {item['product_id']} not found"
            )
        line_total = product.unit_price * item["quantity"]
        subtotal += line_total
        processed_items.append({
            "product_id": product.id,
            "quantity": item["quantity"],
            "unit_price": product.unit_price,
            "line_total": round(line_total, 2),
        })

    tax_amount = round(subtotal * TAX_RATE, 2)
    total_amount = round(subtotal + tax_amount, 2)

    return round(subtotal, 2), tax_amount, total_amount, processed_items


def generate_reference_no() -> str:
    """Generate a unique PO reference number."""
    now = datetime.now(timezone.utc)
    short_id = uuid.uuid4().hex[:6].upper()
    return f"PO-{now.strftime('%Y%m%d')}-{short_id}"


@app.get("/api/purchase-orders", response_model=list[PurchaseOrderResponse])
async def list_purchase_orders(
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List all purchase orders with optional status filter."""
    query = db.query(PurchaseOrder).options(
        joinedload(PurchaseOrder.vendor),
        joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.product),
    )
    if status:
        query = query.filter(PurchaseOrder.status == status)
    orders = query.order_by(PurchaseOrder.created_at.desc()).offset(skip).limit(limit).all()

    result = []
    for order in orders:
        items = [
            POItemResponse(
                id=item.id,
                product_id=item.product_id,
                product_name=item.product.name if item.product else None,
                quantity=item.quantity,
                unit_price=item.unit_price,
                line_total=item.line_total,
            )
            for item in order.items
        ]
        result.append(PurchaseOrderResponse(
            id=order.id,
            reference_no=order.reference_no,
            vendor_id=order.vendor_id,
            vendor_name=order.vendor.name if order.vendor else None,
            subtotal=order.subtotal,
            tax_amount=order.tax_amount,
            total_amount=order.total_amount,
            status=order.status,
            notes=order.notes,
            items=items,
            created_at=order.created_at,
            updated_at=order.updated_at,
        ))
    return result


@app.get("/api/purchase-orders/{po_id}", response_model=PurchaseOrderResponse)
async def get_purchase_order(po_id: int, db: Session = Depends(get_db)):
    """Get a single purchase order with items."""
    order = (
        db.query(PurchaseOrder)
        .options(
            joinedload(PurchaseOrder.vendor),
            joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.product),
        )
        .filter(PurchaseOrder.id == po_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Purchase order not found")

    items = [
        POItemResponse(
            id=item.id,
            product_id=item.product_id,
            product_name=item.product.name if item.product else None,
            quantity=item.quantity,
            unit_price=item.unit_price,
            line_total=item.line_total,
        )
        for item in order.items
    ]
    return PurchaseOrderResponse(
        id=order.id,
        reference_no=order.reference_no,
        vendor_id=order.vendor_id,
        vendor_name=order.vendor.name if order.vendor else None,
        subtotal=order.subtotal,
        tax_amount=order.tax_amount,
        total_amount=order.total_amount,
        status=order.status,
        notes=order.notes,
        items=items,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


@app.post("/api/purchase-orders", response_model=PurchaseOrderResponse, status_code=201)
async def create_purchase_order(
    po: PurchaseOrderCreate, db: Session = Depends(get_db)
):
    """Create a new purchase order with items. Auto-calculates totals with 5% tax."""
    # Validate vendor
    vendor = db.query(Vendor).filter(Vendor.id == po.vendor_id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")

    try:
        items_data = [item.model_dump() for item in po.items]
        subtotal, tax_amount, total_amount, processed_items = calculate_total(items_data, db)

        db_order = PurchaseOrder(
            reference_no=generate_reference_no(),
            vendor_id=po.vendor_id,
            subtotal=subtotal,
            tax_amount=tax_amount,
            total_amount=total_amount,
            notes=po.notes,
        )
        db.add(db_order)
        db.flush()

        for item in processed_items:
            db_item = PurchaseOrderItem(
                purchase_order_id=db_order.id,
                **item,
            )
            db.add(db_item)

        db.commit()
        db.refresh(db_order)

        # Re-query with joins
        return await get_purchase_order(db_order.id, db)

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Error creating PO: {str(e)}")


@app.put("/api/purchase-orders/{po_id}", response_model=PurchaseOrderResponse)
async def update_purchase_order(
    po_id: int, po: PurchaseOrderUpdate, db: Session = Depends(get_db)
):
    """Update PO status or notes."""
    db_order = db.query(PurchaseOrder).filter(PurchaseOrder.id == po_id).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    try:
        for key, value in po.model_dump(exclude_unset=True).items():
            setattr(db_order, key, value)
        db.commit()
        return await get_purchase_order(po_id, db)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@app.delete("/api/purchase-orders/{po_id}", status_code=204)
async def delete_purchase_order(po_id: int, db: Session = Depends(get_db)):
    """Delete a purchase order and its items."""
    db_order = db.query(PurchaseOrder).filter(PurchaseOrder.id == po_id).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    try:
        db.delete(db_order)
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


# ===================== AI ROUTE =====================

@app.post("/api/ai/generate-description", response_model=AIDescriptionResponse)
async def ai_generate_description(request: AIDescriptionRequest):
    """Generate AI-powered product description."""
    try:
        result = await generate_description(request.product_name, request.category)
        return AIDescriptionResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")


# ===================== SEED DATA =====================

@app.post("/api/seed", status_code=201)
async def seed_database(db: Session = Depends(get_db)):
    """Seed the database with sample data for testing."""
    # Check if data already exists
    if db.query(Vendor).count() > 0:
        return {"message": "Database already seeded"}

    vendors = [
        Vendor(name="Acme Corp", contact="+91-9876543210", email="sales@acmecorp.in", rating=4.5),
        Vendor(name="TechSupply India", contact="+91-9123456789", email="info@techsupply.in", rating=4.2),
        Vendor(name="Global Parts Ltd", contact="+91-8765432109", email="orders@globalparts.com", rating=3.8),
        Vendor(name="Prime Materials", contact="+91-7654321098", email="contact@primemat.in", rating=4.7),
        Vendor(name="QuickShip Logistics", contact="+91-6543210987", email="supply@quickship.in", rating=4.0),
    ]
    db.add_all(vendors)
    db.flush()

    products = [
        Product(name="Industrial Bolt M10", sku="IB-M10-001", category="Industrial", unit_price=25.50, stock_level=5000),
        Product(name="A4 Copy Paper (500 sheets)", sku="CP-A4-500", category="Office Supplies", unit_price=320.00, stock_level=200),
        Product(name="LED Monitor 24-inch", sku="LED-MON-24", category="Electronics", unit_price=12500.00, stock_level=50),
        Product(name="Corrugated Box 12x12", sku="CB-12-012", category="Packaging", unit_price=45.00, stock_level=1000),
        Product(name="Wireless Keyboard", sku="WK-BT-001", category="Electronics", unit_price=1850.00, stock_level=150),
        Product(name="Safety Helmet", sku="SH-IND-001", category="Industrial", unit_price=550.00, stock_level=300),
        Product(name="Thermal Printer Roll", sku="TPR-80MM", category="Office Supplies", unit_price=85.00, stock_level=800),
        Product(name="USB-C Cable 1m", sku="USB-C-1M", category="Electronics", unit_price=250.00, stock_level=500),
    ]
    db.add_all(products)
    db.commit()

    return {"message": "Database seeded with 5 vendors and 8 products"}
