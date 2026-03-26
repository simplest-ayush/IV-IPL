# PO Management System

**Purchase Order Management System** built for IV Innovations Private Limited.

A full-stack web application for managing vendors, products, and purchase orders with automatic tax calculation, OAuth authentication, and AI-powered product descriptions.

---

## Tech Stack

| Layer       | Technology                              |
|-------------|----------------------------------------|
| Backend     | Python 3.11+, FastAPI, SQLAlchemy ORM  |
| Database    | PostgreSQL                              |
| Frontend    | HTML5, CSS3 (Flexbox/Grid), Vanilla JS |
| Auth        | Google OAuth 2.0 + JWT                  |
| AI (Optional)| Google Gemini API (with simulated fallback)|

---

## Database Design

### Entity-Relationship Diagram

```
┌─────────────┐       ┌──────────────────────┐       ┌─────────────┐
│   vendors    │       │   purchase_orders     │       │  products   │
├─────────────┤       ├──────────────────────┤       ├─────────────┤
│ id (PK)     │──┐    │ id (PK)              │    ┌──│ id (PK)     │
│ name        │  │    │ reference_no (UQ)    │    │  │ name        │
│ contact     │  │    │ vendor_id (FK)───────│────┘  │ sku (UQ)    │
│ email (UQ)  │  └───>│ subtotal             │       │ category    │
│ rating      │       │ tax_amount           │       │ unit_price  │
│ created_at  │       │ total_amount         │       │ stock_level │
└─────────────┘       │ status               │       │ description │
                      │ notes                │       │ created_at  │
                      │ created_at           │       └─────────────┘
                      │ updated_at           │              │
                      └──────────────────────┘              │
                                │                           │
                                │ 1:N                       │
                                ▼                           │
                      ┌──────────────────────┐              │
                      │ purchase_order_items  │              │
                      ├──────────────────────┤              │
                      │ id (PK)              │              │
                      │ purchase_order_id(FK)│──────────────┘
                      │ product_id (FK)──────│
                      │ quantity             │
                      │ unit_price           │
                      │ line_total           │
                      └──────────────────────┘
```

### Design Decisions

1. **Separate `purchase_order_items` table**: Normalizes the many-to-many relationship between POs and products. Each line item stores `unit_price` at time of order (price snapshot) to maintain historical accuracy.

2. **Status workflow**: Orders follow a lifecycle: `Draft → Submitted → Approved → Received`. Orders can be `Cancelled` from any pre-received state.

3. **Tax Calculation**: 5% tax is calculated server-side in the `calculate_total()` function and stored as separate `subtotal`, `tax_amount`, and `total_amount` fields for audit clarity.

4. **Referential Integrity**: Foreign keys with `ON DELETE CASCADE` on order items ensure orphan rows are never left behind. Vendors and products are protected from deletion if referenced by orders.

5. **Unique Constraints**: `email` on vendors, `sku` on products, and `reference_no` on purchase orders prevent duplicates.

---

## Setup & Installation

### Prerequisites

- Python 3.11+
- PostgreSQL 14+
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/po-management-system.git
cd po-management-system
```

### 2. Set Up PostgreSQL Database

```bash
# Connect to PostgreSQL
psql -U postgres

# Create the database
CREATE DATABASE po_management;

# Exit psql
\q

# (Optional) Run the migration script
psql -U postgres -d po_management -f backend/migration.sql
```

> **Note:** The app auto-creates tables on startup via SQLAlchemy, so the migration script is optional but included per submission requirements.

### 3. Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
# Copy the example file
cp ../.env.example .env

# Edit .env with your values (database URL is the minimum required)
```

### 5. Run the Server

```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Seed Sample Data

Open your browser or use curl:

```bash
curl -X POST http://localhost:8000/api/seed
```

This creates 5 sample vendors and 8 products.

### 7. Access the Application

Open [http://localhost:8000](http://localhost:8000) in your browser.

- Click **"Continue as Demo User"** for quick access (no OAuth setup needed)
- Or configure Google OAuth credentials in `.env` for full OAuth flow

---

## Google OAuth Setup (Optional)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Navigate to **APIs & Services → Credentials**
4. Create an **OAuth 2.0 Client ID** (Web application)
5. Set Authorized redirect URI: `http://localhost:8000/auth/callback`
6. Copy the Client ID and Secret to your `.env` file

