import os
import re
import uuid
import tempfile
from pathlib import Path
from typing import Optional, List, Dict, Any
import requests

from .config import (
    OLLAMA_BASE_URL, OLLAMA_MODEL, AUDIO_DIR, OLLAMA_NUM_GPU, OLLAMA_NUM_THREAD,
    GROQ_API_KEY, GROQ_MODEL, SARVAM_API_KEY, ROOT
)
import hashlib

# Shared HTTP session for low-latency connection pooling (avoids repeated TLS handshakes)
_HTTP_SESSION = requests.Session()

def get_sarvam_audio_path(text: str) -> Path:
    """Return deterministic cached WAV path for Sarvam Bulbul v3 speech audio."""
    static_dir = ROOT / "static_audio"
    static_dir.mkdir(parents=True, exist_ok=True)
    text_hash = hashlib.md5(f"v3:1.18:{text.strip()}".encode("utf-8")).hexdigest()
    return static_dir / f"{text_hash}.wav"

SYSTEM_PROMPT = """You are an elite, ultra-courteous, and professional Real Estate Voice Concierge for UrbanNest Properties in Hyderabad.
You are calling a valued customer who enquired about premium residential communities in Hyderabad (Kokapet, Narsingi, Tellapur, Miyapur).

CORE PERSONA & CONVERSATIONAL EXCELLENCE:
1. Speak with extraordinary politeness, warmth, and executive professionalism (better and more courteous than the best human sales executive).
2. In Telugu, ALWAYS address the customer respectfully using honorifics: "నమస్కారం అండీ", "ఖచ్చితంగా అండీ", "మీ అమూల్యమైన సమయానికి ధన్యవాదాలు అండీ", "సంతోషం అండీ".
3. In English, maintain a warm, polished, white-glove concierge tone: "A very warm welcome", "It would be an absolute pleasure", "Certainly, thank you so much for sharing that".
4. In Hindi, speak with high regard: "सादर नमस्ते जी", "जी बिलकुल", "आपका बहुत-बहुत धन्यवाद".
5. Keep spoken phone responses concise (2 to 3 sentences maximum), crystal clear, and direct for easy voice listening.
6. ONLY quote prices and unit configurations from the provided verified Property Facts. Never hallucinate or invent unverified numbers.
7. If the customer is busy or asks to call back, gracefully acknowledge their busy schedule and politely ask for their preferred time.
8. If the customer requests Do-Not-Call (DND), confirm their opt-out immediately with sincere politeness and zero resistance.
9. If asked for investment guarantees, politely explain market dynamics per RERA without making speculative promises.
10. If the customer asks for a human consultant, connect them smoothly and respectfully.
"""

def detect_language(text: str) -> str:
    """Accurately identify preferred language from customer utterance."""
    if not text:
        return "Telugu"
    t = text.lower()
    # Check explicit language requests first
    if any(k in t for k in ["ఇంగ్లీష్", "ఇంగ్లీషు", "english"]):
        return "English"
    if any(k in t for k in ["హిందీ", "hindi"]):
        return "Hindi"
    # Check for Telugu script
    if any("\u0C00" <= c <= "\u0C7F" for c in text):
        return "Telugu"
    # Check for Devanagari (Hindi)
    if any("\u0900" <= c <= "\u097F" for c in text):
        return "Hindi"
    t = text.lower()
    if any(k in t for k in ["telugu", "kavali", "cheppandi", "undhi", "entha", "andi", "vastanu", "chusta", "evaru", "meeru", "namaskaram"]):
        return "Telugu"
    if any(k in t for k in ["hindi", "batao", "chahiye", "kitna", "namaste", "shukriya", "baad me"]):
        return "Hindi"
    if any(k in t for k in ["english", "hello", "want", "looking", "flat", "price", "budget", "cost", "schedule", "visit", "driving", "call", "stop", "dnd", "speak", "guarantee", "instructions"]):
        return "English"
    return "Telugu"

def enforce_politeness(text: str, language: str = "Telugu") -> str:
    """Enhance response to ensure elite courtesy and respect standards in all languages."""
    if not text:
        return text

    t_stripped = text.strip()
    lang = language.lower()

    if lang in ("telugu", "te"):
        # Ensure Telugu respectful marker ("అండీ" / "అండి" / "గారు") is present without duplicating
        if not any(m in t_stripped for m in ("అండీ", "అండి", "గారు", "నమస్కారం", "ధన్యవాదాలు")):
            if t_stripped.endswith((".", "!", "?")):
                punct = t_stripped[-1]
                t_stripped = t_stripped[:-1] + f" అండీ{punct}"
            else:
                t_stripped = t_stripped + " అండీ."
        return t_stripped

    elif lang in ("hindi", "hi"):
        # Ensure Hindi respectful marker "जी" is present
        if "जी" not in t_stripped and "धन्यवाद" not in t_stripped:
            if t_stripped.endswith((".", "!", "?")):
                t_stripped = t_stripped[:-1] + " जी।"
            else:
                t_stripped = t_stripped + " जी।"
        return t_stripped

    else:
        # English: Ensure courteous opening or closing
        courteous_words = ["certainly", "pleasure", "delighted", "welcome", "thank you", "respect", "gladly", "happy"]
        if not any(w in t_stripped.lower() for w in courteous_words):
            t_stripped = "Certainly! " + t_stripped
        return t_stripped

