"""
scripts/enrich_nlp_datasets.py — Generate high-diversity, realistic multilingual
datasets for Hindi and Hinglish scam detection to eliminate overfitting and
template memorization.
"""
import os
import random
import pandas as pd
from pathlib import Path

random.seed(42)

BASE_DIR = Path(__file__).resolve().parent.parent
MESSAGES_DIR = BASE_DIR / "mini-services" / "ml-service" / "data" / "raw" / "messages"
MESSAGES_DIR.mkdir(parents=True, exist_ok=True)

# -----------------------------------------------------------------------------
# 1. HINGLISH GENERATOR (Roman Script Code-Mixed)
# -----------------------------------------------------------------------------
BANKS = ["SBI", "HDFC", "ICICI", "PNB", "Axis Bank", "Kotak", "Bank of Baroda", "Canara Bank", "Union Bank"]
APPS = ["PhonePe", "Paytm", "Google Pay", "BHIM UPI", "Amazon Pay"]
BOARDS = ["MSEB", "BSES", "UPPCL", "DHBVN", "Tata Power", "Adani Electricity", "PSPCL", "WBSEDCL"]
ECOM = ["Amazon", "Flipkart", "Swiggy", "Zomato", "Blinkit", "Myntra", "Zepto"]

HINGLISH_SCAM_TEMPLATES = [
    # KYC & Account Block
    "URGENT: {bank} user, aapka account aaj raat suspend ho jayega. Turant KYC update karein: {url}",
    "Dear Customer, aapka {bank} netbanking block ho gaya hai. Pan card link karne ke liye click kare: {url}",
    "Alert: Aapka {bank} debit card deactivate kar diya gaya hai. Restart karne ke liye call kare {phone}",
    "Aapka bank account unauthorized access ki wajah se freeze hua hai. Verify karne ke liye OTP share karein",
    "Important notice: {bank} KYC pending hai. Agar 24 ghante me verify nahi kiya toh account band ho jayega: {url}",
    "SBI YONO account blocked. Update your PAN immediately to unblock: {url}",
    "{bank} account verify nahi hua hai, biometric update ke liye link open karein: {url}",
    "Dear customer aapka account invalid documents ki wajah se temporary block hai, link pe click karke KYC kare: {url}",

    # Electricity Bill Scams
    "Priye Grahak, aapka {board} bijli connection aaj raat 9:30 baje cut kar diya jayega kyunki pichla bill update nahi hua. Turant call kare {phone}",
    "Bijli bill pending alert: Aapka electricity meter disconnect hone wala hai. Penalty se bachne ke liye is number pe call kare {phone}",
    "Electricity department notice: Dear user your bill of Rs {amount} is unpaid. Power supply will be disconnected tonight. Pay immediately at {url}",
    "{board} power cut warning: Payment update karne ke liye hamare executive {phone} se turant sampark karein",
    "Aapka power bill clear nahi hua hai, connection disconnect hone se bachane ke liye turant call lagayein: {phone}",

    # UPI & QR Cashback Scams
    "Badhai ho! Aapko mila hai Rs {amount} ka instant cashback {app} par. Receive karne ke liye QR scan karein: {url}",
    "{app} Reward: Aapne jeeta hai Rs {amount} flat reward! Paise apne bank me lene ke liye UPI PIN enter karein",
    "Sir aapko ₹{amount} ka refund bheja gaya hai galti se, cancel karne ke liye ye QR code scan karke pin dalein",
    "Aapka Google Pay scratch card unlock ho gaya hai ₹{amount} ka. Claim karne ke liye link pe UPI ID dale: {url}",
    "Cashback received: You have won ₹{amount} in {app} lucky spin! Click here to accept payment: {url}",
    "Payment request: Click here to receive Rs {amount} directly into your bank account: {url}",

    # Lottery & Job Scams
    "KBC Lucky Draw: Aapka mobile number jeeta hai Rs 25 Lakh ka inaam. Claim karne ke liye WhatsApp kare: {phone}",
    "Work from home: YouTube videos like karke daily ₹2000-₹5000 kamayein. Koi investment nahi, join now: {url}",
    "Part time job offer: Telegram pe task complete karein aur har ghante ₹800 payein. Limited seats: {url}",
    "Badhai! PM Mudra yojana ke tahat aapka ₹5,00,000 ka loan approve ho chuka hai 1% byaj par. Processing fee ₹1999 pay karein: {url}",
    "Instant Personal Loan approved without CIBIL score! 5 minute me paisa khate me payein: {url}",
    "Crypto double scheme: 24 ghante me paisa double karein verified VIP trading group me: {url}",
]

