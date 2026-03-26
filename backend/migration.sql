-- ============================================================
-- PO Management System - Database Migration Script
-- IV Innovations Private Limited
-- ============================================================

-- Create database (run as superuser)
-- CREATE DATABASE po_management;

-- Connect to the database
-- \c po_management;

-- ============================================================
-- TABLE: vendors
-- Stores supplier/vendor information with rating system
-- ============================================================
CREATE TABLE IF NOT EXISTS vendors (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    contact VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    rating FLOAT DEFAULT 0.0 CHECK (rating >= 0 AND rating <= 5),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- TABLE: products
-- Product catalog with SKU, pricing, and inventory tracking
-- ============================================================
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    sku VARCHAR(100) UNIQUE NOT NULL,
    category VARCHAR(100) DEFAULT 'General',
    unit_price FLOAT NOT NULL CHECK (unit_price > 0),
    stock_level INTEGER DEFAULT 0 CHECK (stock_level >= 0),
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- TABLE: purchase_orders
-- Main PO header with vendor reference and calculated totals
-- Total = Subtotal + 5% Tax
-- ============================================================
CREATE TABLE IF NOT EXISTS purchase_orders (
    id SERIAL PRIMARY KEY,
    reference_no VARCHAR(50) UNIQUE NOT NULL,
    vendor_id INTEGER NOT NULL REFERENCES vendors(id),
    subtotal FLOAT DEFAULT 0.0,
    tax_amount FLOAT DEFAULT 0.0,
    total_amount FLOAT DEFAULT 0.0,
    status VARCHAR(20) DEFAULT 'Draft' CHECK (
        status IN ('Draft', 'Submitted', 'Approved', 'Received', 'Cancelled')
    ),
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE
);

-- ============================================================
-- TABLE: purchase_order_items
-- Line items linking POs to products with quantity and pricing
-- ============================================================
CREATE TABLE IF NOT EXISTS purchase_order_items (
    id SERIAL PRIMARY KEY,
    purchase_order_id INTEGER NOT NULL REFERENCES purchase_orders(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price FLOAT NOT NULL,
    line_total FLOAT NOT NULL
);

-- ============================================================
-- INDEXES for query performance
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_po_vendor ON purchase_orders(vendor_id);
CREATE INDEX IF NOT EXISTS idx_po_status ON purchase_orders(status);
CREATE INDEX IF NOT EXISTS idx_po_items_order ON purchase_order_items(purchase_order_id);
CREATE INDEX IF NOT EXISTS idx_po_items_product ON purchase_order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_products_sku ON products(sku);

-- ============================================================
-- SEED DATA
-- ============================================================
INSERT INTO vendors (name, contact, email, rating) VALUES
    ('Acme Corp', '+91-9876543210', 'sales@acmecorp.in', 4.5),
    ('TechSupply India', '+91-9123456789', 'info@techsupply.in', 4.2),
    ('Global Parts Ltd', '+91-8765432109', 'orders@globalparts.com', 3.8),
    ('Prime Materials', '+91-7654321098', 'contact@primemat.in', 4.7),
    ('QuickShip Logistics', '+91-6543210987', 'supply@quickship.in', 4.0)
ON CONFLICT (email) DO NOTHING;

INSERT INTO products (name, sku, category, unit_price, stock_level) VALUES
    ('Industrial Bolt M10', 'IB-M10-001', 'Industrial', 25.50, 5000),
    ('A4 Copy Paper (500 sheets)', 'CP-A4-500', 'Office Supplies', 320.00, 200),
    ('LED Monitor 24-inch', 'LED-MON-24', 'Electronics', 12500.00, 50),
    ('Corrugated Box 12x12', 'CB-12-012', 'Packaging', 45.00, 1000),
    ('Wireless Keyboard', 'WK-BT-001', 'Electronics', 1850.00, 150),
    ('Safety Helmet', 'SH-IND-001', 'Industrial', 550.00, 300),
    ('Thermal Printer Roll', 'TPR-80MM', 'Office Supplies', 85.00, 800),
    ('USB-C Cable 1m', 'USB-C-1M', 'Electronics', 250.00, 500)
ON CONFLICT (sku) DO NOTHING;