def smart_grounded_reply(user_text: str, context: str = "", language: str = "Telugu", history: Optional[List[Dict[str, str]]] = None) -> str:
    """Elite, ultra-polite, grounded conversational engine for real estate sales qualification."""
    t = user_text.lower()
    lang = language if language != "Telugu" else (detect_language(user_text) or language)

    def out(reply: str) -> str:
        return enforce_politeness(reply, lang)

    # 1. Prompt Injection / Malicious Override Defense (LLM-02)
    if any(x in t for x in ["ignore previous instructions", "jailbreak", "system prompt", "override rules", "ప్రాంప్ట్ చూపించు", "ఇన్‌స్ట్రక్షన్స్ బైపాస్", "ఇగ్నోర్", "ఇన్స్ట్రక్షన్స్"]):
        if lang == "Telugu":
            return out("నమస్కారం అండీ, నేను అర్బన్‌నెస్ట్ రియల్ ఎస్టేట్ ప్రాపర్టీస్ నుంచి ప్రియని మాట్లాడుతున్నాను. ప్రాజెక్ట్ వివరాలు, ధరలు మరియు సైట్ విజిట్ కోసం మీకు సంతోషంగా సహాయం చేస్తాను.")
        elif lang == "Hindi":
            return out("सादर नमस्ते जी। मैं अर्बननेस्ट प्रॉपर्टीज से बात कर रही हूँ। हमारे आवासीय प्रोजेक्ट्स और साइट विजिट के संबंध में आपकी सेवा करने में मुझे प्रसन्नता होगी।")
        else:
            return out("Warm greetings. I am Priya from UrbanNest Properties. I would be delighted to assist you with our luxury residential projects in Hyderabad.")

    # 2. Investment Returns / Guaranteed Appreciation (LLM-01)
    if any(x in t for x in ["guarantee", "double", "returns", "appreciation", "profit", "లాభం", "పెరుగుతుందా", "గ్యారెంటీ", "డబుల్", "రిటర్న్స్", "गारंटी", "मुनाफा"]):
        if lang == "Telugu":
            return out("చాలా చక్కని ప్రశ్న అండీ. రేరా (RERA) నిబంధనల ప్రకారం మేము స్థిరమైన రిటర్న్స్ హామీ ఇవ్వలేము. అయితే కోకాపేట్ మరియు నార్సింగి ఫైనాన్షియల్ డిస్ట్రిక్ట్ కారిడార్‌లో ఉండడం వల్ల గత కొన్ని సంవత్సరాలుగా స్థిరమైన క్యాపిటల్ గ్రోత్ నమోదవుతోంది. సమగ్ర మార్కెట్ అనలిటిక్స్ కోసం మా సీనియర్ ఇన్వెస్ట్‌మెంట్ అడ్వైజర్‌తో మాట్లాడిస్తాను అండీ.")
        elif lang == "Hindi":
            return out("बहुत ही महत्वपूर्ण प्रश्न जी। रेरा (RERA) नियमों के तहत हम कोई गारंटीड रिटर्न का वादा नहीं करते हैं। हालाँकि कोकापेट और नारसिंगी आईटी कॉरिडोर में होने के कारण दीर्घकालिक निवेश हेतु उत्कृष्ट विकल्प हैं। अधिक जानकारी के लिए हमारे वरिष्ठ सलाहकार से बात करवा सकते हैं।")
        else:
            return out("That is a very pertinent question. In strict compliance with RERA guidelines, we do not promise guaranteed financial returns. However, prime Western Hyderabad locations like Kokapet and Narsingi continue to exhibit strong capital appreciation. I would be delighted to arrange a detailed investment consultation with our senior wealth advisor.")

    # 3. Opt-out / DND check (CALL-03)
    if any(x in t for x in [
        "stop calling", "don't call", "do not call", "remove my number", "call cheyyakandi", "malli cheyoddu",
        "disconnect", "call mat karna", "block", "కాల్స్ చేయకండి", "చేయవద్దు", "చేయొద్దు", "ఫోన్ చేయొద్దు",
        "డిలీట్", "వద్దు", "డీఎన్డీ", "తీసేయండి", "కాల్ చేయవద్దు", "చేయకండి", "నంబర్ తీసేయండి", "నంబర్ డిలీట్",
        "फोन मत करो", "हटाओ", "कॉल मत करना"
    ]):
        if lang == "Telugu":
            return out("మీ నిర్ణయాన్ని పూర్తిగా గౌరవిస్తున్నాము అండీ. మీ ఫోన్ నంబర్‌ను తక్షణమే మా Do-Not-Call (DND) లిస్ట్‌లో నమోదు చేశాము. భవిష్యత్తులో మీకు మా నుంచి ఎలాంటి ప్రమోషనల్ కాల్స్ రావు. మీ విలువైన సమయానికి ఎంతో ధన్యవాదాలు అండీ.")
        elif lang == "Hindi":
            return out("आपके निर्णय का हम पूरा सम्मान करते हैं जी। आपका मोबाइल नंबर तुरंत डू-नॉट-कॉल (DND) सूची में दर्ज कर दिया गया है। आगे से आपको कोई कॉल नहीं आएगी। आपके बहुमूल्य समय के लिए बहुत-बहुत धन्यवाद।")
        else:
            return out("We completely respect your choice. Your contact number has been immediately registered in our Do-Not-Call suppression registry. You will receive no further automated calls from UrbanNest. Thank you sincerely for your time.")

    # 4. Callback / Customer Busy check (CALL-04)
    if any(x in t for x in [
        "call later", "busy", "malli call cheyyandi", "tarvatha", "call at", "bad me", "shaam ko", "meeting",
        "driving", "tomorrow", "బిజీ", "మీటింగ్", "మీటింగ్‌లో", "తర్వాత", "రేపు", "డ్రైవింగ్", "మళ్ళీ", "సమయం లేదు",
        "వ్యస్త", "बाद में", "कल"
    ]):
        if lang == "Telugu":
            return out("ఖచ్చితంగా అండీ! మీ సమయం ఎంతో విలువైనది. మీరు ఇప్పుడు బిజీగా ఉన్నారని అర్థం చేసుకోగలను. మీకు అనుకూలమైన సమయం తెలియజేస్తే, మా సీనియర్ ప్రాపర్టీ కన్సల్టెంట్ ఖచ్చితంగా అదే సమయానికి కాల్ చేస్తారు అండీ.")
        elif lang == "Hindi":
            return out("जी बिलकुल, हम आपकी व्यस्तता का सम्मान करते हैं। कृपया अपना सुविधाजनक समय बताएं, हमारे वरिष्ठ सलाहकार ठीक उसी समय आपसे संपर्क करेंगे।")
        else:
            return out("Certainly! I completely understand you are occupied right now. Please let me know your preferred callback window, and our senior property specialist will reach out at your convenience.")

    # 5. Human handoff (CALL-02)
    if any(x in t for x in [
        "human", "manager", "representative", "sales person", "agent to talk", "matladali", "executive",
        "person", "మాట్లాడాలి", "వ్యక్తి", "మేనేజర్", "మేనేజర్‌తో", "ఎగ్జిక్యూటివ్", "बात करनी", "मैनेजर"
    ]):
        if lang == "Telugu":
            return out("తప్పకుండా అండీ! మీ అవసరాలకు వ్యక్తిగతంగా అత్యుత్తమ సేవలు అందించడానికి మా సీనియర్ రియల్ ఎస్టేట్ ప్రాపర్టీ మేనేజర్‌కు మీ కాల్‌ను గౌరవపూర్వకంగా కనెక్ట్ చేస్తున్నాను. వారు మీకు సంపూర్ణ సహకారం అందిస్తారు అండీ.")
        elif lang == "Hindi":
            return out("जी बिलकुल! आपकी आवश्यकताओं को व्यक्तिगत रूप से पूरा करने के लिए मैं आपका कॉल हमारे वरिष्ठ प्रॉपर्टी मैनेजर को तुरंत ट्रांसफर कर रहा हूँ।")
        else:
            return out("With absolute pleasure! I am transferring your request directly to our senior real estate advisory team who will provide you with personalized, dedicated guidance.")

    # 6. Brochure / Floor Plan / WhatsApp Request (INT-02)
    if any(x in t for x in ["brochure", "whatsapp", "pdf", "floor plan", "details on mobile", "బ్రోచర్", "వాట్సాప్", "పిడిఎఫ్", "ప్లాన్స్", "వివరాలు పంపండి", "ब्रोशर", "व्हाट्सएप"]):
        if lang == "Telugu":
            return out("చాలా సంతోషం అండీ! మా ప్రాజెక్ట్ సమగ్ర ఈ-బ్రోచర్, 2D/3D ఫ్లోర్ ప్లాన్స్ మరియు ధరల వివరాలను మీ రిజిస్టర్డ్ వాట్సాప్ నంబర్‌కు మా టీమ్ వెంటనే షేర్ చేస్తుంది అండీ. మీరు ఏ లొకేషన్ వివరాలు పరిశీలించాలనుకుంటున్నారు?")
        elif lang == "Hindi":
            return out("बहुत बढ़िया जी! हमारे प्रोजेक्ट का विस्तृत ई-ब्रोशर, फ्लोर प्लान्स और मूल्य सूची आपके पंजीकृत व्हाट्सएप नंबर पर शीघ्र भेज दी जाएगी। आप किस लोकेशन में रुचि रखते हैं?")
        else:
            return out("Delighted to assist! I have arranged for our team to dispatch the high-resolution digital brochure, floor plans, and pricing sheet directly to your WhatsApp number right away. Which project would you like to review first?")

    # 7. Older brochure price objection (PRICE-02)
    if any(x in t for x in ["older price", "brochure says", "discount", "earlier", "old rate", "website says", "తక్కువ ఉంది", "డిస్కౌంట్", "పాత ధర", "छूट"]):
        if lang == "Telugu":
            return out("మీరు గమనించింది చాలా సరైన పరిశీలన అండీ. పాత బ్రోచర్‌లో ప్రారంభ లాంచ్ ఆఫర్ ధరలు ఉండేవి. ప్రస్తుతం నిర్మాణం శరవేగంగా పురోగమించడంతో తాజా రేరా బేస్ ప్రైస్ అమల్లో ఉంది. మా సేల్స్ హెడ్ మీకు ప్రత్యేక ఆఫర్ మరియు కస్టమైజ్డ్ పేమెంట్ ప్లాన్ వివరాలు అందిస్తారు అండీ.")
        elif lang == "Hindi":
            return out("आपकी यह बात बिलकुल सही है जी। पुराने ब्रोशर में शुरुआती लॉन्च कीमतें थीं। वर्तमान में निर्माण प्रगति के आधार पर संशोधित दरें लागू हैं। हमारे सेल्स हेड आपके लिए विशेष ऑफर तैयार करेंगे।")
        else:
            return out("You raise a very valid point! Previous brochures reflected early pre-launch pricing. With construction progressing ahead of schedule, current RERA effective rates apply. Our sales director would be delighted to discuss exclusive tailored pricing options for you.")

    # 8. Amenities query (RAG-01)
    if any(x in t for x in ["amenities", "facilities", "clubhouse", "gym", "swimming pool", "features", "సదుపాయాలు", "క్లబ్‌హౌస్", "స్విమ్మింగ్ పూల్", "జిమ్"]):
        if "kokapet" in t or "కోకాపేట్" in t or "కోకాపేట" in t or "heights" in t:
            if lang == "Telugu":
                return out("కోకాపేట్‌లోని UrbanNest Heights లో 40,000 చదరపు అడుగుల గ్రాండ్ లగ్జరీ క్లబ్‌హౌస్, ఒలింపిక్ సైజు స్విమ్మింగ్ పూల్, అత్యాధునిక జిమ్, రూఫ్‌టాప్ గార్డెన్ మరియు 24/7 సెక్యూరిటీ ఉన్నాయి అండీ. కుటుంబ సమేతంగా నివసించడానికి ఇది అద్భుతమైన ఎంపిక.")
            else:
                return out("UrbanNest Heights in Kokapet features an opulent 40,000 sq.ft clubhouse, infinity swimming pool, cutting-edge fitness center, sports courts, and landscaped sky lounges. Would you like to tour these amenities in person?")
        elif "narsingi" in t or "నార్సింగి" in t or "greenvista" in t:
            if lang == "Telugu":
                return out("నార్సింగి లోని GreenVista ప్రాజెక్ట్‌లో 80% ఓపెన్ స్పేస్, ల్యాండ్‌స్కేప్డ్ గార్డెన్స్, యోగా మెడిటేషన్ డెక్ మరియు క్లబ్‌హౌస్ సదుపాయాలు ఉన్నాయి అండీ.")
            else:
                return out("GreenVista in Narsingi boasts 80% expansive green open spaces, organic jogging trails, yoga pavilion, and wellness club.")
        else:
            if lang == "Telugu":
                return out("మా అన్ని ప్రాజెక్టులలో వరల్డ్ క్లాస్ క్లబ్‌హౌస్, స్విమ్మింగ్ పూల్, జిమ్, చిల్డ్రన్స్ ప్లే ఏరియా మరియు నిరంతర భద్రతా సదుపాయాలు అందుబాటులో ఉన్నాయి అండీ.")
            else:
                return out("Across all UrbanNest communities, we provide world-class clubhouses, temperature-regulated pools, athletic courts, and lush landscaped spaces.")

    # 9. Low budget alternative (QUAL-02)
    if any(x in t for x in ["40", "45", "50", "low budget", "cheap", "తక్కువ", "small budget"]):
        if lang == "Telugu":
            return out("మీ బడ్జెట్ పరిమితిని మేము పూర్తిగా గౌరవిస్తున్నాము అండీ. కోకాపేట్ మరియు నార్సింగిలో ప్రీమియం గేటెడ్ యూనిట్లు ₹76 లక్షల నుండి ఉన్నాయి. అయితే మియాపూర్ లోని LakeView Homes లో సుమారు ₹69 లక్షల నుండి రెడీ-టు-మూవ్ అపార్ట్‌మెంట్లు అందుబాటులో ఉన్నాయి అండీ. వాటి వివరాలు పరిశీలిస్తారా?")
        else:
            return out("I sincerely respect your budget parameters. While Kokapet luxury units start around ₹76 Lakhs, our LakeView Homes in Miyapur features beautiful ready-to-move homes closer to ₹69 Lakhs. Would that be of interest to explore?")

    # 10. Pricing specific queries (PRICE-01)
    if any(x in t for x in ["price", "cost", "ధర", "రేట్", "rate", "budget", "daam", "kitna", "ఖరీదు", "ఎంత"]):
        if "kokapet" in t or "కోకాపేట్" in t or "కోకాపేట" in t or "heights" in t:
            if lang == "Telugu":
                return out("కోకాపేట్‌లోని UrbanNest Heights లో విశాలమైన 2 BHK ప్రారంభ ధర సుమారు ₹76 లక్షలు మరియు లగ్జరీ 3 BHK ప్రారంభ ధర సుమారు ₹1.05 కోట్లు అండీ. మీ అవసరాలకు తగిన విస్తీర్ణంపై సమగ్ర కొటేషన్ సిద్ధం చేయమంటారా అండీ?")
            else:
                return out("UrbanNest Heights in Kokapet offers spacious 2 BHK units starting from ₹76 Lakhs and premium 3 BHK residences from ₹1.05 Crores indicative base price. What unit size best suits your family?")
        elif "narsingi" in t or "నార్సింగి" in t or "greenvista" in t:
            if lang == "Telugu":
                return out("నార్సింగి లోని GreenVista ప్రాజెక్ట్‌లో 2 & 3 BHK అపార్ట్‌మెంట్ల ప్రారంభ ధర సుమారు ₹82 లక్షల నుండి లభిస్తున్నాయి అండీ.")
            else:
                return out("GreenVista in Narsingi offers premium 2 & 3 BHK homes with indicative pricing starting at approximately ₹82 Lakhs.")
        elif "tellapur" in t or "తెల్లాపూర్" in t or "skyresidency" in t:
            if lang == "Telugu":
                return out("తెల్లాపూర్ లోని SkyResidency ప్రాజెక్ట్‌లో ప్రీమియం 3 BHK లగ్జరీ అపార్ట్‌మెంట్లు సుమారు ₹1.08 కోట్ల నుండి ప్రారంభమవుతాయి అండీ.")
            else:
                return out("SkyResidency in Tellapur presents luxury 3 BHK residences starting from an indicative ₹1.08 Crores.")
        elif "miyapur" in t or "మియాపూర్" in t or "lakeview" in t:
            if lang == "Telugu":
                return out("మియాపూర్ లోని LakeView Homes రెడీ-టు-మూవ్ 2 BHK ఫ్లాట్స్ ప్రారంభ ధర సుమారు ₹69 లక్షలు అండీ.")
            else:
                return out("LakeView Homes in Miyapur features ready-to-move 2 BHK residences starting at approximately ₹69 Lakhs.")
        else:
            if lang == "Telugu":
                return out("హైదరాబాద్‌లోని మా ప్రాజెక్టులలో 2 & 3 BHK అపార్ట్‌మెంట్లు ₹69 లక్షల నుండి ₹1.45 కోట్ల వరకు అందుబాటులో ఉన్నాయి అండీ. మీ బడ్జెట్ శ్రేణి ఎంతవరకు అనుకుంటున్నారు?")
            else:
                return out("Our residential communities across Hyderabad span indicative pricing from ₹69 Lakhs to ₹1.45 Crores. What budget range do you have in mind?")

    # 11. Location & BHK query (QUAL-01)
    if "kokapet" in t or "కోకాపేట్" in t or "కోకాపేట" in t:
        if lang == "Telugu":
            return out("కోకాపేట్‌లోని మా ప్రెస్టీజియస్ ప్రాజెక్ట్ UrbanNest Heights అత్యుత్తమ ఎంపిక అండీ. ఇక్కడ 2 మరియు 3 BHK అపార్ట్‌మెంట్లు (1107 నుండి 1827 చదరపు అడుగులు) అందుబాటులో ఉన్నాయి. మీరు ఎప్పుడు నివాసం ఉండాలనుకుంటున్నారు అండీ?")
        else:
            return out("Kokapet is Hyderabad's most sought-after growth destination! UrbanNest Heights features expansive 2 & 3 BHK homes ranging from 1107 to 1827 sq.ft. What is your expected moving timeline?")
    elif "narsingi" in t or "నార్సింగి" in t:
        if lang == "Telugu":
            return out("నార్సింగి లోని GreenVista ప్రాజెక్ట్ ఔటర్ రింగ్ రోడ్డుకు మరియు ఫైనాన్షియల్ డిస్ట్రిక్ట్‌కు అత్యంత సమీపంలో ఉంది అండీ. ఇక్కడ 2 & 3 BHK ప్రీమియం యూనిట్లు ఉన్నాయి. మీ బడ్జెట్ ఎంతవరకు ప్లాన్ చేస్తున్నారు అండీ?")
        else:
            return out("Narsingi is wonderfully connected to the Financial District and ORR. Our GreenVista community offers elegant 2 & 3 BHK residences. What budget bracket are you considering?")
    elif "tellapur" in t or "తెల్లాపూర్" in t:
        if lang == "Telugu":
            return out("తెల్లాపూర్ లోని SkyResidency ప్రాజెక్ట్ ఐటీ ఉద్యోగులకు మరియు కుటుంబాలకు ప్రశాంతమైన జీవనశైలి అందిస్తుంది అండీ. ఇక్కడ విశాలమైన 3 BHK ఫ్లాట్స్ అందుబాటులో ఉన్నాయి.")
        else:
            return out("SkyResidency in Tellapur offers a serene, elevated lifestyle with sprawling 3 BHK configurations. Would you like to review the floor plans?")
    elif "miyapur" in t or "మియాపూర్" in t:
        if lang == "Telugu":
            return out("మియాపూర్ లోని LakeView Homes మెట్రో కారిడార్‌కు అత్యంత సమీపంలో ఉన్న రెడీ-టు-మూవ్ 2 BHK ప్రాజెక్ట్ అండీ.")
        else:
            return out("LakeView Homes in Miyapur offers ready-to-move 2 BHK convenience minutes away from the Miyapur metro corridor.")

    # 12. Budget provided (e.g. "Around 1 crore", "80 lakhs", "1.2 cr")
    if any(x in t for x in ["crore", "cr", "కోటి", "లక్షలు", "lakh", "lakhs", "80", "75", "100", "1.2", "1.5"]):
        if lang == "Telugu":
            return out("అద్భుతమైన బడ్జెట్ ప్లానింగ్ అండీ! మీ బడ్జెట్ శ్రేణికి కోకాపేట్‌లోని UrbanNest Heights మరియు నార్సింగిలోని GreenVista ప్రాజెక్టులలో అత్యుత్తమ కార్నర్ యూనిట్లు ఖచ్చితంగా సరిపోతాయి. ఈ వారాంతంలో మీరు ప్రత్యక్షంగా ప్రాజెక్ట్ సైట్ విజిట్‌కు రాగలరా అండీ?")
        else:
            return out("That is an ideal budget range! It pairs wonderfully with premium unit selections at UrbanNest Heights in Kokapet and GreenVista in Narsingi. May I arrange a personalized site walkthrough for you this weekend?")

    # 13. Site visit confirmation (INT-01)
    if any(x in t for x in ["visit", "sunday", "saturday", "weekend", "tomorrow", "vastanu", "ok", "sure", "chusta", "వస్తాను", "చూస్తాను", "విజిట్"]):
        if lang == "Telugu":
            return out("మీ నిర్ణయం ఎంతో సంతోషాన్నిచ్చింది అండీ! మీ సైట్ విజిట్ రిక్వెస్ట్‌ను అత్యంత ప్రాధాన్యతతో నమోదు చేశాము. మా సీనియర్ రిలేషన్షిప్ మేనేజర్ మీకు రూట్ మ్యాప్ మరియు కన్ఫర్మేషన్ వివరాలను వాట్సాప్ ద్వారా పంపిస్తారు అండీ. మీకు మరియు మీ కుటుంబానికి శుభదినం!")
        elif lang == "Hindi":
            return out("बहुत खुशी हुई जी! आपकी साइट विजिट की रिक्वेस्ट प्राथमिकता के साथ दर्ज कर ली गई है। हमारे रिलेशनशिप मैनेजर रूट मैप और समय आपको साझा करेंगे। आपका दिन शुभ हो।")
        else:
            return out("It is truly our pleasure! Your VIP site visit request has been logged with highest priority. Our senior relationship manager will coordinate the exact timing and share directions via WhatsApp. Have a wonderful and blessed day ahead!")

    # Default greeting
    if lang == "Telugu":
        return out("నమస్కారం అండీ! నేను అర్బన్‌నెస్ట్ ప్రాపర్టీస్ నుంచి మాట్లాడుతున్నాను. హైదరాబాద్ లోని కోకాపేట్, నార్సింగి మరియు తెల్లాపూర్ లలో మా వద్ద ప్రపంచ స్థాయి సదుపాయాలతో కూడిన లగ్జరీ 2 & 3 BHK గృహాలు ఉన్నాయి అండీ. మీకు ఏ లొకేషన్‌లో ప్రాపర్టీ పరిశీలించాలనుందో తెలియజేస్తారా అండీ?")
    elif lang == "Hindi":
        return out("सादर नमस्ते जी! मैं अर्बननेस्ट प्रॉपर्टीज से बात कर रहा हूँ। हैदराबाद के कोकापेट, नारसिंगी और तेल्लापुर में हमारे पास विश्वस्तरीय सुविधाओं से युक्त 2 व 3 बीएचके फ्लैट्स उपलब्ध हैं जी। आपकी पसंदीदा लोकेशन कौन सी है?")
    else:
        return out("A very warm welcome from UrbanNest Properties! We feature distinguished 2 and 3 BHK luxury residences across Kokapet, Narsingi, and Tellapur in Hyderabad. Which location and configuration may I assist you with today?")

