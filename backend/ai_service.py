"""Gen AI integration for product auto-description generation."""

import os
import httpx
import json
from datetime import datetime, timezone
from dotenv import load_dotenv

_dir = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(_dir, ".env"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Simulated descriptions as fallback
SIMULATED_DESCRIPTIONS = {
    "electronics": "Engineered with cutting-edge technology for peak performance and reliability. This premium product delivers exceptional value for both professionals and everyday users.",
    "office supplies": "Streamline your workspace with this essential office product designed for maximum productivity. Built to meet the demands of modern business environments with consistent quality.",
    "industrial": "Heavy-duty industrial equipment built to withstand the rigors of demanding work environments. Engineered for longevity and peak operational efficiency.",
    "packaging": "Professional-grade packaging solution ensuring your products arrive safely and securely. Designed for durability while maintaining cost-effectiveness at scale.",
    "general": "A versatile, high-quality product designed to exceed expectations in every application. Trusted by businesses worldwide for its consistent performance and outstanding value.",
}


async def generate_description(product_name: str, category: str) -> dict:
    """Generate a product description using Gemini API or simulation."""
    if GEMINI_API_KEY:
        try:
            return await _call_gemini(product_name, category)
        except Exception:
            pass

    # Fallback to simulated description
    return _simulate_description(product_name, category)


async def _call_gemini(product_name: str, category: str) -> dict:
    """Call Google Gemini API for description generation."""
    prompt = (
        f"Generate a professional 2-sentence marketing description for a product "
        f"named '{product_name}' in the '{category}' category. "
        f"Keep it concise, compelling, and business-appropriate."
    )

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}",
            json={
                "contents": [{"parts": [{"text": prompt}]}]
            },
            timeout=10.0,
        )

        if response.status_code == 200:
            data = response.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return {"description": text.strip(), "source": "ai"}

    raise Exception("Gemini API call failed")


def _simulate_description(product_name: str, category: str) -> dict:
    """Generate a simulated description based on category."""
    cat_key = category.lower() if category.lower() in SIMULATED_DESCRIPTIONS else "general"
    base = SIMULATED_DESCRIPTIONS[cat_key]
    description = f"{product_name}: {base}"
    return {"description": description, "source": "simulated"}
