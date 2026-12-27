"""Language bridge: no tools or credentials are exposed to translation requests."""
import re,unicodedata
from collections import Counter

LANGUAGES={"en-IN":"English","hi-IN":"Hindi","te-IN":"Telugu"}
def detect_language(text,preferred="auto"):
    if preferred in LANGUAGES and preferred!="en-IN":return preferred
    if re.search(r"[\u0c00-\u0c7f]",text):return "te-IN"
    if re.search(r"[\u0900-\u097f]",text):return "hi-IN"
    return "en-IN"

def key(text):
    return re.sub(r"\s+"," ",unicodedata.normalize("NFC",text).strip().casefold()).rstrip("!.?।").strip()

# Exact phrases only. An LLM translation can NEVER create affirmative consent.
AFFIRM={"yes","yes confirm","confirm","place order","haan","ha","han","haan confirm","haan kar do","हाँ","हां","हाँ पुष्टि करें","అవును","అవును నిర్ధారించండి","avunu"}
AFFIRM.update({"yes place it","yes place order","yes, place it","yes, place order","yes, place the order","yes place the order","yes, ab place kar do","haan, ab place kar do","haan ab place kar do"})
DENY={"no","cancel","not now","nahi","नहीं","नही","లేదు","కాదు","vaddu","వద్దు"}
DIRECT={
 "चिकन बिरयानी":"chicken biryani","చికెన్ బిర్యానీ":"chicken biryani","చికెన్ బిర్యాని":"chicken biryani",
 "वेज बिरयानी":"veg biryani","अब वेज बिरयानी":"now veg biryani","వెజ్ బిర్యానీ":"veg biryani","ఇప్పుడు వెజ్ బిర్యానీ":"now veg biryani","बिरयानी":"biryani","బిర్యానీ":"biryani","मसाला डोसा":"masala dosa","మసాలా దోస":"masala dosa",
 "इडली":"idli","ఇడ్లీ":"idli","और दिखाओ":"show more","మరిన్ని చూపించు":"show more",
 "कार्ट दिखाओ":"show cart","కార్ట్ చూపించు":"show cart","ऑर्डर ट्रैक करो":"track order","ఆర్డర్ ట్రాక్ చేయి":"track order",
 "दो कर दो":"make it two","రెండు చేయి":"make it two","ऑर्डर की समीक्षा करो":"preview order","ఆర్డర్ సమీక్షించు":"preview order",
 "ऑर्डर रद्द करो":"cancel order","ఆర్డర్ రద్దు చేయి":"cancel order",
 "कीमत के अनुसार":"sort by price","ధర ప్రకారం":"sort by price",
}
DIRECT.update({"यूपीआई":"upi","यूपीआई से भुगतान करो":"pay with upi","नकद भुगतान":"cash on delivery","कैश ऑन डिलीवरी":"cash on delivery","कार्ड से भुगतान करो":"pay with card","యూపీఐ":"upi","యూపీఐతో చెల్లించు":"pay with upi","నగదు చెల్లింపు":"cash on delivery","క్యాష్ ఆన్ డెలివరీ":"cash on delivery","కార్డుతో చెల్లించు":"pay with card","upi se pay karo":"pay with upi","cash de dunga":"cash on delivery"})
DIRECT.update({x:"yes" for x in AFFIRM if x not in {"yes","yes confirm","confirm","place order","haan","ha","han","haan confirm","haan kar do"} and not re.search(r"\bplace\b",x)})
DIRECT.update({x:"no" for x in DENY if x not in {"no","cancel","not now","nahi"}})
def ascii_digits(text):
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)
def numbers(text):
    return Counter(re.findall(r"\d+(?:[.,]\d+)*",ascii_digits(text)))
