import json
import re
from datetime import datetime, timedelta
import httpx
from typing import Dict, Any, List, Optional

try:
    from backend.config import settings
    from backend.services.weather_service import WeatherService
    from backend.services.crop_data import calculate_crop_stage, SOIL_CHARACTERISTICS
    from backend.services.agronomy_rules import AgronomyRulesEngine
    from backend.tools.farm_tools import generate_rule_based_answer, detect_question_language
    from backend.agent.prompt_templates import SYSTEM_PROMPT, build_user_prompt
except ImportError:
    from config import settings
    from services.weather_service import WeatherService
    from services.crop_data import calculate_crop_stage, SOIL_CHARACTERISTICS
    from services.agronomy_rules import AgronomyRulesEngine
    from tools.farm_tools import generate_rule_based_answer, detect_question_language
    from agent.prompt_templates import SYSTEM_PROMPT, build_user_prompt


CROP_ALIASES: Dict[str, List[str]] = {
    "wheat": ["wheat", "गेहूं", "गेहूँ", "gehu", "gehun"],
    "rice": ["rice", "paddy", "धान", "चावल", "dhan", "chawal"],
    "mustard": ["mustard", "सरसों", "sarson"],
    "potato": ["potato", "potatoes", "आलू", "aloo", "alu"],
    "tomato": ["tomato", "tomatoes", "टमाटर", "tamatar"],
    "cotton": ["cotton", "कपास", "नरमा", "kapas", "narma"],
    "maize": ["maize", "corn", "मक्का", "भुट्टा", "makka"],
    "onion": ["onion", "onions", "प्याज", "pyaj", "pyaz"],
    "chickpea": ["chickpea", "gram", "चना", "chana"],
    "sugarcane": ["sugarcane", "गन्ना", "ईख", "ganna"],
}


def detect_mentioned_crop(user_message: str) -> Optional[str]:
    q_low = (user_message or "").lower()
    for crop_key, aliases in CROP_ALIASES.items():
        for alias in aliases:
            if any("\u0900" <= c <= "\u097f" for c in alias):
                if alias in q_low:
                    return crop_key
            else:
                if re.search(rf"\b{re.escape(alias)}\b", q_low):
                    return crop_key
    return None


def parse_llm_json(raw_text: str) -> Dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned.strip())


def _has_real_key(key: Optional[str]) -> bool:
    if not key:
        return False
    low = key.lower()
    return not any(placeholder in low for placeholder in ["your_", "example", "placeholder", "replace_with"])