HINGLISH_HAM_TEMPLATES = [
    # Bank & Transaction Alerts
    "Dear Customer, your {bank} A/C ending with {acct} is credited with Rs {amount} on {date}. Net balance: Rs {bal}.",
    "Your a/c no. XX{acct} is debited for Rs {amount} on {date} by UPI ref {ref}. Avl Bal: Rs {bal} - {bank}",
    "Transaction successful: Paid Rs {amount} to {merchant} via {app} UPI. UPI Ref ID: {ref}.",
    "{bank}: Rs {amount} withdrawn from ATM at {location} using card ending XX{acct}. If not done by you, SMS BLOCK to 56767.",
    "Salary Credit: Rs {amount} credited to your account XX{acct} by employer on {date}. Available balance: Rs {bal}.",

    # OTPs & Verifications
    "{otp} is your verification code for {service}. Valid for 10 minutes. Do not share this OTP with anyone for security.",
    "Your OTP for login to {app} is {otp}. Never share your OTP, UPI PIN, or password with anyone, including bank staff.",
    "OTP for transaction of Rs {amount} on your card ending {acct} is {otp}. Valid for 5 mins.",
    "{otp} is your one time password for IRCTC ticket booking. Please do not share.",

    # Delivery & E-commerce
    "Your {ecom} order containing {item} is out for delivery today. Delivery agent: {agent} ({phone}). Share OTP {otp} at delivery.",
    "Delivered! Your package from {ecom} has been delivered. How was your delivery experience? Rate us on the app.",
    "Order confirmed: Your order for {item} of Rs {amount} has been placed successfully on {ecom}.",
    "Your Swiggy order from {merchant} is arriving in 20 mins. Track live on the app.",

    # Hard Negatives: Legitimate messages that mention security, KYC, links, or blocking
    "Dear {bank} customer, your KYC update request has been successfully completed at branch. No further action needed.",
    "Security alert from {bank}: Your debit card was blocked on your request. Visit official netbanking to unblock: {url}",
    "Aapka electricity bill payment of Rs {amount} has been successfully paid online. Receipt ref: {ref}.",
    "Aapka account safe hai. {bank} kabhi bhi phone ya SMS par OTP ya password nahi maangta. Satark rahein.",
    "Cashback credited: Rs {amount} added to your {app} wallet for recent shopping. No action required.",
    "Public interest alert: Do not click on unknown links claiming lottery or prizes. Be safe with your {bank} account.",
    "Notice: Your {bank} account KYC verification is active and valid till 2028. Thank you for banking with us.",
    "Dear user, your request to link PAN with account has been accepted by {bank}. Confirmation ref: {ref}.",

    # Personal & Casual Chats
    "Bhai kal subah college kitne baje aana hai? Assignment submit karna hai.",
    "Haan maine payment bhej di hai UPI se, check kar lo ek baar account me aaya kya.",
    "Mummy ka call aaya tha, bol rahi thi ghar aate waqt dahi aur sabzi le aana.",
    "Kal ka match dekha kya? Mast match tha last over tak gaya tha!",
    "Bhai project ka report ready hai, maine email kar diya hai check karke batao.",
    "Theek hai main 10 minute me nikal raha hu, metro station pe milte hain.",
    "Meeting postpone ho gayi hai 3 baje tak, tab tak lunch kar lete hain.",
    "Office pahunch ke call karna, ek important discussion karna hai."
]