def direct_request(text):
    value=key(ascii_digits(text))
    if value in DIRECT:return DIRECT[value]
    # Exact local-language ordinal selections; no translation can create checkout consent.
    words={"पहला":1,"पहली":1,"दूसरा":2,"दूसरी":2,"तीसरा":3,"तीसरी":3,"चौथा":4,"पाँचवाँ":5,
           "మొదటి":1,"రెండవ":2,"రెండో":2,"మూడవ":3,"మూడో":3,"నాలుగవ":4,"ఐదవ":5,
           "pehla":1,"pehli":1,"dusra":2,"doosra":2,"dusri":2,"teesra":3,"chautha":4,"paanchva":5}
    for word,n in words.items():
        if re.fullmatch(re.escape(word)+r" (?:विकल्प|वाला|वाली|ఎంపిక|వికల్పం|wala|wali|option)(?: (?:चुनो|चुनें|जोड़ो|एड करो|ఎంచుకో|ఎంచుకోండి|జోడించు|add kar do|add karo|select karo))?",value):
            return "choose option "+str(n)
    for pattern in (r"विकल्प (\d+) चुनो",r"వికల్పం (\d+) ఎంచుకో",r"ఎంపిక (\d+)(?: ఎంచుకో)?"):
        m=re.fullmatch(pattern,value)
        if m:return "choose option "+m[1]
    return None
def native_text(text):
    return bool(re.search(r"[\u0900-\u097f\u0c00-\u0c7f]",text))

FALLBACK={
 "hi-IN":"इस अनुरोध का सुरक्षित अनुवाद अभी उपलब्ध नहीं है। कृपया अंग्रेज़ी में लिखें या फिर कोशिश करें। कोई नया ऑर्डर नहीं दिया गया।",
 "te-IN":"ఈ అభ్యర్థనను సురక్షితంగా అనువదించడం ప్రస్తుతం సాధ్యం కాలేదు. ఇంగ్లీష్‌లో రాయండి లేదా మళ్లీ ప్రయత్నించండి. కొత్త ఆర్డర్ చేయలేదు.",
}
# Critical transaction messages are deterministic, never model-generated translations.
TRANSACTION={
 "hi-IN":{
 "payment_review":"भुगतान तरीका चुनें: UPI, कार्ड, वॉलेट, नेट बैंकिंग या कैश ऑन डिलीवरी। भुगतान केवल सिमुलेशन है। फिर ऑर्डर की समीक्षा और पुष्टि करें।",
 "address_request":"डिलीवरी का पता चुनें या पूरा पता दर्ज करें। आप चाहें तो अपना स्थान साझा कर सकते हैं।",
 "preview":"पूरे कार्ट की समीक्षा करें। इस सिमुलेटेड ऑर्डर के लिए स्पष्ट रूप से हाँ लिखें या पुष्टि बटन दबाएँ।",
 "high_value_review":"₹2,000 से अधिक का ऑर्डर है। अतिरिक्त समीक्षा के लिए हाँ लिखें; फिर अंतिम पुष्टि आवश्यक होगी।",
 "placed":"सिमुलेटेड ऑर्डर सफलतापूर्वक दिया गया है।",
 "cancel_review":"क्या इस सिमुलेटेड ऑर्डर को रद्द करना है? पुष्टि के लिए हाँ लिखें।",
 "cancelled":"सिमुलेटेड ऑर्डर रद्द कर दिया गया है।",
 "tracking":"यह आपके सिमुलेटेड ऑर्डर की स्थिति है।",
 },
 "te-IN":{
 "payment_review":"చెల్లింపు పద్ధతి ఎంచుకోండి: UPI, కార్డు, వాలెట్, నెట్ బ్యాంకింగ్ లేదా క్యాష్ ఆన్ డెలివరీ. డబ్బు వసూలు చేయబడదు. తరువాత ఆర్డర్‌ను సమీక్షించి నిర్ధారించండి.",
 "address_request":"డెలివరీ చిరునామాను ఎంచుకోండి లేదా పూర్తి చిరునామా నమోదు చేయండి. కావాలంటే మీ స్థానాన్ని పంచుకోండి.",
 "preview":"కార్ట్ మొత్తాన్ని పరిశీలించండి. ఈ సిమ్యులేటెడ్ ఆర్డర్ కోసం స్పష్టంగా అవును అని రాయండి లేదా నిర్ధారణ బటన్ నొక్కండి.",
 "high_value_review":"ఆర్డర్ ₹2,000 కంటే ఎక్కువ. అదనపు సమీక్ష కోసం అవును అని రాయండి; ఆ తరువాత తుది నిర్ధారణ అవసరం.",
 "placed":"సిమ్యులేటెడ్ ఆర్డర్ విజయవంతంగా నమోదైంది.",
 "cancel_review":"ఈ సిమ్యులేటెడ్ ఆర్డర్ రద్దు చేయాలా? నిర్ధారించడానికి అవును అని రాయండి.",
 "cancelled":"సిమ్యులేటెడ్ ఆర్డర్ రద్దు అయింది.",
 "tracking":"ఇది మీ సిమ్యులేటెడ్ ఆర్డర్ స్థితి.",
 }}