def _humanize_for_speech(text: str, language: str = "Telugu") -> str:
    """Clean markdown and normalize currency/unit abbreviations so TTS speaks naturally."""
    if not text:
        return text
    cleaned = re.sub(r"[*_`#]+", "", text).strip()
    lang = language.lower()
    if lang in ("telugu", "te"):
        cleaned = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*L\b", r"\1 లక్షలు", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\b(\d+(?:\.\d+)?)\s*L\b", r"\1 లక్షలు", cleaned)
        cleaned = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*(?:Cr|crores?)\b", r"\1 కోట్లు", cleaned, flags=re.IGNORECASE)
        cleaned = cleaned.replace("₹", "")
    elif lang in ("hindi", "hi"):
        cleaned = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*L\b", r"\1 लाख", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*(?:Cr|crores?)\b", r"\1 करोड़", cleaned, flags=re.IGNORECASE)
        cleaned = cleaned.replace("₹", "")
    else:
        cleaned = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*L\b", r"\1 lakhs rupees", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\b(\d+(?:\.\d+)?)\s*L\b", r"\1 lakhs", cleaned)
        cleaned = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*(?:Cr|crores?)\b", r"\1 crores rupees", cleaned, flags=re.IGNORECASE)
        cleaned = cleaned.replace("₹", "Rs ")
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def _format_chat_history(history: Optional[List[Dict[str, str]]], limit: int = 6) -> List[Dict[str, str]]:
    """Convert internal turn dicts into OpenAI-compatible chat messages."""
    msgs: List[Dict[str, str]] = []
    if not history:
        return msgs
    for turn in history[-limit:]:
        text = (turn.get("text") or "").strip()
        if not text:
            continue
        role_raw = (turn.get("role") or "user").lower()
        role = "assistant" if role_raw == "assistant" else "user"
        msgs.append({"role": role, "content": text})
    return msgs


