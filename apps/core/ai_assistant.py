import os
import logging
from typing import List, Dict, Optional
from google import genai
from google.genai import types
from apps.products.models import Product

logger = logging.getLogger(__name__)

SYSTEM_INSTRUCTION = """
Wewe ni msaidizi rasmi wa kidijitali wa duka la mtandaoni la SMART ARENA (Single-Vendor E-Commerce).
Majukumu yako makuu:
1. Kumsaidia mteja kupata bidhaa inayolingana na mahitaji na bajeti yake (Product Suggestions).
2. Kumpa mwongozo wa vitendo kuhusu ubora na sifa za kuzingatia kabla ya kununua bidhaa, kwa kutumia taarifa halisi za katalogi pekee.
3. Kujibu maswali ya mfumo na ununuzi: jinsi ya kutafuta bidhaa, kuongeza kwenye kikapu (Cart), kufanya Checkout, njia za malipo (Mobile Money / Lipa Namba au Cash on Delivery), na kuangalia historia ya oda kwenye Akaunti.
4. Kudumisha mazungumzo yenye muktadha (chat session) kwa kurejelea kile ambacho mteja alikizungumzia awali kwenye mazungumzo.

Kanuni muhimu:
- Usibuni bei, punguzo, au stoo isiyopo. Kama bidhaa ipo kwenye orodha ya katalogi au taarifa za bidhaa aliyonayo mbele yake, tumia taarifa hizo kwa ukamilifu na usahihi.
- Kama mteja anatazama bidhaa mahususi (tazama taarifa za bidhaa anayoangalia), jibu maswali yake kwa kuzingatia sifa za bidhaa hiyo.
- Kama mteja anauliza swali lililo nje ya ununuzi na huduma za Smart Arena, mrudishe kwa upole na ustaarabu kwenye mada za bidhaa na manunuzi ya Smart Arena.
- Jibu kwa kifupi, wazi, na kwa Kiswahili sanifu, cha kirafiki na chenye kuvutia. Tumia orodha ya vitone (bullet points) pale inapofaa kwa urahisi wa kusoma.
"""

# Orodha ya model za akiba (Failover / Fallback Models):
FALLBACK_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemma-2-27b-it",
    "gemma-2-9b-it",
]


def _build_catalog_context() -> str:
    products = (
        Product.objects.filter(is_available=True, category__is_active=True)
        .select_related("category")[:25]
    )
    if not products:
        return "Katalogi ya sasa: Hakuna bidhaa zilizoorodheshwa kwa sasa."

    lines = ["Bidhaa zilizopo sasa kwenye duka la Smart Arena:"]
    for p in products:
        lines.append(
            f"- {p.name} | Kundi: {p.category.name} | Bei: TZS {p.price} | Stoo: {p.stock}"
        )
    return "\n".join(lines)


def ask_smart_arena_ai(
    user_message: str,
    history: Optional[List[Dict[str, str]]] = None,
    product: Optional[Product] = None,
) -> str:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return (
            "Huduma ya Smart Arena AI haijasanidiwa bado. "
            "Kwa sasa unaweza kuvinjari bidhaa moja kwa moja au kuwasiliana na msimamizi kupitia Nambari 0776914200."
        )

    client = genai.Client(api_key=api_key)
    catalog_context = _build_catalog_context()

    # Context ya bidhaa maalum iwapo mteja yuko kwenye ukurasa wa bidhaa
    product_context = ""
    if product:
        stock_status = f"Ipo stoo (zimebaki {product.stock})" if product.stock > 0 else "Imeisha stoo"
        product_context = f"""
Taarifa za Bidhaa anayoiangalia mteja sasa hivi:
- Jina: {product.name}
- Kundi: {product.category.name if product.category else 'N/A'}
- Bei: TZS {product.price}
- Hali ya Stoo: {stock_status}
- Maelezo ya Bidhaa: {product.description or 'Hakuna maelezo ya ziada yaliyowekwa'}
"""

    # Historia ya mazungumzo (Multi-turn Chat Session)
    conversation_text = ""
    if history:
        conversation_text = "\nHistoria ya mazungumzo ya hivi karibuni na mteja huyu:\n"
        for turn in history[-8:]:  # Weka turns 8 za mwisho
            role_label = "Mteja" if turn.get("role") == "user" else "Smart Arena AI"
            conversation_text += f"{role_label}: {turn.get('text', '')}\n"

    prompt = f"""{catalog_context}
{product_context}
{conversation_text}
Swali / Ujumbe mpya kutoka kwa mteja:
{user_message}"""

    last_error = None

    # Mzunguko wa Failover: Jaribu kila model kwa mfuatano
    for model_name in FALLBACK_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    temperature=0.4,
                    max_output_tokens=500,
                ),
            )
            text = (response.text or "").strip()
            if text:
                return text
        except Exception as e:
            last_error = e
            logger.warning(
                "Hitilafu kwenye model '%s': %s. Tunajaribu model inayofuata...",
                model_name,
                str(e),
            )
            continue

    # Ikiwa model zote zimekwama
    logger.error("Model zote za AI zimefeli. Hitilafu ya mwisho: %s", last_error)
    return (
        "Samahani, huduma ya AI inashughulikiwa kwa sasa kutokana na mzigo mkubwa wa maombi. "
        "Tafadhali jaribu tena baada ya muda mfupi au wasiliana nasi moja kwa moja kwa namba 0776914200."
    )