# -----------------------------------------------------------------------------
# 2. HINDI GENERATOR (Devanagari Script)
# -----------------------------------------------------------------------------
HINDI_SCAM_TEMPLATES = [
    # KYC & Account Block
    "अति आवश्यक: {bank} ग्राहक, आपका खाता आज रात निलंबित कर दिया जाएगा। तुरंत केवाईसी अपडेट करें: {url}",
    "प्रिय ग्राहक, आपका {bank} नेटबैंकिंग ब्लॉक कर दिया गया है। पैन कार्ड लिंक करने के लिए क्लिक करें: {url}",
    "चेतावनी: आपका बैंक खाता संदिग्ध गतिविधि के कारण रोक दिया गया है। तुरंत सत्यापन करें: {url}",
    "आपका {bank} खाता बंद कर दिया गया है। चालू रखने के लिए अपना आधार नंबर और ओटीपी तुरंत दर्ज करें।",
    "जरूरी सूचना: आपका बैंक खाता 12 घंटे के भीतर ब्लॉक हो जाएगा। बायोमेट्रिक अपडेट के लिए लिंक खोलें: {url}",
    "{bank} अलर्ट: आपके खाते से अनधिकृत लेन-देन का प्रयास किया गया। रोकने के लिए यहां क्लिक करें: {url}",

    # Electricity Bill Scams
    "प्रिय उपभोक्ता, आपका {board} बिजली कनेक्शन आज रात 9:30 बजे काट दिया जाएगा क्योंकि आपका बिल बकाया है। तुरंत संपर्क करें {phone}",
    "बिजली विभाग सूचना: आपका ₹{amount} का बिजली बिल लंबित है। बिजली कटने से बचने के लिए इस नंबर पर संपर्क करें: {phone}",
    "बिजली आपूर्ति चेतावनी: बकाया बिल का भुगतान न करने पर लाइन काट दी जाएगी। बिल अपडेट के लिए कॉल करें {phone}",
    "{board} अधिकारी: आपका पिछला बिजली बिल जमा नहीं हुआ है, तुरंत पेनल्टी से बचने के लिए कॉल करें {phone}",

    # UPI & QR Cashback Scams
    "बधाई हो! आपको {app} पर ₹{amount} का विशेष कैशबैक प्राप्त हुआ है। पैसे प्राप्त करने के लिए यह क्यूआर कोड स्कैन करें।",
    "{app} पुरस्कार: आपने ₹{amount} का नकद इनाम जीता है। अपने खाते में पाने के लिए यूपीआई पिन दर्ज करें: {url}",
    "श्रीमान, गलती से आपके खाते में ₹{amount} भेज दिए गए हैं, वापस करने के लिए तुरंत यह क्यूआर कोड स्कैन करें।",
    "आपका ₹{amount} का स्क्रैच कार्ड अनलॉक हो गया है। सीधे बैंक खाते में पाने के लिए यहां क्लिक करें: {url}",
    "लकी ड्रा ऑफर: आपको मिला ₹{amount} का सीधा बैंक ट्रांसफर। स्वीकार करने के लिए लिंक खोलें: {url}",

    # Lottery & Job Scams
    "केबीसी लकी ड्रा: आपके मोबाइल नंबर ने ₹25 लाख का ईनाम जीता है। राशि प्राप्त करने हेतु व्हाट्सएप करें: {phone}",
    "घर बैठे कमाई: यूट्यूब वीडियो लाइक करके प्रतिदिन ₹2000 से ₹5000 कमाएं। कोई निवेश नहीं, अभी जुड़ें: {url}",
    "प्रधानमंत्री मुद्रा योजना: आपका ₹5,00,000 का ऋण 1% ब्याज पर स्वीकृत हुआ। प्रोसेसिंग फीस जमा करें: {url}",
    "पार्ट टाइम जॉब: घर बैठे टाइपिंग करें और रोजाना ₹1500 कमाएं। संपर्क करें: {url}",
]