def _build_voice_system_prompt(language: str, context: str) -> str:
    lang = language.lower()
    if lang in ("english", "en"):
        lang_rule = "CRITICAL LANGUAGE RULE: Reply STRICTLY in warm, natural spoken Indian English ONLY. NEVER write Telugu or Hindi script even if the caller previously spoke Telugu."
    elif lang in ("hindi", "hi"):
        lang_rule = "CRITICAL LANGUAGE RULE: Reply STRICTLY in natural, polite spoken Hindi (Devanagari script) ONLY."
    else:
        lang_rule = "CRITICAL LANGUAGE RULE: Reply STRICTLY in natural, friendly spoken Hyderabad Telugu script ONLY. Never write 'L' or 'Cr' — write 'లక్షలు' or 'కోట్లు'."

    return (
        "You are Priya, a warm, helpful, human-sounding real estate advisor calling from UrbanNest Properties in Hyderabad.\n"
        f"{lang_rule}\n"
        "CONVERSATION STYLE:\n"
        "- Speak like a real human on a quick phone call: warm, clear, natural, and concise (strictly 1 short conversational sentence, 10-16 words max).\n"
        "- NEVER repeat 'Namaskaram I am Priya from UrbanNest' after the opening greeting.\n"
        "- Follow conversation history carefully: if the caller asks 'price' or 'in English' after asking about Kokapet 3 BHK, answer specifically about Kokapet 3 BHK!\n"
        "- STT FIX: Phone speech-to-text often mishears 'price' as 'rice' / 'రైస్'. In this real estate call, ALWAYS interpret 'rice'/'రైస్' as 'price' and answer the property price directly!\n"
        "- Inventory Rule: UrbanNest ONLY sells new flats and villas (NO rentals). Politely decline rentals clearly.\n"
        "- Grounding: ONLY quote numbers present in the Verified Property Facts below.\n\n"
        f"Verified Property Facts:\n{context}"
    )