---

## API Endpoints

### Authentication
| Method | Endpoint             | Description                    |
|--------|---------------------|--------------------------------|
| GET    | `/auth/login`        | Redirect to Google OAuth       |
| GET    | `/auth/callback`     | OAuth callback handler         |
| POST   | `/auth/demo-login`   | Get demo JWT token             |

### Vendors
| Method | Endpoint              | Description          |
|--------|-----------------------|----------------------|
| GET    | `/api/vendors`        | List all vendors     |
| GET    | `/api/vendors/{id}`   | Get vendor by ID     |
| POST   | `/api/vendors`        | Create a vendor      |
| PUT    | `/api/vendors/{id}`   | Update a vendor      |
| DELETE | `/api/vendors/{id}`   | Delete a vendor      |

### Products
| Method | Endpoint               | Description          |
|--------|------------------------|----------------------|
| GET    | `/api/products`        | List all products    |
| GET    | `/api/products/{id}`   | Get product by ID    |
| POST   | `/api/products`        | Create a product     |
| PUT    | `/api/products/{id}`   | Update a product     |
| DELETE | `/api/products/{id}`   | Delete a product     |

### Purchase Orders
| Method | Endpoint                    | Description                       |
|--------|-----------------------------|-----------------------------------|
| GET    | `/api/purchase-orders`      | List all POs (filter by status)   |
| GET    | `/api/purchase-orders/{id}` | Get PO with items                 |
| POST   | `/api/purchase-orders`      | Create PO (auto-calculates total) |
| PUT    | `/api/purchase-orders/{id}` | Update PO status/notes            |
| DELETE | `/api/purchase-orders/{id}` | Delete PO and its items           |

### AI
| Method | Endpoint                          | Description                     |
|--------|-----------------------------------|---------------------------------|
| POST   | `/api/ai/generate-description`    | Generate product description    |

### Utility
| Method | Endpoint     | Description            |
|--------|-------------|------------------------|
| POST   | `/api/seed`  | Seed sample data       |

---

## Features

### Core
- **CRUD operations** for Vendors, Products, and Purchase Orders
- **Auto-calculation**: 5% tax applied automatically on PO creation
- **Dynamic row adding**: Add/remove multiple product lines in the Create PO form using Vanilla JS
- **Status workflow**: Draft → Submitted → Approved → Received (with Cancel option)
- **Responsive design**: CSS Flexbox/Grid layout works on desktop & mobile

### Authentication
- **Google OAuth 2.0** with JWT token management
- **Demo login** for testing without OAuth setup
- Token stored in localStorage, sent via Bearer header

### AI Integration (Gen AI)
- **Auto-Description** button generates marketing descriptions for products
- Uses **Google Gemini API** when configured
- Falls back to **simulated descriptions** by category when no API key is set

---

## Project Structure

```
IV IPL/
├── backend/
│   ├── main.py            # FastAPI app, routes, business logic
│   ├── models.py          # SQLAlchemy ORM models
│   ├── schemas.py         # Pydantic validation schemas
│   ├── database.py        # DB connection & session
│   ├── auth.py            # OAuth2 + JWT authentication
│   ├── ai_service.py      # Gen AI description generator
│   ├── migration.sql       # PostgreSQL schema + seed data
│   └── requirements.txt   # Python dependencies
├── frontend/
│   ├── index.html         # Entry point (redirects)
│   ├── login.html         # Login page with OAuth & demo
│   ├── dashboard.html     # PO dashboard with stats
│   ├── create-po.html     # Create PO form with dynamic rows
│   ├── css/
│   │   └── style.css      # Custom responsive styles
│   └── js/
│       └── app.js         # API helpers, auth, toast notifications
├── .env.example           # Environment variables template
├── .gitignore
└── README.md              # This file
```

---

## License

Built for IV Innovations Private Limited - Assignment Submission.
