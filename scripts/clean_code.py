import re

with open("D:/sakshi/bhasharag/services/vector_db.py", "r", encoding="utf-8") as f:
    code = f.read()

# Replace INDIC_TECHNICAL_EXPANSIONS with clean phonetic mappings
start_marker = "INDIC_TECHNICAL_EXPANSIONS = {"
end_marker = "def normalize_indic_digits"

start_idx = code.find(start_marker)
end_idx = code.find(end_marker)

clean_expansions = """INDIC_TECHNICAL_EXPANSIONS = {
    # Password & Hashing (Phonetic cross-script transliteration)
    "पासवर्ड": ["password"], "पासवर्डा": ["password"], "পাসওয়ার্ড": ["password"], "પાસવર્ડ": ["password"], "ਪਾਸਵਰਡ": ["password"], "ಪಾಸ್‌ವರ್ಡ್": ["password"], "పాస్‌వర్డ్": ["password"], "பாஸ்வேர்ட்": ["password"],
    "हॅशिंग": ["hashing", "hash"], "हैशिंग": ["hashing", "hash"], "হ্যাশিং": ["hashing", "hash"], "હૅશિંગ": ["hashing", "hash"], "ਹਿਸ਼ਿੰਗ": ["hashing", "hash"],
    "अल्गोरिदम": ["algorithm"], "अल्गोरिथ्म": ["algorithm"], "অ্যালগরিদম": ["algorithm"], "અલ્ગોરિધમ": ["algorithm"], "ਐਲਗੋਰਿਦਮ": ["algorithm"], "ಅಲ್ಗಾರಿದಮ್": ["algorithm"], "అల్గోరిథం": ["algorithm"],
    # Server / Process / Restart
    "सर्वर": ["server"], "સર્વર": ["server"], "সার্ভার": ["server"], "ਸਰਵਰ": ["server"], "సర్వర్": ["server"], "సర్వర్": ["server"], "ಸರ್ವರ್": ["server"],
    "रीस्टार्ट": ["restart"], "રીસ્ટાર્ટ": ["restart"], "রিস্টার্ট": ["restart"], "ਰੀਸਟਾਰਟ": ["restart"],
    # Storage / Collections / Database
    "स्टोरेज": ["storage"], "સ્ટોરેજ": ["storage"], "স্টোরেজ": ["storage"], "ਸਟੋਰੇਜ": ["storage"],
    "डेटाबेस": ["database"], "ડેટાબેઝ": ["database"], "ডাটাবেস": ["database"],
    "कैश": ["cache"], "કેશ": ["cache"], "ক্যাশ": ["cache"], "ਕੈਸ਼": ["cache"], "கேச்": ["cache"],
    # Entities
    "लाइक्स": ["likes", "like"], "लाईक्स": ["likes", "like"], "લાઇક્સ": ["likes", "like"], "লাইক": ["likes", "like"], "ਲਾਈਕ": ["likes", "like"],
    "पोस्ट्स": ["posts", "post"], "પોસ્ટ્સ": ["posts", "post"], "পোস্ট": ["posts", "post"], "ਪੋਸਟ": ["posts", "post"],
    "स्टोरीज": ["stories", "story"], "સ્ટોરીઝ": ["stories", "story"], "স্টোরিজ": ["stories", "story"], "ਸਟੋਰੀਜ਼": ["stories", "story"], "స్టోరీస్": ["stories", "story"],
    "यूजर्स": ["users", "user"], "वापरकर्त्या": ["users", "user"], "ব্যবহারকারী": ["users", "user"], "વપરાશકર્તા": ["users", "user"],
    # Actions & Concepts
    "ऑप्टिमिस्टिक": ["optimistic"], "ઓપ્ટિમિસ્ટિક": ["optimistic"],
    "रोलबैक": ["rollback"], "રોલબેક": ["rollback"], "রোলব্যাক": ["rollback"],
    "অনুবাদ": ["translation", "translate"], "અનુવાદ": ["translation", "translate"], "अनुवाद": ["translation", "translate"],
    "लिप्यंतरण": ["transliteration"], "लिप्यन्तरण": ["transliteration"], "অনুলিপি": ["transliteration"],
}


def _stem(word: str) -> str:
    \"\"\"Generic suffix stripping to match inflected word forms without hardcoding.\"\"\"
    w = word.lower()
    for suf in ("ing", "tions", "tion", "ies", "es", "ed", "ment", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[:-len(suf)]
    return w

"""

new_code = code[:start_idx] + clean_expansions + code[end_idx:]

with open("D:/sakshi/bhasharag/services/vector_db.py", "w", encoding="utf-8") as f:
    f.write(new_code)

print("services/vector_db.py updated successfully!")

# Now update services/rag_pipeline.py to remove hardcoded answer references from prompt
with open("D:/sakshi/bhasharag/services/rag_pipeline.py", "r", encoding="utf-8") as f:
    rag_code = f.read()

target_rules = '''            "FACTUAL RIGOR & REASONING RULES:\\n"
            "1. When multiple items or options are asked (e.g. (a), (b), (c)...), systematically analyze EACH item individually against the document.\\n"
            "2. Distinguish translation from transliteration: phonetic rendering (e.g. 'NoSQL' -> 'नोएसक्यूएल') is TRANSLITERATION (लिप्यंतरण), NOT semantic translation.\\n"
            "3. Distinguish architectural layers: client-side (browser, localStorage) vs server-side Flask (in-memory dicts like redis_mock_store, JSON files like TinyDB).\\n"
            "4. For authentication questions, cite the exact password hashing algorithm (Werkzeug PBKDF2-SHA256) stated in the document.\\n"
            "5. Provider independence: The 'requests' library is an HTTP client; using 'requests' to call an external API endpoint is provider-agnostic and does NOT contradict provider independence.\\n"
            "6. Answer every part of multi-part questions: if asked both for a comparison AND which algorithm is used, ensure the exact algorithm (e.g. Werkzeug PBKDF2-SHA256) is explicitly and clearly stated.\\n\\n"'''

generic_rules = '''            "FACTUAL RIGOR & REASONING RULES:\\n"
            "1. When multiple items or options are asked (e.g. (a), (b), (c)...), systematically analyze EACH item individually against the document context.\\n"
            "2. Distinguish phonetic transliteration (script adaptation of loanwords or names) from semantic translation.\\n"
            "3. Distinguish architectural layers described in the document (e.g. client/browser vs. server runtime vs. disk/database persistence).\\n"
            "4. When technical algorithms, protocols, or data structures are mentioned in the context, cite their specific documented names and identifiers.\\n"
            "5. Analyze whether components are described as complementary or integrated before assuming or stating contradictions.\\n"
            "6. Answer every part of multi-part questions thoroughly using the provided context.\\n\\n"'''

if target_rules in rag_code:
    rag_code = rag_code.replace(target_rules, generic_rules)
    with open("D:/sakshi/bhasharag/services/rag_pipeline.py", "w", encoding="utf-8") as f:
        f.write(rag_code)
    print("services/rag_pipeline.py updated successfully!")
else:
    print("Target rules not found directly in rag_pipeline.py, checking regex replacement...")
    # fallback regex
    rag_code = re.sub(
        r'FACTUAL RIGOR & REASONING RULES:\\n".*?QUALITY REQUIREMENTS:',
        generic_rules + '            "QUALITY REQUIREMENTS:',
        rag_code,
        flags=re.DOTALL
    )
    with open("D:/sakshi/bhasharag/services/rag_pipeline.py", "w", encoding="utf-8") as f:
        f.write(rag_code)
    print("services/rag_pipeline.py regex-updated successfully!")
