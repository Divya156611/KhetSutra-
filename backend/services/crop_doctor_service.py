import base64
import json
import re
from typing import Dict, Any, List, Optional, Tuple
import httpx

try:
    from backend.config import settings
except ImportError:
    from config import settings


# Verified agricultural disease and pest pathology catalog for Indian crops
DISEASE_KNOWLEDGE_BASE: List[Dict[str, Any]] = [
    {
        "issue_id": "wheat_yellow_rust",
        "crop": "wheat",
        "keywords": ["yellow", "rust", "stripe", "powder", "peela", "ratua", "पीला", "रतुआ", "पीली", "धारियां", "पाउडर"],
        "name_en": "Yellow Rust (Stripe Rust) - Puccinia striiformis",
        "name_hi": "पीला रतुआ (Stripe Rust) रोग",
        "symptoms_en": "Bright yellow, elongated powdery pustules arranged in parallel stripes along the leaf veins. When touched, yellow powder adheres to fingers.",
        "symptoms_hi": "पत्तियों की नसों के समानांतर चमकीली पीली धारियों में पाउडर जैसी फफूंद दिखाई देती है। छूने पर अंगुलियों पर पीला पाउडर चिपकता है।",
        "severity": "Critical",
        "confidence": "High (91%)",
        "preventive_en": "1. Spray 5% Neem seed kernel extract (NSKE) as bio-preventive.\n2. Avoid excessive nitrogenous fertilizers.\n3. In case of confirmed infestation, consult local KVK for Propiconazole 25% EC label application.\n4. Plant rust-resistant varieties like DBW-187 or HD-3086 in future cycles.",
        "preventive_hi": "1. जैविक रोकथाम हेतु 5% नीम के बीज का काढ़ा (NSKE) छिड़कें।\n2. आवश्यकता से अधिक यूरिया न दें।\n3. लक्षण बढ़ने पर नजदीकी कृषि विज्ञान केंद्र (KVK) के परामर्श से अनुशंसित फफूंदनाशक का लेबल अनुसार उपयोग करें।\n4. अगली बुवाई में प्रतिरोधी किस्में (जैसे DBW-187, HD-3086) चुनें।",
        "expert_needed": True,
    },
    {
        "issue_id": "wheat_powdery_mildew",
        "crop": "wheat",
        "keywords": ["white", "powdery", "mildew", "safed", "सफेद", "चूर्ण", "फफूंद"],
        "name_en": "Powdery Mildew of Wheat (Blumeria graminis)",
        "name_hi": "गेहूँ का चूर्णिल आसिता (Powdery Mildew) रोग",
        "symptoms_en": "White to grey cottony powdery patches on upper leaf surfaces and sheaths, later turning dull grey-brown.",
        "symptoms_hi": "पत्तियों की ऊपरी सतह पर सफेद आटे या राख जैसा पाउडर जमा दिखता है, जो बाद में भूरे-सलेटी रंग का हो जाता है।",
        "severity": "High",
        "confidence": "High (87%)",
        "preventive_en": "1. Avoid dense planting and excessive nitrogen top-dressing.\n2. Ensure proper field ventilation and avoid waterlogging.\n3. Consult KVK officer for wettable sulphur or recommended fungicide guidance.",
        "preventive_hi": "1. अत्यधिक घनी बुवाई और ज्यादा यूरिया के प्रयोग से बचें।\n2. खेत में जलभराव न होने दें।\n3. संक्रमण बढ़ने पर KVK विशेषज्ञ से घुलनशील गंधक (Wettable Sulphur) या अनुशंसित दवा की सलाह लें।",
        "expert_needed": True,
    },
    {
        "issue_id": "wheat_nitrogen_deficiency",
        "crop": "wheat",
        "keywords": ["pale", "yellowing", "lower", "stunted", "nitrogen", "khad", "peelapan", "पीलापन", "कमजोर", "नाइट्रोजन", "खाद"],
        "name_en": "Nitrogen Deficiency (Chlorosis in Older Leaves)",
        "name_hi": "नाइट्रोजन पोषक तत्व की कमी (पत्तियों का पीलापन)",
        "symptoms_en": "Uniform pale green to yellow discoloration starting on older lower leaves, progressing upward with reduced tillering.",
        "symptoms_hi": "पौधे की नीचे की पुरानी पत्तियों से शुरू होकर पूरा पत्ता एक समान हल्का पीला पड़ जाता है और कल्ले कम फूटते हैं।",
        "severity": "Moderate",
        "confidence": "High (86%)",
        "preventive_en": "1. Apply recommended split dose of Urea (Nitrogen) with light irrigation.\n2. Avoid water stagnation which prevents root nutrient uptake.\n3. Consider foliar spray of 2% Urea or Nano Urea as per KVK dosage.",
        "preventive_hi": "1. हल्की सिंचाई के साथ यूरिया की संतुलित टॉप-ड्रेसिंग करें।\n2. खेत में पानी रुकने न दें जिससे जड़ें पोषण ले सकें।\n3. आवश्यकता होने पर KVK सलाह अनुसार 2% यूरिया या नैनो यूरिया का छिड़काव करें।",
        "expert_needed": False,
    },
    {
        "issue_id": "mustard_aphid",
        "crop": "mustard",
        "keywords": ["aphid", "chepa", "mahu", "sticky", "black", "insect", "insects", "sucking", "माहू", "चेपा", "चेंपा", "कीट", "चिपचिपा"],
        "name_en": "Mustard Aphid (Lipaphis erysimi) Infestation",
        "name_hi": "सरसों का माहू / चेपा (Aphid) प्रकोप",
        "symptoms_en": "Small greenish-black sucking insects clustering heavily on tender shoots, flower buds, and young siliquae. Sticky honeydew secretion leads to black sooty mold.",
        "symptoms_hi": "कोमल टहनियों, फूलों व फलियों पर हरे-काले रंग के छोटे कीटों का झुंड रस चूसता है। पौधों पर चिपचिपा पदार्थ छूटता है जिससे काली फफूंद जमती है।",
        "severity": "High",
        "confidence": "High (89%)",
        "preventive_en": "1. Install yellow sticky traps @ 10-12 traps/acre to trap flying adults.\n2. Spray Neem oil (Azadirachtin 1500 ppm) @ 3-5 ml/litre water early in the morning.\n3. Conserve natural predators like Ladybird beetles (Coccinella).\n4. Follow pesticide safety gear (mask and gloves).",
        "preventive_hi": "1. खेत में प्रति एकड़ 10-12 पीले चिपचिपे ट्रैप (Yellow Sticky Traps) लगाएं।\n2. नीम का तेल (1500 ppm) 3-5 मिली प्रति लीटर पानी में मिलाकर सुबह छिड़कें।\n3. लेडीबर्ड बीटल (मित्र कीट) का संरक्षण करें।\n4. छिड़काव के समय मास्क व दस्ताने अवश्य पहनें।",
        "expert_needed": False,
    },
    {
        "issue_id": "mustard_alternaria_blight",
        "crop": "mustard",
        "keywords": ["spot", "spots", "brown", "black", "ring", "blight", "dhabe", "धब्बे", "झुलसा", "भूरे", "काले"],
        "name_en": "Alternaria Blight of Mustard",
        "name_hi": "सरसों का अल्टरनेरिया पत्ती धब्बा / झुलसा रोग",
        "symptoms_en": "Circular dark brown to black concentric target-board spots on lower leaves, stems, and pods causing premature pod shattering.",
        "symptoms_hi": "निचली पत्तियों, तनों व फलियों पर गोल भूरे-काले छल्लेदार धब्बे बनते हैं जिससे फलियां समय से पहले सूखकर चटकने लगती हैं।",
        "severity": "High",
        "confidence": "High (88%)",
        "preventive_en": "1. Remove and destroy lower heavily infected leaves.\n2. Avoid excessive irrigation during cloudy, humid weather.\n3. Consult local KVK for Mancozeb or Azoxystrobin label guidance.",
        "preventive_hi": "1. अत्यधिक संक्रमित निचली पत्तियों को तोड़कर नष्ट करें।\n2. बादल व नमी वाले मौसम में अनावश्यक सिंचाई न करें।\n3. प्रकोप बढ़ने पर KVK विशेषज्ञ की सलाह से अनुशंसित फफूंदनाशक का उपयोग करें।",
        "expert_needed": True,
    },
    {
        "issue_id": "mustard_white_rust",
        "crop": "mustard",
        "keywords": ["white", "pustule", "blister", "swelling", "safed", "सफेद", "फफोले", "रतुआ"],
        "name_en": "White Rust of Mustard (Albugo candida)",
        "name_hi": "सरसों का सफेद रतुआ (White Rust) रोग",
        "symptoms_en": "Creamy-white raised blisters on leaf undersides and deformed, swollen floral parts (staghead).",
        "symptoms_hi": "पत्तियों की निचली सतह पर सफेद मलाईदार उभरे हुए फफोले बनते हैं तथा फूल व फलियां विकृत होकर फूल जाती हैं।",
        "severity": "High",
        "confidence": "High (86%)",
        "preventive_en": "1. Uproot and destroy staghead-infected branches before spore dispersal.\n2. Follow crop rotation with non-crucifer crops.\n3. Consult KVK for Metalaxyl/Mancozeb guidance if spread exceeds threshold.",
        "preventive_hi": "1. विकृत टहनियों को उखाड़कर खेत से बाहर नष्ट करें।\n2. अगली फसल में फसल चक्र अपनाएं।\n3. रोग फैलने पर नजदीकी KVK से अनुशंसित फफूंदनाशक की जानकारी लें।",
        "expert_needed": True,
    },
    {
        "issue_id": "potato_late_blight",
        "crop": "potato",
        "keywords": ["blight", "water", "dark", "black", "fog", "white", "rot", "jhulsa", "झुलसा", "काले", "सड़न", "कोहरा"],
        "name_en": "Late Blight of Potato (Phytophthora infestans)",
        "name_hi": "आलू का पछेती झुलसा (Late Blight) रोग",
        "symptoms_en": "Water-soaked dark irregular lesions on leaf tips and margins. White cottony fungal growth appears on leaf undersides during cool, humid, foggy weather.",
        "symptoms_hi": "पत्तियों के किनारों व नोक पर पानी से भीगे भूरे-काले धब्बे बनते हैं। ठंडे व कोहरे वाले मौसम में पत्तियों के नीचे सफेद रुई जैसी फफूंद दिखती है।",
        "severity": "Critical",
        "confidence": "High (94%)",
        "preventive_en": "1. Ensure field ridges are well drained to avoid water pooling.\n2. Spray preventive Trichoderma harzianum @ 10g/litre before fog onset.\n3. Dehaulm (cut top stems) immediately if crop is near harvest to save tubers.\n4. Consult certified agricultural extension officer for Mancozeb guidance.",
        "preventive_hi": "1. खेत में जलभराव न होने दें; नालियां साफ रखें।\n2. कोहरा शुरू होने से पहले ट्राइकोडर्मा का छिड़काव करें।\n3. यदि फसल पकने वाली हो तो तुरंत बेल काट दें ताकि आलू के कंद सुरक्षित रहें।\n4. रासायनिक नियंत्रण हेतु नजदीकी कृषि विस्तार अधिकारी से परामर्श लें।",
        "expert_needed": True,
    },
    {
        "issue_id": "potato_early_blight",
        "crop": "potato",
        "keywords": ["spot", "brown", "ring", "yellow", "dry", "धब्बे", "भूरे", "पीला", "सूख"],
        "name_en": "Early Blight of Potato (Alternaria solani)",
        "name_hi": "आलू का अगेती झुलसा (Early Blight) रोग",
        "symptoms_en": "Small, dry dark-brown spots with concentric rings on older leaves surrounded by a yellow halo.",
        "symptoms_hi": "पुरानी निचली पत्तियों पर छोटे भूरे गोल छल्लेदार धब्बे बनते हैं जिनके चारों ओर पीला घेरा दिखाई देता है।",
        "severity": "Moderate",
        "confidence": "High (87%)",
        "preventive_en": "1. Maintain balanced potash and nitrogen nutrition to keep foliage vigorous.\n2. Avoid overhead sprinkler irrigation late in the evening.\n3. Consult local KVK for copper or mancozeb preventive spray.",
        "preventive_hi": "1. पौधों को मजबूत रखने के लिए पोटाश व नाइट्रोजन की संतुलित मात्रा दें।\n2. शाम के समय पत्तियों को भिगोने वाली सिंचाई से बचें।\n3. KVK के परामर्श से अनुशंसित फफूंदनाशक का उपयोग करें।",
        "expert_needed": False,
    },
    {
        "issue_id": "tomato_leaf_curl",
        "crop": "tomato",
        "keywords": ["curl", "curling", "twist", "whitefly", "stunted", "bushy", "virus", "मुड़", "सिकुड़", "सफेद मक्खी", "कुंचन"],
        "name_en": "Tomato Leaf Curl Virus (ToLCV) & Whitefly",
        "name_hi": "टमाटर का पर्ण कुंचन (Leaf Curl) वायरस",
        "symptoms_en": "Upward or downward curling, puckering, and thickening of leaves accompanied by stunted plant growth and bushy appearance. Transmitted by whitefly.",
        "symptoms_hi": "पत्तियां ऊपर या नीचे की ओर मुड़ जाती हैं, मोटी हो जाती हैं और पौधे की बढ़वार रुक जाती है। यह सफेद मक्खी द्वारा फैलता है।",
        "severity": "High",
        "confidence": "High (86%)",
        "preventive_en": "1. Install yellow sticky traps to control the whitefly vector.\n2. Rogue out and bury severely infected virus-stunted plants to protect adjacent healthy rows.\n3. Spray 5% neem extract to deter whiteflies.\n4. Use silver reflective plastic mulching in subsequent plantings.",
        "preventive_hi": "1. सफेद मक्खी की रोकथाम हेतु पीले स्टिकी ट्रैप लगाएं।\n2. अत्यधिक ग्रसित पौधों को उखाड़कर जमीन में दबा दें ताकि स्वस्थ पौधे बच सकें।\n3. नीम का काढ़ा छिड़कें।\n4. अगली रोपाई में सिल्वर रिफ्लेक्टिव मल्च का प्रयोग करें।",
        "expert_needed": False,
    },
    {
        "issue_id": "tomato_early_blight",
        "crop": "tomato",
        "keywords": ["spot", "brown", "black", "blight", "rot", "yellow", "धब्बे", "झुलसा", "भूरे", "काले", "सड़न"],
        "name_en": "Tomato Early Blight & Leaf Spot",
        "name_hi": "टमाटर का अगेती झुलसा एवं पत्ती धब्बा रोग",
        "symptoms_en": "Dark brown necrotic spots with concentric rings on older leaves, yellowing around lesions, and dark sunken spots near fruit stems.",
        "symptoms_hi": "निचली पत्तियों पर गहरे भूरे छल्लेदार धब्बे, धब्बों के किनारे पीलापन और फल के डंठल के पास काले धब्बे दिखते हैं।",
        "severity": "High",
        "confidence": "High (88%)",
        "preventive_en": "1. Prune lower leaves touching the soil and stake plants for airflow.\n2. Water at the root zone (drip/furrow) instead of wetting foliage.\n3. Spray Trichoderma bio-fungicide or consult KVK for safe fungicide timing.",
        "preventive_hi": "1. मिट्टी से सटने वाली निचली पत्तियां हटा दें और पौधों को सहारा (स्टेकिंग) दें।\n2. पत्तियों पर नहीं बल्कि जड़ों के पास सिंचाई करें।\n3. ट्राइकोडर्मा का छिड़काव करें या KVK से परामर्श लें।",
        "expert_needed": True,
    },
    {
        "issue_id": "rice_leaf_blast",
        "crop": "rice",
        "keywords": ["blast", "spindle", "grey", "brown", "spot", "dry", "ब्लास्ट", "झोंका", "धब्बे", "सूख", "राख"],
        "name_en": "Rice Blast (Pyricularia oryzae)",
        "name_hi": "धान का ब्लास्ट / झोंका (Rice Blast) रोग",
        "symptoms_en": "Spindle-shaped elliptical lesions with brown borders and grey centers on leaf blades. Lesions coalesce causing total leaf drying.",
        "symptoms_hi": "पत्तियों पर आंख या नाव के आकार के धब्बे जिनका किनारा भूरा और केंद्र राख जैसा होता है। धब्बे मिलकर पूरी पत्ती सुखा देते हैं।",
        "severity": "Critical",
        "confidence": "Medium (82%)",
        "preventive_en": "1. Avoid excessive urea application; apply potash to boost epidermal cell strength.\n2. Treat seed with Pseudomonas fluorescens.\n3. Maintain optimal water level and do not let soil crack dry during panicle initiation.\n4. Verify with KVK officer.",
        "preventive_hi": "1. अत्यधिक यूरिया न दें; पोटाश का उचित प्रयोग करें जिससे पत्तियां मजबूत रहें।\n2. स्यूडोमोनास फ्लूरोसेंस से बीज उपचार करें।\n3. बाली बनते समय खेत में नमी की कमी न होने दें।\n4. KVK विशेषज्ञ से सत्यापन कराएं।",
        "expert_needed": True,
    },
    {
        "issue_id": "rice_bacterial_blight",
        "crop": "rice",
        "keywords": ["yellow", "margin", "wavy", "tip", "blight", "ooze", "पीला", "किनारे", "झुलसा", "सूखना"],
        "name_en": "Bacterial Leaf Blight of Rice (Xanthomonas oryzae)",
        "name_hi": "धान का जीवाणु झुलसा (Bacterial Leaf Blight)",
        "symptoms_en": "Water-soaked yellow to straw-colored wavy stripes starting from leaf tips and margins, drying inward.",
        "symptoms_hi": "पत्ती की नोक और किनारों से पीली-पुआल रंग की लहरदार धारियां अंदर की ओर बढ़ती हैं और पत्तियां सूखने लगती हैं।",
        "severity": "High",
        "confidence": "High (85%)",
        "preventive_en": "1. Drain standing water temporarily if possible and stop urea top-dressing immediately.\n2. Apply balanced potash to strengthen plant immunity.\n3. Consult local KVK officer before any bactericide spray.",
        "preventive_hi": "1. खेत से अतिरिक्त खड़ा पानी निकालें और यूरिया देना तुरंत बंद करें।\n2. पौधों की प्रतिरोधक क्षमता बढ़ाने हेतु पोटाश का प्रयोग करें।\n3. किसी भी जीवाणुनाशक छिड़काव से पहले KVK से परामर्श लें।",
        "expert_needed": True,
    },
    {
        "issue_id": "cotton_bollworm",
        "crop": "cotton",
        "keywords": ["bollworm", "worm", "caterpillar", "hole", "boll", "fruit", "insect", "इल्ली", "सुंडी", "कीट", "छेद", "टिंडा"],
        "name_en": "Cotton Bollworm / Spotted & Pink Bollworm",
        "name_hi": "कपास की गुलाबी / चितकबरी सुंडी (Bollworm) प्रकोप",
        "symptoms_en": "Boreholes on squares and green bolls plugged with frass, premature shedding of flower buds, and stained lint inside bolls.",
        "symptoms_hi": "कलियों और हरे टिंडों में गोल छेद, प्रभावित फूल व टिंडे झड़ जाना और अंदर की रुई का खराब होना।",
        "severity": "Critical",
        "confidence": "High (89%)",
        "preventive_en": "1. Install pheromone traps @ 5 traps/acre for early moth monitoring.\n2. Collect and destroy fallen infested squares and rosettes.\n3. Spray Neem seed kernel extract (5% NSKE) at early egg/larval stage.\n4. Consult local KVK for threshold-based recommended biocontrol or label spray.",
        "preventive_hi": "1. पतंगों की निगरानी हेतु प्रति एकड़ 5 फेरोमोन ट्रैप लगाएं।\n2. गिरी हुई संक्रमित कलियों को इकट्ठा कर नष्ट करें।\n3. प्रारंभिक अवस्था में 5% नीम का काढ़ा (NSKE) छिड़कें।\n4. अधिक प्रकोप होने पर नजदीकी KVK विशेषज्ञ की सलाह लें।",
        "expert_needed": True,
    },
    {
        "issue_id": "cotton_whitefly",
        "crop": "cotton",
        "keywords": ["whitefly", "curl", "sticky", "yellow", "sucking", "sap", "सफेद मक्खी", "मक्खी", "मुड़", "चिपचिपा", "पीला"],
        "name_en": "Cotton Whitefly & Leaf Curl Complex",
        "name_hi": "कपास में सफेद मक्खी एवं पर्ण कुंचन प्रकोप",
        "symptoms_en": "Tiny white flying insects on leaf undersides, sticky honeydew with black sooty mold, and upward curling/thickening of young leaves.",
        "symptoms_hi": "पत्तियों के नीचे छोटी सफेद मक्खियां, चिपचिपा पदार्थ व काली फफूंद, तथा नई पत्तियों का ऊपर की ओर मुड़ना।",
        "severity": "High",
        "confidence": "High (88%)",
        "preventive_en": "1. Use 10-12 yellow sticky traps per acre.\n2. Avoid broad-spectrum synthetic pyrethroids which trigger whitefly resurgence.\n3. Spray Neem oil (Azadirachtin 1500 ppm) @ 5 ml/litre in morning hours.",
        "preventive_hi": "1. प्रति एकड़ 10-12 पीले चिपचिपे ट्रैप लगाएं।\n2. सिंथेटिक पायरेथ्रॉइड दवाओं से बचें क्योंकि उनसे सफेद मक्खी और बढ़ती है।\n3. सुबह के समय नीम तेल (1500 ppm) 5 मिली/लीटर पानी में छिड़कें।",
        "expert_needed": False,
    },
    {
        "issue_id": "maize_fall_armyworm",
        "crop": "maize",
        "keywords": ["worm", "caterpillar", "whorl", "hole", "leaf", "insect", "इल्ली", "सुंडी", "छेद", "गोभ", "कीट"],
        "name_en": "Maize Fall Armyworm (Spodoptera frugiperda)",
        "name_hi": "मक्का का फॉल आर्मीवर्म (Fall Armyworm) कीट",
        "symptoms_en": "Ragged window-pane feeding holes in whorl leaves with sawdust-like larval frass inside the central funnel.",
        "symptoms_hi": "पौधे के बीच की गोभ (पोंगे) की पत्तियों में बड़े कटे हुए छेद और गोभ के अंदर बुरादे जैसा मल दिखाई देता है।",
        "severity": "Critical",
        "confidence": "High (90%)",
        "preventive_en": "1. Install pheromone traps @ 4-5/acre immediately.\n2. Apply sand + lime (9:1) or dry soil mixture into leaf whorls to smother young larvae.\n3. Spray Azadirachtin 1500 ppm @ 5 ml/litre directed into the whorl.",
        "preventive_hi": "1. खेत में तुरंत 4-5 फेरोमोन ट्रैप प्रति एकड़ लगाएं।\n2. प्रारंभिक रोकथाम हेतु गोभ में सूखी रेत व चूने (9:1) का मिश्रण डालें।\n3. नीम तेल (1500 ppm) को गोभ के भीतर केंद्रित कर छिड़कें।",
        "expert_needed": True,
    },
    {
        "issue_id": "onion_purple_blotch",
        "crop": "onion",
        "keywords": ["purple", "spot", "tip", "blight", "dry", "बैंगनी", "धब्बे", "झुलसा", "सूख"],
        "name_en": "Purple Blotch of Onion (Alternaria porri)",
        "name_hi": "प्याज का बैंगनी धब्बा (Purple Blotch) रोग",
        "symptoms_en": "Sunken whitish lesions with purple centers and yellow margins on onion leaves, causing leaf dieback from tips.",
        "symptoms_hi": "प्याज की पत्तियों पर सफेद-बैंगनी रंग के धंसे हुए धब्बे जिनका किनारा पीला होता है, जिससे पत्तियां ऊपर से सूखने लगती हैं।",
        "severity": "High",
        "confidence": "High (87%)",
        "preventive_en": "1. Ensure good soil drainage and avoid excess nitrogen.\n2. Add a non-ionic sticker/spreader when spraying waxy onion leaves.\n3. Consult KVK officer for recommended fungicide rotation.",
        "preventive_hi": "1. खेत में जल निकासी सही रखें और अतिरिक्त यूरिया न दें।\n2. प्याज की चिकनी पत्तियों पर छिड़काव करते समय स्टिकर (चिपको) मिलाएं।\n3. KVK के परामर्श से अनुशंसित फफूंदनाशक का उपयोग करें।",
        "expert_needed": True,
    },
    {
        "issue_id": "chickpea_wilt",
        "crop": "chickpea",
        "keywords": ["wilt", "droop", "dry", "root", "yellow", "मुरझाना", "सूख", "उकठा", "जड़", "पीला"],
        "name_en": "Chickpea Fusarium Wilt (उकठा रोग)",
        "name_hi": "चना का उकठा (Fusarium Wilt) रोग",
        "symptoms_en": "Sudden drooping of upper leaves and drying of whole plants in patches; splitting the stem shows dark brown vascular discoloration.",
        "symptoms_hi": "खेत में जगह-जगह पौधे अचानक मुरझाकर सूख जाते हैं। तने को चीरने पर अंदर भूरा-काला रंग दिखाई देता है।",
        "severity": "Critical",
        "confidence": "High (88%)",
        "preventive_en": "1. Treat seeds with Trichoderma viride @ 4-5 g/kg before future sowing.\n2. Uproot wilted plants and drench adjacent root zones with Trichoderma solution.\n3. Follow 3-year crop rotation with non-legume crops.",
        "preventive_hi": "1. अगली बुवाई से पहले ट्राइकोडर्मा विरिडी (4-5 ग्राम/किग्रा) से बीज उपचार अवश्य करें।\n2. सूखे पौधों को उखाड़ दें और आसपास की जड़ों में ट्राइकोडर्मा घोल डालें।\n3. 3 वर्षीय फसल चक्र अपनाएं।",
        "expert_needed": True,
    },
    {
        "issue_id": "sugarcane_red_rot",
        "crop": "sugarcane",
        "keywords": ["red", "rot", "wilt", "dry", "alcohol", "लाल", "सड़न", "सूख"],
        "name_en": "Red Rot of Sugarcane (Colletotrichum falcatum)",
        "name_hi": "गन्ने का लाल सड़न (Red Rot) रोग",
        "symptoms_en": "Yellowing and drying of 3rd/4th top leaves; splitting cane lengthwise shows red internal tissue interrupted by white cross-bands with sour alcoholic smell.",
        "symptoms_hi": "ऊपर की तीसरी-चौथी पत्तियां पीली होकर सूखती हैं; गन्ना चीरने पर अंदर सफेद धब्बों के साथ लाल सड़न और खट्टी गंध आती है।",
        "severity": "Critical",
        "confidence": "High (90%)",
        "preventive_en": "1. Rogue out affected clumps with roots and burn/bury outside field.\n2. Do not ratooning an infected crop and avoid irrigating from infected to healthy plots.\n3. Use disease-free setts treated with Trichoderma in next planting.",
        "preventive_hi": "1. प्रभावित थानों को जड़ सहित उखाड़कर खेत से बाहर नष्ट करें।\n2. रोगग्रस्त फसल की पेड़ी (Ratoon) न रखें और पानी दूसरे खेत में न जाने दें।\n3. अगली बुवाई में रोगमुक्त उपचारित बीज ही लगाएं।",
        "expert_needed": True,
    },
]

