import base64
import os
from django.db.models import Q
from openai import OpenAI
from .models import Product


def catalog_text():
    products = Product.objects.filter(is_available=True)[:40]
    if not products:
        return "No products are currently listed in the Solties Wear catalog."
    rows = []
    for p in products:
        rows.append(
            f"- {p.name}: NPR {p.price}; category {p.category}; sizes {p.sizes}; "
            f"description {p.description}; keywords {p.tags}"
        )
    return "\n".join(rows)


def find_products(query, budget=None, limit=6):
    qs = Product.objects.filter(is_available=True)
    words = [w.strip(".,!?;:#").lower() for w in query.split() if len(w.strip(".,!?;:#")) > 2]
    if words:
        match = Q()
        for word in words[:10]:
            match |= Q(name__icontains=word) | Q(description__icontains=word) | Q(tags__icontains=word) | Q(category__icontains=word)
        qs = qs.filter(match)
    if budget:
        try:
            qs = qs.filter(price__lte=float(budget))
        except (TypeError, ValueError):
            pass
    return list(qs[:limit])


def product_payload(products):
    return [{
        "name": p.name, "price": str(p.price), "currency": "NPR",
        "sizes": p.sizes, "category": p.category,
        "image": p.image.url if p.image else "",
        "description": p.description[:180],
        "url": f"/product/{p.slug}/",
    } for p in products]


def is_shopping_related(message):
    terms = (
        "cloth", "clothes", "fashion", "hoodie", "t-shirt", "shirt", "pant",
        "trouser", "jacket", "shoe", "sock", "belt", "boxer", "sweater",
        "dress", "size", "colour", "color", "outfit", "wear", " कपडा",
        "हुडी", "टिसर्ट", "पाइन्ट", "जुत्ता", "मोजा", "रङ", "साइज",
        "कपडा", "ज्याकेट", "स्वेटर", "बजेट", "किन्न",
    )
    lowered = message.lower()
    return any(term in lowered for term in terms)


def ask_ai(message, language="both", budget=None, history=None):
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return (
            "Solties AI को पूर्ण ChatGPT-जस्तो उत्तर सुविधा चलाउन OpenAI API Key आवश्यक छ। "
            "अहिले API Key सेट गरिएको छैन, त्यसैले म सामान्य प्रश्नको उत्तर दिन सक्दिनँ। "
            "कृपया वेबसाइट प्रशासकले Render Environment Variables मा OPENAI_API_KEY सेट गर्नुहोस्.\n\n"
            "To enable general ChatGPT-style answers, the site owner must add an OpenAI API key "
            "to the server environment as OPENAI_API_KEY.",
            []
        )

    language_instruction = {
        "nepali": "Answer in natural, clear Nepali.",
        "english": "Answer in natural, clear English.",
        "both": "Answer in the same language as the user. If the user writes Nepali or Romanized Nepali, reply in Nepali (you may add English where useful). If the user writes English, reply in English. Support both languages naturally."
    }.get(language, "Answer in the same language as the user.")

    system_prompt = f"""You are Solties AI, a general-purpose AI assistant built into the Solties Wear website.
You are similar to a helpful ChatGPT assistant, NOT only a clothing-shopping bot.
You should answer questions on any ordinary topic: education, technology, programming, language learning,
translation, general knowledge, writing, travel, daily life, and fashion. Be useful, clear, respectful,
and honest. Do not claim to know facts you do not know. If information may be outdated or needs live
verification, say so clearly. Do not pretend to browse the internet or access private accounts.
{language_instruction}

Solties Wear is a Nepal-focused unisex clothing store and prices are in NPR.
When the user asks about Solties Wear products, recommendations, sizes, stock, or prices, use only
the catalog below. Never invent products, prices, stock, sizes, discounts, or delivery promises.
For unrelated questions, answer normally and do not force the conversation back to shopping.
Do not claim an order or payment has been placed. Direct customers to the website checkout for purchases.

Current store catalog:
{catalog_text()}
"""
    client = OpenAI(api_key=api_key)
    conversation = [{"role": "system", "content": system_prompt}]
    for item in (history or [])[-12:]:
        if item.get("role") in ("user", "assistant") and isinstance(item.get("content"), str):
            conversation.append({"role": item["role"], "content": item["content"][:4000]})
    conversation.append({"role": "user", "content": message[:4000]})

    response = client.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        input=conversation,
    )
    answer = getattr(response, "output_text", "") or "माफ गर्नुहोस्, अहिले जवाफ तयार गर्न सकिनँ। Please try again."
    products = find_products(message, budget=budget) if is_shopping_related(message) else []
    return answer, product_payload(products)


def describe_uploaded_image(uploaded_file):
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Photo search चलाउन server मा OPENAI_API_KEY राख्नुपर्छ।")
    if uploaded_file.size > 5 * 1024 * 1024:
        raise ValueError("कृपया 5 MB भन्दा सानो फोटो upload गर्नुहोस्।")
    content_type = uploaded_file.content_type or "image/jpeg"
    if content_type not in ("image/jpeg", "image/png", "image/webp", "image/gif"):
        raise ValueError("कृपया JPG, PNG वा WEBP फोटो upload गर्नुहोस्।")
    encoded = base64.b64encode(uploaded_file.read()).decode("utf-8")
    data_url = f"data:{content_type};base64,{encoded}"
    client = OpenAI(api_key=api_key)
    response = client.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        input=[{
            "role": "user",
            "content": [
                {"type": "input_text", "text": "Describe this clothing item for a store search in short keywords: garment type, visible color, pattern, and style. Do not identify people."},
                {"type": "input_image", "image_url": data_url},
            ],
        }],
    )
    return getattr(response, "output_text", "") or "clothing"
