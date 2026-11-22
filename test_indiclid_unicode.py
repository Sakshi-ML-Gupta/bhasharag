
# Multilingual document-grounded RAG evaluation for the Social Media Project Report.
# Run: python .\test_social_media_report_rag.py
# Requires: pip install requests

import csv
import json
import time
from datetime import datetime
from pathlib import Path
import requests

API_URL = "http://127.0.0.1:8000/api/v1/chat"
DOCUMENT_ID = "52ffba45-6450-4268-addb-bda4fb4a6a75"
LANGUAGE_MODE = "auto"
TIMEOUT = 180
PAUSE = 0.5
OUTPUT_DIR = Path(__file__).resolve().parent / "rag_test_results"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Original questions supplied by the user: 20 languages, 2 questions each.
TEST_CASES = [
("EN-Q1","English","en",'''The report claims "no hardcoded dictionary" in Section 5.4, yet Section 4.4 shows a hardcoded dictionary and Section 8.7 shows a `translationCache`. Reconcile this apparent contradiction using evidence from at least three sections.'''),
("EN-Q2","English","en",'''In Section 11.1, the active stories query uses `< 86400` in the text but the code snippet appears to show a different comparison. What is the exact expiry rule stated in Section 6.5, and does the query in Section 11.1 match it? Explain any discrepancy.'''),

("HI-Q1","Hindi","hi",'''रिपोर्ट के किस अनुभाग में "मेरे नोएसक्यूएल प्रोफाइल ग्रिड में आपका स्वागत है!" अनुवाद दिखाया गया है, और "NoSQL" शब्द का हिन्दी में अनुवाद किया गया है या लिप्यंतरण? अनुभाग 8.7 और 15.4 का संदर्भ दें।'''),
("HI-Q2","Hindi","hi",'''यदि कोई उपयोगकर्ता हिन्दी चुनता है, पृष्ठ का अनुवाद करता है, फिर तमिल पर स्विच करता है — क्या क्लाइंट-साइड `translationCache` अमान्य हो जाता है? अनुभाग 8.7 और 12.3 के आधार पर स्पष्ट करें।'''),

("MR-Q1","Marathi","mr",'''अहवालात "ग्रामीण महाराष्ट्र" मधील वापरकर्त्याचा उल्लेख कोणत्या विभागात आहे, आणि मराठी भाषिक वापरकर्त्यासाठी नेमकी कोणती समस्या मांडली आहे?'''),
("MR-Q2","Marathi","mr",'''टिनीDB मध्ये `_id` फील्ड `secrets.token_hex(12)` ने तयार होते. १ दशलक्ष वापरकर्त्यांनंतर टक्कर होण्याची संभाव्यता जन्मदिवस बाउंड वापरून काढा आणि अहवालातील "astronomically unlikely" दावा योग्य आहे का ते सांगा.'''),

("BN-Q1","Bengali","bn",'''প্রতিবেদনে "পশ্চিমবঙ্গের গ্রামীণ ব্যবহারকারী" কে কোন বিভাগে উল্লেখ করা হয়েছে, এবং বাংলা ভাষাভাষী ব্যবহারকারীর জন্য কী সমস্যা বর্ণনা করা হয়েছে?'''),
("BN-Q2","Bengali","bn",'''সেশন `localStorage`-এ `ig_user` কী-এর অধীনে সংরক্ষিত। রিফ্রেশের পরে কোন কোন ক্ষেত্র টিকে থাকে এবং কোনটি হারিয়ে যায়? বিভাগ ৮.৮ এবং ১৬.১ উল্লেখ করুন।'''),

("AS-Q1","Assamese","as",'''প্ৰতিবেদনত ড্ৰপডাউন তালিকাত অসমীয়া ভাষা আছে নেকি? যদি থাকে, তেন্তে PDF-ত অসমীয়াৰ কোনো নমুনা অনুবাদ দেখুওৱা হৈছে নেকি?'''),
("AS-Q2","Assamese","as",'''অনুচ্ছেদ ১৭-ত AI4Bharat IndicTrans2 ৰ সুপাৰিশ কৰা হৈছে। এইটো অসমীয়াৰ দৰে কম-সম্পদ ভাষাৰ বাবে কিয় উপযোগী হ'ব পাৰে? কাৰণ দৰ্শাওক।'''),

("GU-Q1","Gujarati","gu",'''રિપોર્ટની કઈ કલમમાં "ગુજરાતી" ભાષાનો ઉલ્લેખ છે? ડ્રોપડાઉન યાદી સિવાય PDF ટેક્સ્ટમાં ગુજરાતી ક્યાં દેખાય છે?'''),
("GU-Q2","Gujarati","gu",'''જો ફ્લાસ્ક સર્વર રીસ્ટાર્ટ થાય, તો નીચેનામાંથી કયું ખોવાય છે: (a) વપરાશકર્તા ખાતાં, (b) પોસ્ટ્સ, (c) લાઇક્સ, (d) સ્ટોરીઝ, (e) અનુવાદ કેશ? દરેકને સ્ટોરેજ લેયર સાથે ન્યાયી ઠેરવો.'''),

("PA-Q1","Punjabi","pa",'''ਰਿਪੋਰਟ ਦੇ ਕਿਸ ਹਿੱਸੇ ਵਿੱਚ ਪੰਜਾਬੀ ਭਾਸ਼ਾ ਦਾ ਜ਼ਿਕਰ ਹੈ? ਕੀ PDF ਵਿੱਚ ਪੰਜਾਬੀ ਦਾ ਕੋਈ ਨਮੂਨਾ ਅਨੁਵਾਦ ਦਿਖਾਇਆ ਗਿਆ ਹੈ?'''),
("PA-Q2","Punjabi","pa",'''"ਪੂਰੀ ਕਵਰੇਜ" ਦਾ ਦਾਅਵਾ (ਭਾਗ ੫.੪) ਅਤੇ "ਸਰਵਰ 'ਤੇ ਪ੍ਰਤੀ-ਪੋਸਟ ਅਨੁਵਾਦ ਸਟੋਰ ਨਹੀਂ" (ਭਾਗ ੩.੩) ਇੱਕ ਦੂਜੇ ਨਾਲ ਕਿਵੇਂ ਮੇਲ ਖਾਂਦੇ ਹਨ? ਸਪੱਸ਼ਟ ਕਰੋ.'''),

("OR-Q1","Odia","or",'''ରିପୋର୍ଟରେ ଓଡ଼ିଆ ଭାଷା କେଉଁ ଅଂଶରେ ଉଲ୍ଲେଖ ଅଛି? ଡ୍ରପଡାଉନ୍ ତାଲିକା ବ୍ୟତୀତ PDF ରେ ଓଡ଼ିଆ କେଉଁଠି ଦେଖାଯାଏ?'''),
("OR-Q2","Odia","or",'''ଧାରା ୧୩.୨ ରେ `delete_user` ଦୁଇଟି କ୍ରମିକ କାର୍ଯ୍ୟ ଭାବରେ ବର୍ଣ୍ଣନା କରାଯାଇଛି। ଦ୍ୱିତୀୟ କାର୍ଯ୍ୟ ବିଫଳ ହେଲେ କଣ ହେବ? ସିଷ୍ଟମ ଏବେ ମଧ୍ୟ ସୁସଙ୍ଗତ ଅଟେ କି?'''),

("TA-Q1","Tamil","ta",'''அறிக்கையின் எந்தப் பகுதியில் "தமிழ்நாடு" மற்றும் "தமிழ்" பற்றிய குறிப்பு உள்ளது, மேலும் தமிழ் பேசும் பயனருக்கு என்ன பிரச்சினை விவரிக்கப்பட்டுள்ளது?'''),
("TA-Q2","Tamil","ta",'''பிரிவு 8.7 இல் காட்டப்பட்டுள்ள தமிழ் மொழிபெயர்ப்பு உதாரணம் — "முழு அடுக்கு மேம்பாட்டை அனுபவிக்கிறேன்!" — இது "Enjoying full-stack development!" இன் சரியான தமிழ் மொழிபெயர்ப்பா? விளக்கவும்.'''),

("TE-Q1","Telugu","te",'''నివేదికలో తెలుగు భాష ఎక్కడ ప్రస్తావించబడింది? డ్రాప్‌డౌన్ జాబితా తప్ప PDF టెక్స్ట్‌లో తెలుగు కనిపిస్తుందా?'''),
("TE-Q2","Telugu","te",'''సెక్షన్ 11.1 లోని యాక్టివ్ స్టోరీస్ క్వెరీలో `< 86400` మరియు సెక్షన్ 6.5 లోని నియమం మధ్య సంబంధం ఏమిటి? రెండూ ఒకటేనా? వివరించండి.'''),

("KN-Q1","Kannada","kn",'''ವರದಿಯ ಭಾಷಾ ಡ್ರಾಪ್‌ಡೌನ್‌ನಲ್ಲಿ ಕನ್ನಡವಿದೆ. PDF ಪಠ್ಯದಲ್ಲಿ ಕನ್ನಡದ ಬಗ್ಗೆ ಏನಾದರೂ ಮಾಹಿತಿ ಇದೆಯೇ? ಯಾವ ವಿಭಾಗದಲ್ಲಿ?'''),
("KN-Q2","Kannada","kn",'''ವಿಭಾಗ 4.6 ರ ತುಲನಾ ಕೋಷ್ಟಕದಲ್ಲಿ "Proposed system" ಸಾಲಿನಲ್ಲಿ ಯಾವ ಕಾಲಂಗಳಿಗೆ "Yes" ಎಂದು ಗುರುತಿಸಲಾಗಿದೆ? ಪಟ್ಟಿ ಮಾಡಿ.'''),

("ML-Q1","Malayalam","ml",'''റിപ്പോർട്ടിൽ മലയാളം ഭാഷ എവിടെ പരാമർശിക്കപ്പെട്ടിരിക്കുന്നു? ഡ്രോപ്പ്ഡൗൺ ലിസ്റ്റ് ഒഴികെ PDF ടെക്സ്റ്റിൽ മലയാളം കാണാമോ?'''),
("ML-Q2","Malayalam","ml",'''വിഭാഗം 6.7 പ്രകാരം ലൈക്കുകൾ TinyDB-യിൽ സൂക്ഷിക്കുന്നില്ല. എന്തുകൊണ്ട്? O(1) ടോഗിൾ എന്നതിന്റെ അർത്ഥം വിശദീകരിക്കുക.'''),

("UR-Q1","Urdu","ur",'''رپورٹ کے کس حصے میں اردو زبان کا ذکر ہے؟ کیا PDF میں اردو کا کوئی نمونہ ترجمہ دکھایا گیا ہے؟'''),
("UR-Q2","Urdu","ur",'''اردو اور کشمیری دونوں دائیں سے بائیں (RTL) رسم الخط استعمال کرتی ہیں۔ کیا رپورٹ RTL رینڈرنگ کو حل کرتی ہے؟ اگر نہیں، تو اس سے کیا محدودیت ظاہر ہوتی ہے؟'''),

("NE-Q1","Nepali","ne",'''प्रतिवेदनमा नेपाली भाषा कुन खण्डमा उल्लेख गरिएको छ? ड्रपडाउन सूची बाहेक PDF पाठमा नेपाली कहाँ देखिन्छ?'''),
("NE-Q2","Nepali","ne",'''धारा १२.५ मा स्केलको लागि सिफारिस गरिएका इन्डेक्सहरूको सूची दिनुहोस् र प्रत्येकको कारण लेख्नुहोस्.'''),

("SA-Q1","Sanskrit","sa",'''रिपोर्टे संस्कृतभाषायाः उल्लेखः कस्मिन् भागे अस्ति? ड्रॉपडाउन-सूचीम् अतिरिच्य PDF-पाठे संस्कृतं कुत्र दृश्यते?'''),
("SA-Q2","Sanskrit","sa",''' "मम स्वच्छ NoSQL प्रोफाइल ग्रिड् मध्ये स्वागतम्!" इति वाक्यस्य हिन्दी-अनुवादः रिपोर्टे कुत्र दर्शितः? "NoSQL" इति पदं अनुवादितम् उत लिप्यन्तरितम्?'''),

("MAI-Q1","Maithili","mai",'''रिपोर्टमे मैथिली भाषाक उल्लेख कोन भागमे अछि? ड्रॉपडाउन सूची छोड़ि PDF पाठमे मैथिली कतय देखाइत अछि?'''),
("MAI-Q2","Maithili","mai",'''अनुच्छेद १६.१ मे "इन-मेमोरी लाइक्स" कें पहिल सीमा कहल गेल अछि? एकर समाधान अनुच्छेद १७ मे की अछि?'''),

("BRX-Q1","Bodo","brx",'''रिपोर्टआव बड़ो भाषानि उल्लेख बबे बागाय दं? ड्रপডাউন লিস্টনি সিগাংনো PDF টেক্সটআव বड़ো বबে दं?'''),
("BRX-Q2","Bodo","brx",'''सेक्शन ৩.৩ আव "Non-Objectives" নি লিস্টআव মা মা দं? বड़ो ভাষানি থাখায় মা মা গोनাং?'''),

("DOI-Q1","Dogri","doi",'''रिपोर्ट च डोगरी भाशा दा जिक्र कुस हिस्से च ऐ? ड्रॉपडाउन लिस्ट तों इलावा PDF टेक्स्ट च डोगरी कुस्सै दिक्खदी ऐ?'''),
("DOI-Q2","Dogri","doi",'''सेक्शन १३.५ च "Optimistic Updates" दे चार कदम दस्सो। जेड़ा रोलबैक आपूं खुद फेल हो जाए तां की होग?'''),

("GOM-Q1","Konkani","gom",'''रिपोर्टांत कोंकणी भाशेचो उल्लेख खंय आसा? ड्रॉपडाउन वळेरी सोडून PDF टेक्स्टांत कोंकणी खंय दिसता?'''),
("GOM-Q2","Konkani","gom",'''सेक्शन १०.३ आनी १०.४ मदीं साइनअप आनी लॉगिन रूटांतलो फरक सांगा। पासवर्ड हॅशिंग खातीर खंयचो अल्गोरिदम वापरलो?'''),

("KS-Q1","Kashmiri","ks",'''رپورٹس منز کٲشُر زبانہ ہُنٛد ذکر کُس حصہ منز چھُ؟ ڈراپ ڈاؤن لسٹس علاوہ PDF متن منز کٲشُر کُنہ چھُ لبنہ؟'''),
("KS-Q2","Kashmiri","ks",'''سیکشن 9.2 منز `requests` لائبریری چھِ استعمال گژھان۔ "provider-agnostic" دعویٰ تہٕ اَتھ درمیان تضاد چھُ؟ وضاحت کٔریو؟'''),
]