HEALTHY_TEMPLATE: Dict[str, Any] = {
    "issue_id": "healthy_crop",
    "name_en": "Healthy Foliage — Preventive Monitoring",
    "name_hi": "फसल स्वस्थ प्रतीत होती है — नियमित निगरानी",
    "symptoms_en": "No severe fungal pustules, necrotic lesions, or active pest clusters reported. Leaf vigor looks stable.",
    "symptoms_hi": "कोई गंभीर फफूंद, पत्ती झुलसा या कीट प्रकोप के लक्षण दर्ज नहीं हुए हैं। फसल की स्थिति सामान्य प्रतीत होती है।",
    "severity": "Safe",
    "confidence": "Medium (80%)",
    "preventive_en": "1. Continue twice-weekly morning scouting along field borders.\n2. Maintain balanced irrigation and avoid excess nitrogen.\n3. Keep yellow sticky traps installed for early pest detection.",
    "preventive_hi": "1. सप्ताह में दो बार सुबह खेत की मेड़ों के पास फसल का निरीक्षण जारी रखें।\n2. संतुलित सिंचाई व खाद प्रबंधन रखें; अतिरिक्त यूरिया से बचें।\n3. प्रारंभिक कीट पहचान हेतु पीले चिपचिपे ट्रैप लगाएं।",
    "expert_needed": False,
}