def transaction_text(result,lang):
    text=TRANSACTION.get(lang,{}).get(result["kind"])
    if not text:
        if result["kind"]=="cart" and result.get("alternatives"):
            count=len(result["alternatives"])
            return (f"{count} मिलते-जुलते विकल्प मिले। नंबर चुनें; कार्ट में कुछ नहीं जोड़ा गया।" if lang=="hi-IN" else f"{count} సరిపోలే ఎంపికలు ఉన్నాయి. ఒక నంబర్ ఎంచుకోండి; కార్ట్‌లో ఏదీ జోడించలేదు.") if "nothing" in result["message"].lower() else None
        return None
    if result["kind"] in {"preview","high_value_review"} and result.get("cart"):
        c=result["cart"]
        details=", ".join(f'{x["name"]} × {x["quantity"]}' for x in c["items"])
        unit="मिनट" if lang=="hi-IN" else "నిమిషాలు"
        text=f'{details} · ₹{c["total"]:,} · {c["eta_minutes"]} {unit} (ETA). '+text
    return text

def validate_incoming(source, translated, extract_exclusions=None):
    # The existing English parser receives the complete translation, not just an
    # inferred dish. Reject obvious dropped native allergy/diet/negation terms.
    if numbers(source)!=numbers(translated):raise ValueError("Translation changed numeric values")
    t=translated.casefold()
    terms={
        "peanut":("मूंगफली","मूँगफली","వేరుశెనగ","పల్లీలు","పల్లీ"),
        "tree nut":("काजू","बादाम","జీడిపప్పు","బాదం"),
        "milk":("दूध","పాలు"),
        "egg":("अंडा","अंडे","గుడ్డు","గుడ్లు"),
        "vegetarian":("शाकाहारी","శాకాహారం","శాకాహార"),
        "jain":("जैन","జైన్"),
        "soy":("सोया","సోయా"),
        "gluten":("ग्लूटेन","గ్లూటెన్"),
        "shellfish":("झींगा","झींगे","రొయ్యలు","రొయ్య"),
    }
    synonyms={"peanut":r"peanut|groundnut","tree nut":r"tree.nut|cashew|almond","milk":r"milk|dairy","egg":r"egg","vegetarian":r"vegetarian|\bveg\b","jain":r"jain","soy":r"soy|soya","gluten":r"gluten","shellfish":r"shellfish|prawn|shrimp"}
    for term,words in terms.items():
        if any(w in source for w in words) and not re.search(synonyms[term],t):
            raise ValueError("Translation dropped a dietary term")
    if any(x in source for x in ("बिना","नहीं","मत ","के बगैर","లేకుండా","వద్దు","కాదు","లేదు")) and not re.search(r"\b(no|not|without|avoid|exclude|free|never|don't|cannot|can't)\b",t):
        raise ValueError("Translation dropped a negative condition")

    # A translated negative elsewhere in the sentence is not enough. If native
    # allergy terms and negation coexist, verify that the translated request
    # actually excludes those categories before allowing a purchase flow.
    if extract_exclusions and any(x in source for x in ("बिना","नहीं","मत ","के बगैर","एलर्जी","అలెర్జీ","లేకుండా","వద్దు","కాదు","లేదు")):
        known,_=extract_exclusions(translated)
        categories={"peanut":"peanut","tree nut":"tree_nut","milk":"dairy","egg":"egg","soy":"soy","gluten":"gluten","shellfish":"shellfish"}
        for term,category in categories.items():
            if any(w in source for w in terms[term]) and category not in known:
                raise ValueError("Translation did not preserve an explicit allergen exclusion")