def extract_answer(data):
    if isinstance(data, str):
        return data.strip()
    if isinstance(data, dict):
        for key in ("answer", "response", "message", "content", "result", "output"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
            if isinstance(value, dict):
                nested = extract_answer(value)
                if nested:
                    return nested
        for key in ("data", "response_data"):
            if isinstance(data.get(key), dict):
                nested = extract_answer(data[key])
                if nested:
                    return nested
    return ""


def main():
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = OUTPUT_DIR / f"social_media_rag_results_{stamp}.json"
    csv_path = OUTPUT_DIR / f"social_media_rag_results_{stamp}.csv"
    results = []

    print(f"Starting {len(TEST_CASES)} tests (20 languages x 2 questions)")
    print(f"Document ID: {DOCUMENT_ID}")
    print(f"API: {API_URL}")

    for number, (qid, language, lang_code, query) in enumerate(TEST_CASES, 1):
        print(f"\n[{number}/{len(TEST_CASES)}] {qid} - {language}")
        row = {
            "question_id": qid, "language": language,
            "language_code": lang_code, "query": query,
            "document_id": DOCUMENT_ID, "http_status": None,
            "answer": "", "error": None, "raw_response": None,
        }
        try:
            response = requests.post(
                API_URL,
                data={
                    "query": query,
                    "lang": LANGUAGE_MODE,
                    "document_id": DOCUMENT_ID,
                },
                timeout=TIMEOUT,
            )
            row["http_status"] = response.status_code
            try:
                payload = response.json()
            except ValueError:
                payload = {"raw_text": response.text}
            row["raw_response"] = payload

            if response.ok:
                row["answer"] = extract_answer(payload) or json.dumps(
                    payload, ensure_ascii=False
                )
                print("HTTP:", response.status_code)
                print("Answer:", row["answer"])
            else:
                row["error"] = f"HTTP {response.status_code}"
                row["answer"] = extract_answer(payload)
                print("HTTP ERROR:", response.status_code, response.text[:1500])

        except requests.RequestException as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"
            print("REQUEST ERROR:", row["error"])

        results.append(row)

        # Persist after each question so completed tests survive interruption.
        json_path.write_text(
            json.dumps(results, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
            fields = [
                "question_id", "language", "language_code", "http_status",
                "error", "query", "answer", "document_id",
            ]
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows({k: item.get(k, "") for k in fields} for item in results)

        if number < len(TEST_CASES) and PAUSE:
            time.sleep(PAUSE)

    ok = sum(
        1 for x in results
        if x["http_status"] is not None
        and 200 <= x["http_status"] < 300
        and not x["error"]
    )
    print("\nRun complete.")
    print(f"Total: {len(results)} | HTTP successful: {ok} | Failed: {len(results)-ok}")
    print("JSON:", json_path)
    print("CSV :", csv_path)
    print("Note: HTTP success does not establish factual correctness or language quality.")


if __name__ == "__main__":
    main()