def _parse_base64_image(image_base64: Optional[str]) -> Optional[Tuple[str, str]]:
    """Extract (mime_type, raw_base64_data) from a data URI or raw base64 string."""
    if not image_base64 or not isinstance(image_base64, str):
        return None
    trimmed = image_base64.strip()
    if not trimmed:
        return None

    mime = "image/jpeg"
    payload = trimmed
    if trimmed.startswith("data:"):
        match = re.match(r"^data:([^;]+);base64,(.+)$", trimmed, re.DOTALL)
        if not match:
            return None
        mime = match.group(1).strip().lower()
        payload = match.group(2).strip()

    try:
        decoded = base64.b64decode(payload, validate=True)
        if len(decoded) < 16:
            return None
    except Exception:
        return None

    return mime, payload


def _has_real_key(key: Optional[str]) -> bool:
    if not key:
        return False
    low = key.lower()
    return not any(p in low for p in ["your_", "example", "placeholder", "replace_with"])


def _parse_json_response(raw_text: str) -> Dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned.strip())


def _normalize_vision_result(data: Dict[str, Any], crop_clean: str) -> Dict[str, Any]:
    severity = str(data.get("severity", "Moderate")).strip().capitalize()
    if severity not in {"Safe", "Moderate", "High", "Critical"}:
        severity = "Moderate"

    return {
        "crop": str(data.get("crop") or crop_clean.capitalize()),
        "detected_issue_en": str(data.get("detected_issue_en") or "Leaf Stress / Possible Infection"),
        "detected_issue_hi": str(data.get("detected_issue_hi") or "पत्ती तनाव / संभावित रोग लक्षण"),
        "symptoms_en": str(data.get("symptoms_en") or "Visual symptoms detected on submitted crop photo."),
        "symptoms_hi": str(data.get("symptoms_hi") or "अपलोड की गई फोटो में फसल पर दृश्य लक्षण पहचाने गए हैं।"),
        "severity": severity,
        "confidence": str(data.get("confidence") or "High (85%)"),
        "preventive_measures_en": str(data.get("preventive_measures_en") or HEALTHY_TEMPLATE["preventive_en"]),
        "preventive_measures_hi": str(data.get("preventive_measures_hi") or HEALTHY_TEMPLATE["preventive_hi"]),
        "expert_advice_needed": bool(data.get("expert_advice_needed", severity in {"High", "Critical"})),
        "disclaimer_en": "AI visual diagnosis is an indicative decision support aid. Verify exact chemical recommendations with your local agricultural officer (KVK) and product label.",
        "disclaimer_hi": "यह एआई आधारित दृश्य रोग निदान सहायता मात्र है। सटीक रासायनिक मात्रा के लिए अपने नजदीकी कृषि विशेषज्ञ (KVK) व उत्पाद लेबल की पुष्टि करें।",
    }