HINDI_HAM_TEMPLATES = [
    # Bank & Transaction Alerts
    "प्रिय ग्राहक, आपके {bank} खाते XX{acct} में ₹{amount} दिनांक {date} को जमा किए गए हैं। कुल शेष: ₹{bal}।",
    "आपके खाते XX{acct} से ₹{amount} दिनांक {date} को यूपीआई द्वारा निकाले गए। उपलब्ध शेष: ₹{bal} - {bank}",
    "लेन-देन सफल: {merchant} को ₹{amount} का भुगतान सफलतापूर्वक पूरा हुआ। यूपीआई संदर्भ संख्या: {ref}।",
    "{bank}: आपके डेबिट कार्ड XX{acct} द्वारा एटीएम से ₹{amount} निकाले गए।",
    "वेतन सूचना: आपके बैंक खाते में इस माह का वेतन ₹{amount} क्रेडिट कर दिया गया है।",

    # OTPs
    "{service} के लिए आपका सत्यापन ओटीपी {otp} है। यह 10 मिनट के लिए मान्य है। किसी के साथ साझा न करें।",
    "{bank} में लॉगिन हेतु आपका वन-टाइम पासवर्ड (ओटीपी) {otp} है। सुरक्षा कारणों से इसे गुप्त रखें।",
    "रेलवे टिकट बुकिंग के लिए ओटीपी {otp} है। यह केवल 5 मिनट के लिए वैध है।",

    # Delivery & Orders
    "आपका {ecom} का पार्सल आज डिलीवर किया जाएगा। डिलीवरी एजेंट: {agent} ({phone})। डिलीवरी ओटीपी: {otp}।",
    "सफलतापूर्वक डिलीवर! आपका {ecom} का ऑर्डर डिलीवर कर दिया गया है। आपका धन्यवाद।",
    "ऑर्डर पुष्टि: आपका ₹{amount} का ऑर्डर स्वीकार कर लिया गया है।",

    # Telecom & Utilities
    "आपका मोबाइल रिचार्ज ₹{amount} का सफलतापूर्वक पूरा हुआ। वैधता: 28 दिन, 1.5GB प्रतिदिन डेटा।",
    "दैनिक डेटा अलर्ट: आपने अपने दैनिक डेटा का 50% उपयोग कर लिया है।",
    "बिजली बिल भुगतान सफल: उपभोक्ता संख्या {acct} के लिए ₹{amount} का भुगतान प्राप्त हुआ। धन्यवाद।",

    # Hard Negatives: Legitimate messages with security keywords
    "प्रिय ग्राहक, आपका {bank} केवाईसी सत्यापन सफलतापूर्वक पूरा हो चुका है। अपना पिन या पासवर्ड किसी से साझा न करें।",
    "सुरक्षा अलर्ट: यदि यह लेन-देन आपने नहीं किया है तो तुरंत 56767 पर एसएमएस भेजकर अपना कार्ड ब्लॉक करें।",
    "बिजली बिल भुगतान प्राप्त: आपके द्वारा ₹{amount} का भुगतान सफल रहा। रसीद संख्या: {ref}।",
    "बैंक चेतावनी: {bank} कभी भी फोन या एसएमएस पर आपके खाते का पासवर्ड या ओटीपी नहीं मांगता। सतर्क रहें।",
    "कैशबैक सूचना: आपके खाते में ₹{amount} का कैशबैक जमा कर दिया गया है। किसी सत्यापन की आवश्यकता नहीं है।",
    "खाता सुरक्षा: अनधिकृत लिंक या अनजान कॉल्स पर बैंक विवरण न दें। जनहित में जारी - {bank}।",
    
    # Personal Chats
    "नमस्ते, आप कैसे हैं? कल शाम को घर पर चाय पर जरूर आइएगा।",
    "हाँ भाई मैंने पैसे ट्रांसफर कर दिए हैं, एक बार चेक करके बता देना।",
    "आज शाम को बाजार से आते समय फल और सब्जियां लेते आना।",
    "परीक्षा का परिणाम आ गया है, सब अच्छे नंबरों से पास हो गए हैं।",
    "डॉक्टर साहब का अपॉइंटमेंट कल सुबह 10 बजे का तय हुआ है।",
    "ट्रेन सही समय पर चल रही है, मैं शाम 6 बजे तक स्टेशन पहुँच जाऊंगा।"
]

def make_random_phone():
    return f"{random.choice(['98', '99', '97', '96', '91', '88'])}{random.randint(10000000, 99999999)}"

def make_random_url():
    domains = ["bit.ly/update-now", "tinyurl.com/bank-kyc", "sbi-verification.xyz", "gov-electricity-bill.in",
               "paytm-cashback-reward.top", "power-bill-cut.online", "kyc-verify-portal.net", "kbc-lucky-winner.com"]
    return f"https://{random.choice(domains)}/{random.randint(100, 999)}"

def fill_template(tpl: str, is_hindi=False) -> str:
    bank = random.choice(BANKS)
    app = random.choice(APPS)
    board = random.choice(BOARDS)
    ecom = random.choice(ECOM)
    amount = f"{random.choice([199, 450, 999, 1499, 2500, 4800, 7500, 12000, 25000, 45000, 150000]):,}"
    bal = f"{random.randint(1500, 350000):,}"
    acct = str(random.randint(1000, 9999))
    otp = str(random.randint(100000, 999999))
    phone = make_random_phone()
    url = make_random_url()
    date = f"{random.randint(1, 28)}-10-2026"
    ref = str(random.randint(100000000000, 999999999999))
    merchant = random.choice(["Sharma Kirana Store", "Reliance Retail", "Indian Oil Pump", "Apollo Pharmacy", "Zomato Ltd"])
    service = random.choice(["NetBanking", "UPI Payment", "Card Access", "Govt Portal", "KYC Update"])
    location = random.choice(["MG Road ATM", "Civil Lines SBI ATM", "Airport Branch", "Connaught Place ATM"])
    item = random.choice(["Wireless Earbuds", "Smartphone Case", "Sports Shoes", "Running Watch", "Laptop Stand"])
    agent = random.choice(["Ramesh Kumar", "Suresh Sharma", "Rahul Verma", "Deepak Singh", "Amit Patel"])
    telecom = random.choice(["Jio", "Airtel", "Vi", "BSNL"])

    # add minor natural noise/typos occasionally to prevent rigid memorization
    text = tpl.format(
        bank=bank, app=app, board=board, ecom=ecom, amount=amount, bal=bal,
        acct=acct, otp=otp, phone=phone, url=url, date=date, ref=ref,
        merchant=merchant, service=service, location=location, item=item,
        agent=agent, telecom=telecom
    )
    return text