class CopilotAgent:
    def __init__(self):
        self.gemini_key = settings.GEMINI_API_KEY
        self.openai_key = settings.OPENAI_API_KEY

    async def run(
        self,
        user_message: str,
        farmer_profile: Dict[str, Any],
        language_hint: str = None
    ) -> Dict[str, Any]:
        tools_used: List[str] = []

        # Step 1: Resolve context tools (respect crop mentioned in user's question)
        location = farmer_profile.get("village_or_district", "Faridabad, Haryana")
        fields = farmer_profile.get("fields", [])
        mentioned_crop = detect_mentioned_crop(user_message)

        matched_field = None
        if mentioned_crop and fields:
            matched_field = next(
                (f for f in fields if (f.get("crop_name") or "").lower().strip() == mentioned_crop),
                None
            )

        if matched_field:
            crop = matched_field.get("crop_name", mentioned_crop)
            sowing_date = matched_field.get("sowing_date") or (datetime.now() - timedelta(days=32)).strftime("%Y-%m-%d")
            soil_type = matched_field.get("soil_type") or farmer_profile.get("soil_type", "loamy")
            irrigation_method = matched_field.get("irrigation_method") or farmer_profile.get("irrigation_method", "canal")
        elif mentioned_crop:
            crop = mentioned_crop
            sowing_date = (datetime.now() - timedelta(days=32)).strftime("%Y-%m-%d")
            soil_type = farmer_profile.get("soil_type", "loamy")
            irrigation_method = farmer_profile.get("irrigation_method", "canal")
        else:
            crop = farmer_profile.get("crop", "wheat")
            sowing_date = farmer_profile.get("sowing_date") or (datetime.now() - timedelta(days=32)).strftime("%Y-%m-%d")
            soil_type = farmer_profile.get("soil_type", "loamy")
            irrigation_method = farmer_profile.get("irrigation_method", "canal")

        # Step 2: Call Tools
        weather_data = await WeatherService.get_forecast(location, days=7)
        tools_used.append("get_weather_forecast")

        crop_stage = calculate_crop_stage(crop, sowing_date)
        tools_used.append("get_crop_stage")

        soil_info = SOIL_CHARACTERISTICS.get(soil_type.lower(), SOIL_CHARACTERISTICS["loamy"])
        tools_used.append("get_soil_information")

        irrigation_eval = AgronomyRulesEngine.evaluate_irrigation(
            weather_data, crop_stage, soil_type, irrigation_method
        )
        tools_used.append("calculate_irrigation_advice")

        spray_eval = AgronomyRulesEngine.evaluate_spray(weather_data, crop_stage)
        tools_used.append("calculate_spray_advice")

        risks = AgronomyRulesEngine.evaluate_weather_risks(weather_data, crop_stage)
        tools_used.append("calculate_weather_risks")

        detected_lang = detect_question_language(
            user_message,
            fallback=language_hint or farmer_profile.get("language", "hi")
        )

        # Step 3: LLM Generation or Smart Deterministic Fallback
        context = {
            "weather": weather_data,
            "crop_stage": crop_stage,
            "soil_type": soil_type,
            "soil_info": soil_info,
            "irrigation_method": irrigation_method,
            "irrigation_advice": irrigation_eval,
            "spray_advice": spray_eval,
            "risks": risks,
            "farmer_profile": farmer_profile,
            "mentioned_crop": mentioned_crop,
            "matched_field": matched_field,
            "fields": fields,
        }

        response_dict = None

        # Attempt Gemini API if a real key is provided
        if _has_real_key(self.gemini_key):
            try:
                response_dict = await self._call_gemini(user_message, farmer_profile, context)
            except Exception:
                response_dict = None

        # Attempt OpenAI if Gemini wasn't used or failed
        if not response_dict and _has_real_key(self.openai_key):
            try:
                response_dict = await self._call_openai(user_message, farmer_profile, context)
            except Exception:
                response_dict = None

        # Question-aware agricultural expert fallback
        if not response_dict:
            response_dict = generate_rule_based_answer(user_message, context, detected_lang)
            if response_dict.get("extra_tools"):
                for t in response_dict["extra_tools"]:
                    if t not in tools_used:
                        tools_used.append(t)

        is_hindi = response_dict.get("language", detected_lang) == "hi"
        disclaimer = (
            "⚠️ किसान सुरक्षा सूचना: यह सलाह मौसम डेटा और फसल अवस्था मॉडल पर आधारित है। रासायनिक उपचार या खाद देने से पहले स्थानीय कृषि विज्ञान केंद्र (KVK) से मार्गदर्शन लें।"
            if is_hindi else
            "⚠️ Farmer Safety Note: This advice is computed from real-time weather and crop-stage agronomic models. Always confirm chemical dosage with your local KVK or agricultural officer."
        )

        return {
            "answer": response_dict.get("answer", "सलाह तैयार नहीं हो सकी।"),
            "voice_text": response_dict.get("voice_text", "कृपया अपनी फसल की स्थिति का नियमित निरीक्षण करें।"),
            "language": response_dict.get("language", detected_lang),
            "confidence": response_dict.get("confidence", "High"),
            "why_this_advice": response_dict.get("why_this_advice", "मौसम एवं फसल अवस्था के विश्लेषण पर आधारित।"),
            "tools_used": tools_used,
            "weather_updated_at": weather_data.get("current", {}).get("updated_at", "अभी"),
            "disclaimer": disclaimer
        }

    async def _call_gemini(self, question: str, profile: dict, context: dict) -> Optional[Dict[str, Any]]:
        prompt = build_user_prompt(
            question,
            profile,
            context["crop_stage"],
            context["weather"],
            context["irrigation_advice"],
            context["spray_advice"],
            context["risks"]
        )
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": SYSTEM_PROMPT + "\n\n" + prompt}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.25,
                "response_mime_type": "application/json"
            }
        }

        for model in ("gemini-2.5-flash", "gemini-2.0-flash"):
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={self.gemini_key}"
            try:
                async with httpx.AsyncClient(timeout=12.0) as client:
                    resp = await client.post(url, json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
                        return parse_llm_json(raw_text)
            except Exception:
                continue
        return None

    async def _call_openai(self, question: str, profile: dict, context: dict) -> Optional[Dict[str, Any]]:
        prompt = build_user_prompt(
            question,
            profile,
            context["crop_stage"],
            context["weather"],
            context["irrigation_advice"],
            context["spray_advice"],
            context["risks"]
        )
        headers = {
            "Authorization": f"Bearer {self.openai_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.25,
            "response_format": {"type": "json_object"}
        }
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(f"{settings.OPENAI_BASE_URL}/chat/completions", headers=headers, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                raw_text = data["choices"][0]["message"]["content"]
                return parse_llm_json(raw_text)
        return None
