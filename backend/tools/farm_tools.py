import re
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from backend.services.weather_service import WeatherService
    from backend.services.crop_data import (
        calculate_crop_stage,
        SOIL_CHARACTERISTICS,
        CROPS_DATABASE,
        SEASONAL_INTELLIGENCE,
    )
    from backend.services.agronomy_rules import AgronomyRulesEngine
    from backend.services.crop_doctor_service import DISEASE_KNOWLEDGE_BASE
    from backend.services.schemes_service import GOVERNMENT_SCHEMES
except ImportError:
    from services.weather_service import WeatherService
    from services.crop_data import (
        calculate_crop_stage,
        SOIL_CHARACTERISTICS,
        CROPS_DATABASE,
        SEASONAL_INTELLIGENCE,
    )
    from services.agronomy_rules import AgronomyRulesEngine
    from services.crop_doctor_service import DISEASE_KNOWLEDGE_BASE
    from services.schemes_service import GOVERNMENT_SCHEMES


HINGLISH_MARKERS = {
    "kya", "kaise", "kab", "kahan", "kitna", "kyu", "kyon",
    "paani", "pani", "sinchai", "khad", "baarish", "barish",
    "fasal", "gehu", "gehun", "dhan", "sarson", "aloo", "tamatar",
    "kapas", "makka", "pyaz", "chana", "ganna", "chhidkaw", "dawa",
    "keeda", "rog", "katai", "bhav", "yojana", "batao",
    "chahiye", "karein", "karu", "hoga", "mera", "meri", "mere",
    "khet", "mitti", "beej", "buwai", "ropai", "mosam", "mausam",
    "namaste", "dhanyawad", "shukriya", "kripya", "hai", "hain", "karo", "ka", "ki", "ke"
}

ENGLISH_GRAMMAR_MARKERS = {
    "what", "where", "when", "which", "who", "whom", "whose", "why", "how",
    "is", "are", "was", "were", "can", "could", "should", "would", "will",
    "do", "does", "did", "have", "has", "had", "the", "my", "our", "your",
    "please", "tell", "check", "give", "show", "about", "there", "any"
}


def detect_question_language(user_question: str, fallback: str = "hi") -> str:
    """Detect whether the user asked in Hindi/Hinglish ('hi') or English ('en')."""
    text = (user_question or "").strip()
    if not text:
        return "hi" if fallback == "hi" else "en"

    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return "hi"

    words = set(re.findall(r"[a-zA-Z]+", text.lower()))
    hinglish_hits = len(words & HINGLISH_MARKERS)
    english_hits = len(words & ENGLISH_GRAMMAR_MARKERS)

    if hinglish_hits > english_hits:
        return "hi"
    if english_hits > 0:
        return "en"
    if hinglish_hits > 0:
        return "hi"
    if words:
        return "en"

    return "hi" if fallback == "hi" else "en"


# Tool 1: get_weather_forecast(location, days)
async def get_weather_forecast(location: str, days: int = 7) -> Dict[str, Any]:
    return await WeatherService.get_forecast(location, days)


# Tool 2: get_current_weather(location)
async def get_current_weather(location: str) -> Dict[str, Any]:
    forecast = await WeatherService.get_forecast(location, 1)
    return {
        "location": forecast.get("location"),
        "current": forecast.get("current"),
        "is_demo": forecast.get("is_demo", False),
    }


# Tool 3: get_crop_stage(crop, sowing_date, current_date=None)
def get_crop_stage(crop: str, sowing_date: str, current_date: Optional[str] = None) -> Dict[str, Any]:
    return calculate_crop_stage(crop, sowing_date)


# Tool 4: get_soil_information(soil_type)
def get_soil_information(soil_type: str) -> Dict[str, Any]:
    key = soil_type.lower().strip()
    return SOIL_CHARACTERISTICS.get(key, SOIL_CHARACTERISTICS["unknown"])


# Tool 5: get_crop_advisory(crop, crop_stage)
def get_crop_advisory(crop: str, crop_stage: str) -> Dict[str, Any]:
    crop_key = crop.lower().strip()
    crop_info = CROPS_DATABASE.get(crop_key, CROPS_DATABASE.get("wheat", {}))
    stages = crop_info.get("stages", [])
    matching = next((s for s in stages if crop_stage.lower() in s["stage"].lower()), None)
    if not matching and len(stages) > 0:
        matching = stages[0]

    return {
        "crop": crop_info.get("name_en", crop),
        "stage": matching.get("stage") if matching else crop_stage,
        "water_need": matching.get("water_need") if matching else "Normal",
        "advice_hi": matching.get("advice_hi") if matching else "नियमित निगरानी रखें।",
        "advice_en": matching.get("advice_en") if matching else "Maintain regular scouting.",
    }


# Tool 6: calculate_irrigation_advice(weather_data, crop_stage, soil_type, irrigation_method)
def calculate_irrigation_advice(
    weather_data: Dict[str, Any],
    crop_stage: Dict[str, Any],
    soil_type: str = "loamy",
    irrigation_method: str = "canal",
) -> Dict[str, Any]:
    return AgronomyRulesEngine.evaluate_irrigation(weather_data, crop_stage, soil_type, irrigation_method)


# Tool 7: calculate_spray_advice(weather_data, crop_stage)
def calculate_spray_advice(
    weather_data: Dict[str, Any],
    crop_stage: Dict[str, Any],
) -> Dict[str, Any]:
    return AgronomyRulesEngine.evaluate_spray(weather_data, crop_stage)


# Tool 8: calculate_weather_risks(weather_data, crop_stage)
def calculate_weather_risks(
    weather_data: Dict[str, Any],
    crop_stage: Dict[str, Any],
) -> List[Dict[str, Any]]:
    return AgronomyRulesEngine.evaluate_weather_risks(weather_data, crop_stage)


# Tool 9: generate_daily_briefing(farm_profile, weather_data, crop_stage)
def generate_daily_briefing(
    farm_profile: Dict[str, Any],
    weather_data: Dict[str, Any],
    crop_stage: Dict[str, Any],
) -> Dict[str, Any]:
    return AgronomyRulesEngine.generate_daily_briefing(farm_profile, weather_data, crop_stage)