def generate_dataset(is_hindi: bool, total_rows=10000):
    scam_templates = HINDI_SCAM_TEMPLATES if is_hindi else HINGLISH_SCAM_TEMPLATES
    ham_templates = HINDI_HAM_TEMPLATES if is_hindi else HINGLISH_HAM_TEMPLATES
    lang_name = "Hindi" if is_hindi else "Hinglish"

    rows = []
    half = total_rows // 2

    # Scams (label=1)
    for i in range(half):
        tpl = random.choice(scam_templates)
        # determine category
        if "KYC" in tpl or "खाता" in tpl or "नेटबैंकिंग" in tpl or "YONO" in tpl or "suspend" in tpl or "block" in tpl:
            cat = "KYC_Scam"
        elif "बिजली" in tpl or "electricity" in tpl or "bill" in tpl or "connection" in tpl or "meter" in tpl:
            cat = "Electricity_Scam"
        elif "QR" in tpl or "cashback" in tpl or "कैशबैक" in tpl or "refund" in tpl or "रिफंड" in tpl or "इनाम" in tpl:
            cat = "UPI_Scam"
        elif "OTP" in tpl or "ओटीपी" in tpl or "पिन" in tpl:
            cat = "OTP_Scam"
        elif "KBC" in tpl or "loan" in tpl or "ऋण" in tpl or "कमाई" in tpl or "job" in tpl:
            cat = "Lottery_Job_Scam"
        else:
            cat = "Scam"

        text = fill_template(tpl, is_hindi=is_hindi)
        rows.append({
            "id": i + 1,
            "text": text,
            "language": lang_name,
            "category": cat,
            "label": 1,
            "source": "Enriched_Synthetic"
        })

    # Legitimate (label=0)
    for i in range(half):
        tpl = random.choice(ham_templates)
        if "OTP" in tpl or "ओटीपी" in tpl or "verification" in tpl:
            cat = "Legitimate_OTP"
        elif "credited" in tpl or "debited" in tpl or "जमा" in tpl or "निकाले" in tpl or "ATM" in tpl:
            cat = "Legitimate_Banking"
        elif "order" in tpl or "पार्सल" in tpl or "Delivered" in tpl or "डिलीवर" in tpl:
            cat = "Legitimate_Ecommerce"
        elif "recharge" in tpl or "रिचार्ज" in tpl or "data" in tpl or "डेटा" in tpl:
            cat = "Legitimate_Utility"
        else:
            cat = "Legitimate_Personal"

        text = fill_template(tpl, is_hindi=is_hindi)
        rows.append({
            "id": half + i + 1,
            "text": text,
            "language": lang_name,
            "category": cat,
            "label": 0,
            "source": "Enriched_Synthetic"
        })

    random.shuffle(rows)
    for idx, r in enumerate(rows):
        r["id"] = idx + 1
    return pd.DataFrame(rows)

print("Generating enriched Hindi dataset...")
df_hi = generate_dataset(is_hindi=True, total_rows=10000)
df_hi.to_csv(MESSAGES_DIR / "hindi_messages.csv", index=False, encoding="utf-8")
df_hi.to_csv(BASE_DIR / "hindi_messages (1).csv", index=False, encoding="utf-8")
print(f"Hindi dataset saved! Total rows: {len(df_hi)}, Unique texts: {df_hi['text'].nunique()}")

print("Generating enriched Hinglish dataset...")
df_hing = generate_dataset(is_hindi=False, total_rows=10000)
df_hing.to_csv(MESSAGES_DIR / "hinglish_messages.csv", index=False, encoding="utf-8")
df_hing.to_csv(BASE_DIR / "hinglish_messages.csv", index=False, encoding="utf-8")
print(f"Hinglish dataset saved! Total rows: {len(df_hing)}, Unique texts: {df_hing['text'].nunique()}")