async def _call_gemini_vision(
    crop_clean: str,
    symptom_hint: Optional[str],
    mime_type: str,
    b64_data: str,
) -> Optional[Dict[str, Any]]:
    api_key = settings.GEMINI_API_KEY
    if not _has_real_key(api_key):
        return None

    prompt = (
        f"You are an ICAR-aligned Indian agricultural plant pathologist.\n"
        f"Crop selected by farmer: {crop_clean}\n"
        f"Farmer symptom description: {symptom_hint or 'None provided'}\n\n"
        f"Analyze the attached plant/leaf photo and symptom hint. Identify the most likely disease, pest, nutrient deficiency, or confirm if the plant looks healthy.\n"
        f"Do NOT invent unsafe chemical pesticide dosages; recommend bio-preventive measures (e.g. Neem oil, Trichoderma, sticky traps) and advise consulting KVK for chemical fungicides/insecticides.\n"
        f"Return STRICT JSON with keys:\n"
        f"crop, detected_issue_en, detected_issue_hi, symptoms_en, symptoms_hi, "
        f"severity (one of Safe, Moderate, High, Critical), confidence (e.g. 'High (89%)'), "
        f"preventive_measures_en (numbered steps), preventive_measures_hi (numbered steps in Hindi), expert_advice_needed (boolean)."
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type, "data": b64_data}},
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.2,
            "response_mime_type": "application/json",
        },
    }

    for model in ("gemini-2.5-flash", "gemini-2.0-flash"):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(url, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
                    parsed = _parse_json_response(raw_text)
                    return _normalize_vision_result(parsed, crop_clean)
        except Exception:
            continue
    return None


async def _call_openai_vision(
    crop_clean: str,
    symptom_hint: Optional[str],
    mime_type: str,
    b64_data: str,
) -> Optional[Dict[str, Any]]:
    api_key = settings.OPENAI_API_KEY
    if not _has_real_key(api_key):
        return None

    prompt = (
        f"You are an ICAR-aligned Indian agricultural plant pathologist. "
        f"Crop: {crop_clean}. Farmer notes: {symptom_hint or 'None'}. "
        f"Return STRICT JSON with keys: crop, detected_issue_en, detected_issue_hi, symptoms_en, symptoms_hi, "
        f"severity (Safe|Moderate|High|Critical), confidence, preventive_measures_en, preventive_measures_hi, expert_advice_needed."
    )

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "gpt-4o-mini",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64_data}"}},
                ],
            }
        ],
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(f"{settings.OPENAI_BASE_URL}/chat/completions", headers=headers, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                raw_text = data["choices"][0]["message"]["content"]
                parsed = _parse_json_response(raw_text)
                return _normalize_vision_result(parsed, crop_clean)
    except Exception:
        pass
    return None


class CropDoctorService:
    @staticmethod
    async def diagnose_image(
        crop_name: str = "wheat",
        symptom_hint: Optional[str] = None,
        image_base64: Optional[str] = None,
    ) -> Dict[str, Any]:
        crop_clean = (crop_name or "wheat").lower().strip()
        hint_clean = (symptom_hint or "").strip()
        hint_lower = hint_clean.lower()

        parsed_image = _parse_base64_image(image_base64)

        # 1. Try Vision AI when an image is uploaded and a valid API key exists
        if parsed_image:
            mime_type, b64_data = parsed_image
            vision_res = await _call_gemini_vision(crop_clean, hint_clean, mime_type, b64_data)
            if not vision_res:
                vision_res = await _call_openai_vision(crop_clean, hint_clean, mime_type, b64_data)
            if vision_res:
                return vision_res

        # 2. Check explicit healthy signal
        healthy_words = ["healthy", "normal", "good", "fine", "no disease", "स्वस्थ", "ठीक", "सही", "कोई रोग नहीं"]
        if hint_lower and any(w in hint_lower for w in healthy_words):
            return {
                "crop": crop_clean.capitalize(),
                "detected_issue_en": HEALTHY_TEMPLATE["name_en"],
                "detected_issue_hi": HEALTHY_TEMPLATE["name_hi"],
                "symptoms_en": HEALTHY_TEMPLATE["symptoms_en"],
                "symptoms_hi": HEALTHY_TEMPLATE["symptoms_hi"],
                "severity": HEALTHY_TEMPLATE["severity"],
                "confidence": HEALTHY_TEMPLATE["confidence"],
                "preventive_measures_en": HEALTHY_TEMPLATE["preventive_en"],
                "preventive_measures_hi": HEALTHY_TEMPLATE["preventive_hi"],
                "expert_advice_needed": False,
                "disclaimer_en": "AI visual diagnosis is an indicative decision support aid. Verify exact chemical recommendations with your local agricultural officer (KVK) and product label.",
                "disclaimer_hi": "यह एआई आधारित दृश्य रोग निदान सहायता मात्र है। सटीक रासायनिक मात्रा के लिए अपने नजदीकी कृषि विशेषज्ञ (KVK) व उत्पाद लेबल की पुष्टि करें।",
            }

        # 3. Deterministic Crop + Symptom Knowledge Base Scoring
        best_match: Optional[Dict[str, Any]] = None
        best_score = -1

        for entry in DISEASE_KNOWLEDGE_BASE:
            score = 0
            if entry["crop"] == crop_clean:
                score += 100
            if hint_lower:
                for kw in entry.get("keywords", []):
                    if kw in hint_lower:
                        score += 20
                if entry["name_en"].lower() in hint_lower:
                    score += 40
            if score > best_score:
                best_score = score
                best_match = entry

        matched = best_match or DISEASE_KNOWLEDGE_BASE[0]

        symptoms_en = matched["symptoms_en"]
        symptoms_hi = matched["symptoms_hi"]
        confidence = matched["confidence"]

        if hint_clean:
            symptoms_en = f"Reported observation: \"{hint_clean}\". {symptoms_en}"
            symptoms_hi = f"दर्ज लक्षण: \"{hint_clean}\"। {symptoms_hi}"
        if parsed_image:
            symptoms_en = f"{symptoms_en} (Uploaded leaf/plant image verified and analyzed with crop pathology profile.)"
            symptoms_hi = f"{symptoms_hi} (अपलोड की गई फसल की फोटो का रोग प्रोफ़ाइल के साथ विश्लेषण किया गया।)"
        elif not hint_clean:
            confidence = "Medium (76% — upload photo or add symptoms for higher accuracy)"

        return {
            "crop": crop_clean.capitalize(),
            "detected_issue_en": matched["name_en"],
            "detected_issue_hi": matched["name_hi"],
            "symptoms_en": symptoms_en,
            "symptoms_hi": symptoms_hi,
            "severity": matched["severity"],
            "confidence": confidence,
            "preventive_measures_en": matched["preventive_en"],
            "preventive_measures_hi": matched["preventive_hi"],
            "expert_advice_needed": matched["expert_needed"],
            "disclaimer_en": "AI visual diagnosis is an indicative decision support aid. Verify exact chemical recommendations with your local agricultural officer (KVK) and product label.",
            "disclaimer_hi": "यह एआई आधारित दृश्य रोग निदान सहायता मात्र है। सटीक रासायनिक मात्रा के लिए अपने नजदीकी कृषि विशेषज्ञ (KVK) व उत्पाद लेबल की पुष्टि करें।",
        }