def _has_any(text: str, keywords: List[str]) -> bool:
    for kw in keywords:
        if any("\u0900" <= ch <= "\u097f" for ch in kw):
            if kw in text:
                return True
        elif " " in kw:
            if kw in text:
                return True
        else:
            if re.search(rf"\b{re.escape(kw)}\b", text):
                return True
    return False


def _match_disease(q_lower: str, crop_key: str) -> Optional[Dict[str, Any]]:
    best: Optional[Dict[str, Any]] = None
    best_score = 0
    for entry in DISEASE_KNOWLEDGE_BASE:
        score = 0
        if entry["crop"] == crop_key:
            score += 30
        kw_hits = 0
        for kw in entry.get("keywords", []):
            if kw in q_lower:
                kw_hits += 1
                score += 20
        if kw_hits > 0 and score > best_score:
            best_score = score
            best = entry
    if not best:
        best = next((d for d in DISEASE_KNOWLEDGE_BASE if d["crop"] == crop_key), None)
    return best


def _match_schemes(q_lower: str) -> List[Dict[str, Any]]:
    matches = []
    scheme_keywords = {
        "PM-KISAN": ["pm kisan", "pm-kisan", "pmkisan", "samman nidhi", "6000", "2000", "सम्मान निधि", "पीएम किसान"],
        "PMFBY": ["pmfby", "bima", "insurance", "claim", "damage", "बीमा", "फसल बीमा", "मुआवजा"],
        "KCC": ["kcc", "credit card", "loan", "interest", "bank", "केसीसी", "क्रेडिट कार्ड", "कर्ज", "ऋण", "ब्याज"],
        "PMKSY": ["pmksy", "drip", "sprinkler", "micro irrigation", "ड्रिप", "स्प्रिंकलर", "प्रति बूंद"],
        "SMAM": ["smam", "tractor", "machinery", "equipment", "rotavator", "ट्रेक्टर", "ट्रैक्टर", "यंत्र", "मशीन"],
    }
    for s in GOVERNMENT_SCHEMES:
        code = s["scheme_code"]
        if any(k in q_lower for k in scheme_keywords.get(code, [])):
            matches.append(s)
    return matches or GOVERNMENT_SCHEMES[:3]