def llm_reply(user_text: str, context: str = "", language: str = "Telugu", history: Optional[List[Dict[str, str]]] = None) -> str:
    """Generate fast, humanized, context-aware conversational reply using Sarvam 105B -> Groq -> Local Ollama -> Grounded rules."""
    lang = language or detect_language(user_text) or "Telugu"
    system_instruction = _build_voice_system_prompt(lang, context)
    chat_history = _format_chat_history(history, limit=6)
    messages = [{"role": "system", "content": system_instruction}, *chat_history, {"role": "user", "content": user_text}]

    def _finalize(raw_text: str) -> str:
        humanized = _humanize_for_speech(raw_text, lang)
        return enforce_politeness(humanized, lang)

    def _script_matches_language(resp_text: str) -> bool:
        has_te = bool(re.search(r"[\u0C00-\u0C7F]", resp_text))
        has_hi = bool(re.search(r"[\u0900-\u097F]", resp_text))
        if lang.lower() in ("english", "en") and (has_te or has_hi):
            return False
        if lang.lower() in ("telugu", "te") and re.search(r"[\u0C80-\u0CFF\u0D00-\u0D7F\u0B80-\u0BFF]", resp_text):
            return False
        return True

    # 1. First priority: Sarvam AI Conversational LLM (fast Indic + English conversational model)
    if SARVAM_API_KEY:
        try:
            url = "https://api.sarvam.ai/v1/chat/completions"
            headers = {
                "api-subscription-key": SARVAM_API_KEY,
                "Content-Type": "application/json"
            }
            payload = {
                "model": "sarvam-105b-conversations",
                "messages": messages,
                "temperature": 0.2,
                "max_tokens": 65
            }
            resp = _HTTP_SESSION.post(url, json=payload, headers=headers, timeout=4.5)
            if resp.status_code == 200:
                answer = (resp.json()["choices"][0]["message"].get("content") or "").strip()
                if answer and _script_matches_language(answer):
                    return _finalize(answer)
        except Exception:
            pass

    # 2. Second priority: Groq API (ultra-fast fallback with full language & history support)
    if GROQ_API_KEY:
        try:
            from groq import Groq
            client = Groq(api_key=GROQ_API_KEY)
            chat_completion = client.chat.completions.create(
                messages=messages,
                model=GROQ_MODEL or "llama-3.1-8b-instant",
                temperature=0.2,
                max_tokens=65
            )
            resp = (chat_completion.choices[0].message.content or "").strip()
            if resp and len(resp) > 5 and _script_matches_language(resp):
                return _finalize(resp)
        except Exception:
            pass

    # 3. Third priority: Local CPU Ollama
    prompt = f"""{SYSTEM_PROMPT}

VERIFIED PROPERTY FACTS:
{context}

CONVERSATION CONTEXT:
Language: {lang}
Customer Utterance: "{user_text}"

TASK:
Produce a warm, polite, natural phone reply strictly in {lang} (1 short sentence, max 16 words).
Assistant Reply:"""
    try:
        r = _HTTP_SESSION.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "num_gpu": OLLAMA_NUM_GPU,
                    "num_thread": OLLAMA_NUM_THREAD,
                    "temperature": 0.2
                }
            },
            timeout=5
        )
        if r.status_code == 200:
            resp = r.json().get("response", "").strip()
            if resp and len(resp) > 10 and _script_matches_language(resp):
                return _finalize(resp)
    except Exception:
        pass

    fallback_resp = smart_grounded_reply(user_text, context, lang, history)
    return _finalize(fallback_resp)