# Tool 10: generate_answer(user_question, context)
def generate_rule_based_answer(user_question: str, context: Dict[str, Any], language: str = "hi") -> Dict[str, Any]:
    q_lower = (user_question or "").lower().strip()
    weather = context.get("weather", {})
    current_w = weather.get("current", {})
    daily = weather.get("daily", [])
    crop_st = context.get("crop_stage", {})
    irr_adv = context.get("irrigation_advice", {})
    spray_adv = context.get("spray_advice", {})
    risks = context.get("risks", [])
    soil_info = context.get("soil_info", SOIL_CHARACTERISTICS["loamy"])
    soil_type = context.get("soil_type", "loamy")
    farmer_profile = context.get("farmer_profile", {})
    fields = context.get("fields", [])

    farmer_name = farmer_profile.get("full_name") or farmer_profile.get("name") or "किसान"
    first_name = farmer_name.split()[0].replace("(", "").replace(")", "").strip()
    location_label = weather.get("location") or farmer_profile.get("village_or_district", "your area")

    crop_name_hi = crop_st.get("crop_hindi", "गेहूँ")
    crop_name_en = crop_st.get("crop", "Wheat")
    crop_key = crop_name_en.lower().split()[0].strip()
    if crop_key == "rice":
        crop_key = "rice"
    crop_db = CROPS_DATABASE.get(crop_key, CROPS_DATABASE["wheat"])

    stage_hi = crop_st.get("stage_hindi", crop_st.get("current_stage", "वृद्धि अवस्था"))
    stage_en = crop_st.get("current_stage", "Growth Stage")
    days_done = crop_st.get("days_since_sowing", 32)
    total_days = crop_st.get("total_duration_days", 135)
    remaining_days = max(0, total_days - days_done)

    temp = current_w.get("temperature", 26.0)
    humidity = current_w.get("humidity", 55)
    rain_p = current_w.get("rain_probability", 10)
    wind = current_w.get("wind_speed", 8.0)
    condition = current_w.get("weather_condition", "Clear")

    lang = detect_question_language(user_question, fallback=language)
    is_hindi = lang == "hi"
    extra_tools: List[str] = []

    # 1. Government Schemes / Subsidy / Loan / Insurance
    if _has_any(q_lower, [
        "scheme", "schemes", "yojana", "pm kisan", "pm-kisan", "pmkisan",
        "pmfby", "bima", "insurance", "kcc", "credit card", "loan",
        "subsidy", "pmksy", "smam", "योजना", "योजनाएं", "सब्सिडी",
        "अनुदान", "बीमा", "कर्ज", "ऋण", "सम्मान निधि", "केसीसी", "मुआवजा"
    ]):
        extra_tools.append("lookup_government_schemes")
        matched_schemes = _match_schemes(q_lower)
        if is_hindi:
            lines = []
            for s in matched_schemes:
                lines.append(
                    f"• **{s['name_hi']}**\n"
                    f"  लाभ: {s.get('benefit_amount', s['description_hi'])}\n"
                    f"  पात्रता: {s['eligibility_hi']}\n"
                    f"  दस्तावेज़: {s['documents_hi']}\n"
                    f"  आधिकारिक पोर्टल: {s['official_url']}"
                )
            ans = (
                f"राम-राम {first_name} जी! 🙏\n\n"
                f"आपके प्रश्न के अनुसार प्रमुख **सरकारी कृषि योजनाएं**:\n\n"
                + "\n\n".join(lines)
                + "\n\n💡 आप खेतसूत्र के **'सरकारी योजनाएं'** सेक्शन में भी सभी विवरण देख सकते हैं।"
            )
            voice = f"राम-राम {first_name} जी, {matched_schemes[0]['name_hi']} के तहत {matched_schemes[0].get('benefit_amount', 'वित्तीय सहायता')} उपलब्ध है।"
            why = "भारत सरकार की सत्यापित कृषि योजनाओं के डेटाबेस पर आधारित।"
        else:
            lines = []
            for s in matched_schemes:
                lines.append(
                    f"• **{s['name_en']}**\n"
                    f"  Benefit: {s.get('benefit_amount', s['description_en'])}\n"
                    f"  Eligibility: {s['eligibility_en']}\n"
                    f"  Documents: {s['documents_en']}\n"
                    f"  Official Portal: {s['official_url']}"
                )
            ans = (
                f"Hello {first_name} ji! 👋\n\n"
                f"Here are the relevant **Government Agricultural Schemes** for your query:\n\n"
                + "\n\n".join(lines)
                + "\n\n💡 You can also check full checklists in KhetSutra's **Govt Schemes** page."
            )
            voice = f"Hello {first_name} ji, under {matched_schemes[0]['name_en']}, {matched_schemes[0].get('benefit_amount', 'benefits are available')}."
            why = "Retrieved from verified Government of India agricultural schemes catalog."
        return {
            "answer": ans,
            "voice_text": voice,
            "language": "hi" if is_hindi else "en",
            "confidence": "High",
            "why_this_advice": why,
            "extra_tools": extra_tools,
        }

    # 2. Mandi Prices / Market / MSP / Selling
    if _has_any(q_lower, [
        "mandi", "price", "prices", "rate", "rates", "bhav", "sell", "selling",
        "msp", "market", "quintal", "मंडी", "भाव", "दाम", "रेट", "बेचना", "बिक्री", "एमएसपी"
    ]):
        extra_tools.append("mandi_price_guidance")
        if is_hindi:
            ans = (
                f"राम-राम {first_name} जी! 🙏\n\n"
                f"**{crop_name_hi} मंडी भाव व बिक्री सलाह:**\n\n"
                f"• **लाइव मंडी भाव देखें:** आपके क्षेत्र ({location_label}) की ताज़ा मंडी दरें देखने के लिए खेतसूत्र के **'मंडी भाव (Mandi Prices)'** पेज पर जाएं और **{crop_name_hi}** चुनें।\n"
                f"• **बेहतर दाम पाने के उपाय:** बिक्री से पहले दाने अच्छी तरह सुखाएं (नमी 12% से कम रखें) और छनाई-ग्रेडिंग करके मंडी ले जाएं।\n"
                f"• **तुलना करें:** कम से कम 2-3 नजदीकी मंडियों के मॉडल भाव और ढुलाई खर्च की तुलना करने के बाद ही फसल बेचें।"
            )
            voice = f"राम-राम {first_name} जी, {crop_name_hi} के ताजा मंडी भाव देखने के लिए खेतसूत्र के मंडी भाव सेक्शन का उपयोग करें और बेचने से पहले फसल को अच्छी तरह सुखाएं।"
            why = f"किसान के स्थान ({location_label}) और {crop_name_hi} विपणन मानकों पर आधारित।"
        else:
            ans = (
                f"Hello {first_name} ji! 👋\n\n"
                f"**Mandi Price & Selling Guidance for {crop_name_en}:**\n\n"
                f"• **Check Live Local Rates:** Open the **Mandi Prices** section in KhetSutra and select **{crop_name_en}** to view latest government-reported rates near **{location_label}**.\n"
                f"• **Maximize Your Rate:** Ensure grain moisture is below 12% and clean/grade produce before arrival to get top modal prices.\n"
                f"• **Compare Net Return:** Always compare modal price minus transport cost across 2–3 nearby mandis before selling."
            )
            voice = f"Hello {first_name} ji, check live {crop_name_en} rates in KhetSutra's Mandi Prices page and ensure low moisture for better prices."
            why = f"Based on your location ({location_label}) and APMC produce grading standards."
        return {
            "answer": ans,
            "voice_text": voice,
            "language": "hi" if is_hindi else "en",
            "confidence": "High",
            "why_this_advice": why,
            "extra_tools": extra_tools,
        }

    # 3. Specific Disease / Pest / Leaf Symptom Questions
    if _has_any(q_lower, [
        "disease", "pest", "fungus", "virus", "rust", "blight", "aphid", "mahu", "chepa",
        "whitefly", "leaf curl", "curl", "curling", "blast", "bollworm", "armyworm",
        "borer", "wilt", "red rot", "mildew", "powdery", "spot", "spots", "yellowing",
        "yellow leaves", "termite", "insect", "insects", "worm", "caterpillar",
        "रोग", "बीमारी", "कीट", "कीड़ा", "फफूंद", "रतुआ", "झुलसा", "माहू", "चेपा",
        "सफेद मक्खी", "कुंचन", "ब्लास्ट", "सुंडी", "इल्ली", "उकठा", "धब्बे", "पीलापन", "दीमक"
    ]):
        extra_tools.append("crop_pathology_knowledge_base")
        matched_disease = _match_disease(q_lower, crop_key)
        if matched_disease:
            if is_hindi:
                ans = (
                    f"राम-राम {first_name} जी! 🙏\n\n"
                    f"**{crop_name_hi} में संभावित समस्या:** {matched_disease['name_hi']}\n"
                    f"• **लक्षण:** {matched_disease['symptoms_hi']}\n"
                    f"• **गंभीरता:** {matched_disease['severity']} ({matched_disease['confidence']})\n\n"
                    f"**सुरक्षित प्रबंधन व उपचार (ICAR निर्देश):**\n{matched_disease['preventive_hi']}\n\n"
                    f"📸 **सटीक जांच:** पत्तियों की फोटो के साथ जांच करने के लिए खेतसूत्र का **'एआई फसल डॉक्टर (Crop Doctor)'** भी उपयोग करें।"
                )
                voice = f"राम-राम {first_name} जी, {crop_name_hi} में {matched_disease['name_hi']} के लक्षण हो सकते हैं। कृपया खेत की जांच करें और नीम आधारित या केवीके सलाह अनुसार उपचार करें।"
                why = f"{crop_name_hi} की रोग प्रोफ़ाइल और वर्तमान नमी ({humidity}%) व तापमान ({temp}°C) के आधार पर।"
            else:
                ans = (
                    f"Hello {first_name} ji! 👋\n\n"
                    f"**Likely {crop_name_en} Issue:** {matched_disease['name_en']}\n"
                    f"• **Key Symptoms:** {matched_disease['symptoms_en']}\n"
                    f"• **Severity:** {matched_disease['severity']} ({matched_disease['confidence']})\n\n"
                    f"**Recommended Management (ICAR Guidance):**\n{matched_disease['preventive_en']}\n\n"
                    f"📸 **Visual Check:** You can also upload a leaf photo in KhetSutra's **AI Crop Doctor** for targeted analysis."
                )
                voice = f"Hello {first_name} ji, your {crop_name_en} symptoms match {matched_disease['name_en']}. Follow preventive management and verify with KVK."
                why = f"Matched against {crop_name_en} pathology database and current microclimate ({temp}°C, {humidity}% humidity)."
            return {
                "answer": ans,
                "voice_text": voice,
                "language": "hi" if is_hindi else "en",
                "confidence": "High",
                "why_this_advice": why,
                "extra_tools": extra_tools,
            }

    # 4. Irrigation / Water Management
    if _has_any(q_lower, [
        "irrigate", "irrigation", "water", "watering", "paani", "pani", "sinchai",
        "drip", "sprinkler", "palewa", "moisture", "सिंचाई", "पानी", "पलेवा", "ड्रिप", "स्प्रिंकलर", "नमी"
    ]):
        irr_rec = irr_adv.get("recommendation", "")
        irr_reason = irr_adv.get("reason", "")
        soil_note = irr_adv.get("soil_note", "")
        rain_24 = irr_adv.get("rain_prob_24h", rain_p)
        rain_48 = irr_adv.get("rain_prob_48h", rain_p)

        if is_hindi:
            ans = (
                f"राम-राम {first_name} जी! 🙏\n\n"
                f"**सिंचाई सलाह ({crop_name_hi} — {stage_hi}):**\n"
                f"• **निर्णय:** {irr_adv.get('status_hi', 'सिंचाई जांचें')} — {irr_rec}\n\n"
                f"**ऐसा क्यों?**\n"
                f"• {irr_reason}\n"
                f"• अगले 24-48 घंटों में बारिश की संभावना: **{rain_24}% / {rain_48}%**, हवा: **{wind} km/h**।\n"
                f"• फसल की पानी की आवश्यकता: **{crop_st.get('stage_water_need_hi', crop_st.get('stage_water_need', 'मध्यम'))}**।\n\n"
                f"💡 **मिट्टी व समय सुझाव:** {soil_note} सिंचाई सुबह 6-9 बजे या शाम 4 बजे के बाद ही करें।"
            )
            voice = f"राम-राम {first_name} जी, {crop_name_hi} में सिंचाई सलाह: {irr_adv.get('status_hi', '')}। {irr_rec}"
            why = f"वर्षा संभावना ({rain_24}%–{rain_48}%), मिट्टी ({soil_type}), और {stage_hi} अवस्था पर आधारित।"
        else:
            ans = (
                f"Hello {first_name} ji! 👋\n\n"
                f"**Irrigation Advice ({crop_name_en} — {stage_en}):**\n"
                f"• **Decision:** {irr_adv.get('status', 'Check Moisture')} — {irr_rec}\n\n"
                f"**Why this decision?**\n"
                f"• Next 24h / 48h rain probability in {location_label} is **{rain_24}% / {rain_48}%** with **{wind} km/h** wind.\n"
                f"• Crop water requirement at **{stage_en}**: **{crop_st.get('stage_water_need', 'Moderate')}**.\n"
                f"• Soil profile ({soil_type.capitalize()}): {soil_info.get('advice_en', irr_adv.get('soil_note', ''))}\n\n"
                f"💡 **Practical Tip:** Irrigate early morning or late evening to cut evaporation loss."
            )
            voice = f"Hello {first_name} ji, irrigation status for {crop_name_en} is {irr_adv.get('status', 'monitor moisture')} with {rain_24} percent rain chance."
            why = f"Driven by 48h rain forecast ({rain_24}%–{rain_48}%), {soil_type} soil retention, and {stage_en} stage."
        return {
            "answer": ans,
            "voice_text": voice,
            "language": "hi" if is_hindi else "en",
            "confidence": "High",
            "why_this_advice": why,
            "extra_tools": extra_tools,
        }

    # 5. Spraying / Pesticide / Fungicide / Weed Control
    if _has_any(q_lower, [
        "spray", "spraying", "keetnashak", "dawa", "pesticide", "fungicide",
        "herbicide", "weed", "weeds", "chhidkaw", "कीटनाशक", "दवा", "स्प्रे",
        "छिड़काव", "खरपतवार", "घास", "निराई"
    ]):
        spray_rec = spray_adv.get("recommendation", "")
        spray_reason = spray_adv.get("reason", "")
        is_weed = _has_any(q_lower, ["weed", "weeds", "herbicide", "खरपतवार", "घास", "निराई"])

        if is_hindi:
            weed_block = (
                f"\n\n🌿 **खरपतवार प्रबंधन:** {crop_name_hi} में शुरुआती 30-40 दिनों में निराई-गुड़ाई सबसे सुरक्षित व प्रभावी है। यदि खरपतवारनाशी स्प्रे आवश्यक हो तो मिट्टी में हल्की नमी होने पर ही KVK अनुशंसित दवा उपयोग करें।"
                if is_weed else ""
            )
            ans = (
                f"राम-राम {first_name} जी! 🙏\n\n"
                f"**स्प्रे (छिड़काव) सलाह ({crop_name_hi}):**\n"
                f"• **स्थिति:** {spray_adv.get('status_hi', '')} — {spray_rec}\n\n"
                f"**मौसम कारण:**\n"
                f"• {spray_reason}\n"
                f"• वर्तमान हवा गति: **{wind} km/h** (सुरक्षित सीमा < 15 km/h), बारिश संभावना: **{rain_p}%**।"
                f"{weed_block}\n\n"
                f"⚠️ **सुरक्षा:** केवल शांत सुबह या शाम में ही स्प्रे करें और मास्क व दस्ताने अवश्य पहनें।"
            )
            voice = f"राम-राम {first_name} जी, स्प्रे सलाह: {spray_adv.get('status_hi', '')}। हवा की गति {wind} किलोमीटर प्रति घंटा है।"
            why = f"हवा की गति ({wind} km/h), तापमान ({temp}°C) और वर्षा जोखिम ({rain_p}%) पर आधारित।"
        else:
            weed_block = (
                f"\n\n🌿 **Weed Management:** Mechanical hoeing/weeding in the first 30–40 days is safest for {crop_name_en}. If selective herbicide is needed, apply only on moist soil per KVK guidance."
                if is_weed else ""
            )
            ans = (
                f"Hello {first_name} ji! 👋\n\n"
                f"**Spray Window Advice ({crop_name_en}):**\n"
                f"• **Status:** {spray_adv.get('status', 'Check Wind')} — {spray_rec}\n\n"
                f"**Weather Rationale:**\n"
                f"• Wind speed is **{wind} km/h** (safe threshold < 15 km/h) and rain probability is **{rain_p}%** at **{temp}°C**."
                f"{weed_block}\n\n"
                f"⚠️ **Safety Tip:** Spray during calm morning/evening hours, follow label dosage, and wear a mask and gloves."
            )
            voice = f"Hello {first_name} ji, spray status is {spray_adv.get('status', 'favorable')}. Wind speed is {wind} kilometers per hour."
            why = f"Calculated from wind speed ({wind} km/h), temperature ({temp}°C), and rain probability ({rain_p}%)."
        return {
            "answer": ans,
            "voice_text": voice,
            "language": "hi" if is_hindi else "en",
            "confidence": "High",
            "why_this_advice": why,
            "extra_tools": extra_tools,
        }

    # 6. Weather / Rain / Temperature / Frost / Heatwave
    if _has_any(q_lower, [
        "rain", "rainfall", "baarish", "barish", "cloud", "badal", "mosam", "mausam",
        "weather", "forecast", "temp", "temperature", "heat", "heatwave", "cold",
        "frost", "pala", "wind", "storm", "humidity", "मौसम", "बारिश", "वर्षा",
        "पानी गिरेगा", "तापमान", "गर्मी", "लू", "ठंड", "पाला", "हवा", "आंधी", "बादल"
    ]):
        peak_rain = max([d.get("rain_probability", 0) for d in daily]) if daily else rain_p
        total_rain_7d = round(sum([d.get("precipitation_sum", 0.0) for d in daily]), 1) if daily else 0.0
        min_temp_7d = min([d.get("temp_min", temp) for d in daily]) if daily else temp
        max_temp_7d = max([d.get("temp_max", temp) for d in daily]) if daily else temp
        rainy_days = [d.get("day_name", d.get("date", "")) for d in daily if d.get("rain_probability", 0) >= 40]

        if is_hindi:
            rain_summary = (
                f"अगले 7 दिनों में **{', '.join(rainy_days[:3])}** के आसपास बारिश की संभावना अधिक है (अधिकतम {peak_rain}%, कुल ~{total_rain_7d} मिमी)। जल निकासी साफ रखें और स्प्रे/सिंचाई टालें।"
                if rainy_days or peak_rain >= 40
                else f"आने वाले 7 दिनों में भारी बारिश की संभावना कम है (अधिकतम {peak_rain}%)। खेत के सामान्य कार्य, निराई व सिंचाई सुरक्षित रूप से किए जा सकते हैं।"
            )
            risk_note = f"\n• **चेतावनी:** {risks[0]['title']} — {risks[0]['message']}" if risks else ""
            ans = (
                f"राम-राम {first_name} जी! 🙏\n\n"
                f"**{location_label} का ताज़ा मौसम पूर्वानुमान:**\n"
                f"• वर्तमान तापमान: **{temp}°C** ({condition})\n"
                f"• आज बारिश संभावना: **{rain_p}%** | नमी: **{humidity}%** | हवा: **{wind} km/h**\n"
                f"• 7-दिवसीय तापमान दायरा: **{min_temp_7d}°C से {max_temp_7d}°C**\n\n"
                f"**खेत पर प्रभाव:**\n"
                f"{rain_summary}"
                f"{risk_note}"
            )
            voice = f"राम-राम {first_name} जी, आज तापमान {temp} डिग्री और बारिश की संभावना {rain_p} प्रतिशत है। अगले हफ्ते अधिकतम बारिश संभावना {peak_rain} प्रतिशत है।"
            why = f"{location_label} के 7-दिवसीय लाइव मौसम पूर्वानुमान डेटा पर आधारित।"
        else:
            rain_summary = (
                f"Higher rain chance is expected around **{', '.join(rainy_days[:3])}** (peak **{peak_rain}%**, ~{total_rain_7d} mm total). Keep drainage channels clear and postpone spraying/irrigation before rain."
                if rainy_days or peak_rain >= 40
                else f"No major rainfall is expected over the next 7 days (peak probability **{peak_rain}%**). Field work, weeding, and planned irrigation can proceed normally."
            )
            risk_note = f"\n• **Active Alert:** {risks[0]['title']} — {risks[0]['message']}" if risks else ""
            ans = (
                f"Hello {first_name} ji! 👋\n\n"
                f"**Live Weather Forecast for {location_label}:**\n"
                f"• Current Temp: **{temp}°C** ({condition})\n"
                f"• Today's Rain Chance: **{rain_p}%** | Humidity: **{humidity}%** | Wind: **{wind} km/h**\n"
                f"• 7-Day Temp Range: **{min_temp_7d}°C to {max_temp_7d}°C**\n\n"
                f"**Farm Impact:**\n"
                f"{rain_summary}"
                f"{risk_note}"
            )
            voice = f"Hello {first_name} ji, temperature is {temp} degrees with {rain_p} percent rain chance today and peak {peak_rain} percent over 7 days."
            why = f"Derived from 7-day Open-Meteo forecast telemetry for {location_label}."
        return {
            "answer": ans,
            "voice_text": voice,
            "language": "hi" if is_hindi else "en",
            "confidence": "High",
            "why_this_advice": why,
            "extra_tools": extra_tools,
        }

    # 7. Fertilizer / Nutrition / Urea / DAP / Potash / Organic
    if _has_any(q_lower, [
        "khad", "urea", "dap", "npk", "potash", "zinc", "sulphur", "fertilizer",
        "nutrition", "nutrient", "manure", "compost", "organic", "urvarak",
        "खाद", "उर्वरक", "यूरिया", "डीएपी", "पोटाश", "जिंक", "जैविक", "गोबर", "पोषण"
    ]):
        stage_advice = crop_st.get("stage_description", "") if is_hindi else crop_st.get("stage_description_en", "")
        if is_hindi:
            ans = (
                f"राम-राम {first_name} जी! 🙏\n\n"
                f"**{crop_name_hi} पोषण एवं खाद प्रबंधन ({stage_hi}):**\n\n"
                f"• **वर्तमान अवस्था सलाह:** {stage_advice}\n"
                f"• **नाइट्रोजन (यूरिया) नियम:** यूरिया हमेशा 2-3 बराबर किस्तों में हल्की सिंचाई के बाद ही दें; एक साथ अधिक यूरिया देने से कीट व फफूंद रोग बढ़ते हैं।\n"
                f"• **संतुलित पोषण:** बुवाई के समय DAP/SSP व पोटाश (MOP) के साथ मिट्टी जांच अनुसार जिंक सल्फेट का प्रयोग पैदावार बढ़ाता है।\n"
                f"• **जैविक विकल्प:** सड़ी हुई गोबर की खाद या वर्मीकम्पोस्ट मिट्टी की जलधारण क्षमता सुधारती है।"
            )
            voice = f"राम-राम {first_name} जी, {crop_name_hi} के {stage_hi} पर यूरिया की संतुलित मात्रा हल्की सिंचाई के साथ दें और अतिरिक्त नाइट्रोजन से बचें।"
            why = f"{crop_name_hi} की {stage_hi} अवस्था व मृदा पोषण सिद्धांतों पर आधारित।"
        else:
            ans = (
                f"Hello {first_name} ji! 👋\n\n"
                f"**Nutrient & Fertilizer Guide for {crop_name_en} ({stage_en}):**\n\n"
                f"• **Current Stage Guidance:** {stage_advice}\n"
                f"• **Nitrogen (Urea) Rule:** Apply Urea in 2–3 split doses after light irrigation rather than all at once; excess nitrogen invites aphids and fungal rust.\n"
                f"• **Balanced NPK:** Ensure basal Phosphorus (DAP/SSP) and Potash (MOP) were applied as per soil health card, plus Zinc/Sulphur where deficient.\n"
                f"• **Soil Health:** Incorporate well-decomposed FYM or vermicompost before sowing to improve moisture retention."
            )
            voice = f"Hello {first_name} ji, for {crop_name_en} at {stage_en}, apply split nitrogen with light irrigation and avoid excess urea."
            why = f"Aligned with ICAR stage-wise nutrition guidelines for {crop_name_en}."
        return {
            "answer": ans,
            "voice_text": voice,
            "language": "hi" if is_hindi else "en",
            "confidence": "High",
            "why_this_advice": why,
            "extra_tools": extra_tools,
        }

    # 8. Sowing / Seeds / Varieties / Season / Growing Guide
    if _has_any(q_lower, [
        "sow", "sowing", "plant", "planting", "grow", "growing", "cultivate",
        "seed", "seeds", "variety", "varieties", "season", "rabi", "kharif", "zaid",
        "which crop", "buwai", "ropai", "beej", "kism",
        "बुवाई", "रोपाई", "बीज", "किस्म", "किस्में", "उगाना", "कैसे उगाएं",
        "कौन सी फसल", "रबी", "खरीफ", "जायद", "कब बोएं"
    ]):
        extra_tools.append("crop_seasonal_calendar")
        season_name = crop_db.get("season", "Rabi")
        s_intel = SEASONAL_INTELLIGENCE.get(season_name, SEASONAL_INTELLIGENCE["Rabi"])
        stages = crop_db.get("stages", [])
        first_stage = stages[0] if stages else {}
        if is_hindi:
            stage_list = "\n".join([f"  - {s['stage_hi']} (दिन {s['start_day']}–{s['end_day']})" for s in stages[:4]])
            ans = (
                f"राम-राम {first_name} जी! 🙏\n\n"
                f"**{crop_name_hi} बुवाई एवं खेती मार्गदर्शिका ({crop_db.get('season_hi', season_name)} मौसम):**\n\n"
                f"• **कुल फसल अवधि:** लगभग **{total_days} दिन** ({s_intel.get('months_hi', '')})\n"
                f"• **बुवाई व बीज उपचार:** प्रमाणित एवं रोगरोधी किस्म के बीज चुनें और बुवाई से पहले ट्राइकोडर्मा या अनुशंसित बीजोपचार करें। {first_stage.get('advice_hi', '')}\n"
                f"• **प्रमुख विकास चरण:**\n{stage_list}\n\n"
                f"📅 विस्तृत चरण-दर-चरण योजना के लिए खेतसूत्र का **'मौसमी मार्गदर्शिका (Seasonal Planner)'** देखें।"
            )
            voice = f"राम-राम {first_name} जी, {crop_name_hi} {crop_db.get('season_hi', season_name)} मौसम की फसल है जिसकी कुल अवधि लगभग {total_days} दिन है।"
            why = f"{crop_name_hi} फसल चक्र और {season_name} मौसमी पंचांग पर आधारित।"
        else:
            stage_list = "\n".join([f"  - {s['stage']} (Days {s['start_day']}–{s['end_day']})" for s in stages[:4]])
            ans = (
                f"Hello {first_name} ji! 👋\n\n"
                f"**{crop_name_en} Sowing & Cultivation Guide ({season_name} Season):**\n\n"
                f"• **Crop Cycle Duration:** ~**{total_days} days** ({s_intel.get('months_en', '')})\n"
                f"• **Seed & Pre-Sowing Care:** Use certified disease-resistant varieties and treat seeds before sowing. {first_stage.get('advice_en', '')}\n"
                f"• **Key Growth Phases:**\n{stage_list}\n\n"
                f"📅 Open **Seasonal Planner** in KhetSutra for complete stage-by-stage care."
            )
            voice = f"Hello {first_name} ji, {crop_name_en} is a {season_name} season crop with an average duration of {total_days} days."
            why = f"Based on {crop_name_en} phenology model and {season_name} seasonal intelligence."
        return {
            "answer": ans,
            "voice_text": voice,
            "language": "hi" if is_hindi else "en",
            "confidence": "High",
            "why_this_advice": why,
            "extra_tools": extra_tools,
        }

    # 9. Harvesting / Maturity / Storage
    if _has_any(q_lower, [
        "harvest", "harvesting", "mature", "maturity", "ripe", "ripening",
        "storage", "store", "threshing", "katai", "katayi", "cutting",
        "कटाई", "काटना", "पकने", "भंडारण", "मड़ाई", "थ्रेशिंग"
    ]):
        dry_days = sum(1 for d in daily[:3] if d.get("rain_probability", 0) < 25)
        if is_hindi:
            weather_win = (
                "अगले 3 दिन मौसम सूखा दिख रहा है — यदि फसल पकी है तो कटाई अनुकूल है।"
                if dry_days >= 3
                else "आगामी दिनों में हल्की बारिश की संभावना है; कटी फसल को तिरपाल से ढकने की व्यवस्था रखें।"
            )
            ans = (
                f"राम-राम {first_name} जी! 🙏\n\n"
                f"**{crop_name_hi} कटाई एवं भंडारण सलाह:**\n\n"
                f"• **वर्तमान स्थिति:** फसल **{stage_hi}** में है (लगभग **{days_done}/{total_days} दिन** पूरे, कटाई में अनुमानित **~{remaining_days} दिन** शेष)।\n"
                f"• **परिपक्वता संकेत:** जब 80-85% फसल सुनहरी-भूरी हो जाए और दाने में नमी 12-14% रहे, तभी कटाई करें।\n"
                f"• **सिंचाई रोकें:** कटाई से 10-12 दिन पहले पानी पूरी तरह बंद कर दें।\n"
                f"• **मौसम खिड़की:** {weather_win}"
            )
            voice = f"राम-राम {first_name} जी, {crop_name_hi} में कटाई के लिए लगभग {remaining_days} दिन शेष हैं। दानों के सुनहरे होने पर और सूखे मौसम में कटाई करें।"
            why = f"बुवाई अवधि ({days_done}/{total_days} दिन) और 3-दिवसीय शुष्क मौसम विश्लेषण पर आधारित।"
        else:
            weather_win = (
                "Next 3 days look dry — favorable if the crop has reached physiological maturity."
                if dry_days >= 3
                else "Rain probability exists in the short forecast; keep tarpaulins ready for harvested produce."
            )
            ans = (
                f"Hello {first_name} ji! 👋\n\n"
                f"**Harvest & Storage Guidance for {crop_name_en}:**\n\n"
                f"• **Current Progress:** **{stage_en}** ({days_done}/{total_days} days completed, ~**{remaining_days} days** remaining to typical maturity).\n"
                f"• **Harvest Readiness:** Harvest when 80–85% of ears/pods turn golden-brown and grain moisture drops to 12–14%.\n"
                f"• **Pre-Harvest Prep:** Stop irrigation 10–12 days prior to harvesting.\n"
                f"• **Weather Window:** {weather_win}"
            )
            voice = f"Hello {first_name} ji, {crop_name_en} is at day {days_done} of {total_days} with roughly {remaining_days} days remaining."
            why = f"Computed from crop duration ({days_done}/{total_days} days) and 3-day dry weather window."
        return {
            "answer": ans,
            "voice_text": voice,
            "language": "hi" if is_hindi else "en",
            "confidence": "High",
            "why_this_advice": why,
            "extra_tools": extra_tools,
        }

    # 10. Soil / Drainage / Land
    if _has_any(q_lower, [
        "soil", "mitti", "loamy", "clay", "sandy", "black soil", "ph", "drainage",
        "मिट्टी", "दोमट", "चिकनी", "बलुई", "काली", "जल निकासी"
    ]):
        if is_hindi:
            ans = (
                f"राम-राम {first_name} जी! 🙏\n\n"
                f"**मिट्टी प्रबंधन सलाह ({soil_type.capitalize()} मिट्टी):**\n\n"
                f"• **जल धारण क्षमता:** {soil_info.get('water_retention', 'Medium')}\n"
                f"• **जल निकासी:** {soil_info.get('drainage', 'Good')}\n"
                f"• **प्रमुख सुझाव:** {soil_info.get('advice_hi', '')}\n\n"
                f"💡 हर 2-3 साल में मृदा स्वास्थ्य कार्ड (Soil Health Card) जांच करवाकर जैविक खाद व सूक्ष्म पोषक तत्व दें।"
            )
            voice = f"राम-राम {first_name} जी, आपकी मिट्टी की जल धारण क्षमता {soil_info.get('water_retention', 'मध्यम')} है। {soil_info.get('advice_hi', '')}"
            why = f"खेत की {soil_type} मिट्टी की जलधारण व निकासी विशेषता पर आधारित।"
        else:
            ans = (
                f"Hello {first_name} ji! 👋\n\n"
                f"**Soil Management Advice ({soil_type.capitalize()} Soil):**\n\n"
                f"• **Water Retention:** {soil_info.get('water_retention', 'Medium')}\n"
                f"• **Drainage:** {soil_info.get('drainage', 'Good')}\n"
                f"• **Practical Advice:** {soil_info.get('advice_en', '')}\n\n"
                f"💡 Conduct a Soil Health Card test every 2–3 years to optimize organic carbon and micronutrients."
            )
            voice = f"Hello {first_name} ji, your {soil_type} soil has {soil_info.get('water_retention', 'medium')} water retention. {soil_info.get('advice_en', '')}"
            why = f"Derived from soil infiltration and water retention characteristics for {soil_type} soil."
        return {
            "answer": ans,
            "voice_text": voice,
            "language": "hi" if is_hindi else "en",
            "confidence": "High",
            "why_this_advice": why,
            "extra_tools": extra_tools,
        }

    # 11. My Farm / Field Status / Crop Stage
    if _has_any(q_lower, [
        "my farm", "my field", "fields", "stage", "status", "progress", "how old",
        "मेरा खेत", "मेरे खेत", "अवस्था", "स्थिति", "कितने दिन", "फसल कैसी"
    ]):
        if is_hindi:
            field_lines = []
            for f in fields[:4]:
                st = calculate_crop_stage(f.get("crop_name", "wheat"), f.get("sowing_date", ""))
                field_lines.append(
                    f"• **{f.get('field_name')}** ({st['crop_hindi']}, {f.get('area')} एकड़): {st['stage_hindi']} — दिन {st['days_since_sowing']}/{st['total_duration_days']} ({st['progress_percentage']}%)"
                )
            fields_block = "\n".join(field_lines) if field_lines else f"• **{crop_name_hi}**: {stage_hi} (दिन {days_done}/{total_days})"
            ans = (
                f"राम-राम {first_name} जी! 🙏\n\n"
                f"**आपके खेतों की ताज़ा स्थिति ({location_label}):**\n\n"
                f"{fields_block}\n\n"
                f"• **आज का मौसम:** {temp}°C, बारिश संभावना {rain_p}%\n"
                f"• **आज की सिंचाई सलाह:** {irr_adv.get('recommendation', '')}"
            )
            voice = f"राम-राम {first_name} जी, आपकी मुख्य फसल {crop_name_hi} अभी {stage_hi} में है और {days_done} दिन पूरे हो चुके हैं।"
            why = "किसान के दर्ज खेत विवरण और फसल कैलेंडर के आधार पर।"
        else:
            field_lines = []
            for f in fields[:4]:
                st = calculate_crop_stage(f.get("crop_name", "wheat"), f.get("sowing_date", ""))
                field_lines.append(
                    f"• **{f.get('field_name')}** ({st['crop']}, {f.get('area')} Acres): {st['current_stage']} — Day {st['days_since_sowing']}/{st['total_duration_days']} ({st['progress_percentage']}%)"
                )
            fields_block = "\n".join(field_lines) if field_lines else f"• **{crop_name_en}**: {stage_en} (Day {days_done}/{total_days})"
            ans = (
                f"Hello {first_name} ji! 👋\n\n"
                f"**Live Status of Your Farm ({location_label}):**\n\n"
                f"{fields_block}\n\n"
                f"• **Today's Weather:** {temp}°C, Rain Chance {rain_p}%\n"
                f"• **Irrigation Advice:** {irr_adv.get('recommendation', '')}"
            )
            voice = f"Hello {first_name} ji, your {crop_name_en} crop is in {stage_en} at day {days_done} of {total_days}."
            why = "Compiled from your registered field records and growth stage calendar."
        return {
            "answer": ans,
            "voice_text": voice,
            "language": "hi" if is_hindi else "en",
            "confidence": "High",
            "why_this_advice": why,
            "extra_tools": extra_tools,
        }

    # 12. Greetings / Gratitude
    if _has_any(q_lower, [
        "hi", "hello", "hey", "namaste", "ram ram", "good morning", "good evening",
        "thanks", "thank you", "help", "नमस्ते", "राम राम", "प्रणाम", "धन्यवाद", "शुक्रिया", "मदद"
    ]) and len(q_lower.split()) <= 5:
        if is_hindi:
            ans = (
                f"राम-राम {first_name} जी! 🙏\n\n"
                f"आपकी **{crop_name_hi}** ({stage_hi}) और **{location_label}** के मौसम ({temp}°C, बारिश संभावना {rain_p}%) की जानकारी मेरे पास तैयार है।\n\n"
                f"आप मुझसे इनमें से कोई भी सवाल पूछ सकते हैं:\n"
                f"• कल सिंचाई या स्प्रे करना चाहिए या नहीं?\n"
                f"• इस हफ्ते बारिश या पाला/गर्मी का मौसम कैसा रहेगा?\n"
                f"• किसी फसल के रोग, कीट, खाद या बीज किस्म के बारे में\n"
                f"• सरकारी योजनाओं (PM-KISAN, PMFBY, KCC) या मंडी भाव की जानकारी"
            )
            voice = f"राम-राम {first_name} जी! मैं आपका किसान मित्र एआई हूँ। पूछिए, आज आपकी फसल या खेती के बारे में क्या सहायता करूँ?"
            why = "अभिवादन एवं उपलब्ध कृषि सहायता विकल्प।"
        else:
            ans = (
                f"Hello {first_name} ji! 👋\n\n"
                f"I have your **{crop_name_en}** ({stage_en}) and live weather for **{location_label}** ({temp}°C, {rain_p}% rain chance) ready.\n\n"
                f"Ask me specifically about:\n"
                f"• Irrigation or pesticide spray timing\n"
                f"• 7-day rain, frost, or heat forecast\n"
                f"• Crop diseases, pests, fertilizers, or seed varieties\n"
                f"• Government schemes (PM-KISAN, PMFBY, KCC) or mandi selling tips"
            )
            voice = f"Hello {first_name} ji! How can I assist you with your farm today?"
            why = "Greeting response with active farm context."
        return {
            "answer": ans,
            "voice_text": voice,
            "language": "hi" if is_hindi else "en",
            "confidence": "High",
            "why_this_advice": why,
            "extra_tools": extra_tools,
        }

    # 13. General Question Fallback — directly address their question with stage & weather context
    stage_guidance = crop_st.get("stage_description", "") if is_hindi else crop_st.get("stage_description_en", "")
    if is_hindi:
        ans = (
            f"राम-राम {first_name} जी! 🙏\n\n"
            f"आपके प्रश्न **\"{user_question.strip()}\"** के संदर्भ में **{crop_name_hi}** ({stage_hi}) व **{location_label}** के लिए मुख्य सलाह:\n\n"
            f"• **फसल अवस्था सुझाव:** {stage_guidance}\n"
            f"• **मौसम ({temp}°C, बारिश {rain_p}%, हवा {wind} km/h):** {irr_adv.get('recommendation', '')}\n"
            f"• **स्प्रे स्थिति:** {spray_adv.get('recommendation', '')}\n\n"
            f"यदि आप किसी विशेष रोग, खाद मात्रा, बुवाई समय, या सरकारी योजना के बारे में जानना चाहते हैं तो कृपया थोड़ा और स्पष्ट पूछें।"
        )
        voice = f"राम-राम {first_name} जी, {crop_name_hi} के {stage_hi} के लिए मुख्य सलाह: {stage_guidance}"
        why = f"आपके प्रश्न, {crop_name_hi} की {stage_hi} अवस्था और लाइव मौसम डेटा के आधार पर।"
    else:
        ans = (
            f"Hello {first_name} ji! 👋\n\n"
            f"Regarding your question **\"{user_question.strip()}\"**, here is the tailored guidance for **{crop_name_en}** ({stage_en}) in **{location_label}**:\n\n"
            f"• **Stage Advisory:** {stage_guidance}\n"
            f"• **Weather & Irrigation ({temp}°C, {rain_p}% rain, {wind} km/h wind):** {irr_adv.get('recommendation', '')}\n"
            f"• **Spray Conditions:** {spray_adv.get('recommendation', '')}\n\n"
            f"Feel free to mention a specific crop, pest/disease symptom, fertilizer, scheme, or harvest question for more targeted guidance!"
        )
        voice = f"Hello {first_name} ji, for {crop_name_en} at {stage_en}: {stage_guidance}"
        why = f"Grounded in your question, {crop_name_en} ({stage_en}) agronomy rules, and live weather."

    return {
        "answer": ans,
        "voice_text": voice,
        "language": "hi" if is_hindi else "en",
        "confidence": "Medium",
        "why_this_advice": why,
        "extra_tools": extra_tools,
    }