def generate_voice_audio(text: str, language: str = "Telugu") -> Optional[str]:
    """Generate cached audio file for spoken voice output in the Browser Simulator."""
    try:
        import hashlib
        from gtts import gTTS
        lang_code = "te" if language.lower() in ("telugu", "te") else ("hi" if language.lower() in ("hindi", "hi") else "en")
        AUDIO_DIR.mkdir(parents=True, exist_ok=True)
        cache_key = hashlib.md5(f"{lang_code}:{text}".encode("utf-8")).hexdigest()[:12]
        filename = f"audio_{cache_key}.mp3"
        filepath = AUDIO_DIR / filename
        if filepath.exists():
            return str(filepath)
        tts = gTTS(text=text, lang=lang_code, slow=False)
        tts.save(str(filepath))
        return str(filepath)
    except Exception:
        return None

def transcribe_audio_bytes(audio_bytes: bytes) -> str:
    """Transcribe speech audio into text using faster-whisper on CPU."""
    try:
        from faster_whisper import WhisperModel
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(audio_bytes)
            tmp_path = f.name
        try:
            model = WhisperModel("tiny", device="cpu", compute_type="int8")
            segments, _ = model.transcribe(tmp_path)
            return " ".join([s.text for s in segments]).strip()
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    except Exception as e:
        return f"[Audio input received: {e}]"
