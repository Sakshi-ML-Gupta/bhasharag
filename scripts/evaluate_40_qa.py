import fitz
import re

pdf_path = "D:/sakshi/bhasharag/Social Media Project Report-1 copy.pdf"
doc = fitz.open(pdf_path)

print(f"Total pages: {len(doc)}")

# Verify specific sections and queries:
pages_text = {}
for i, page in enumerate(doc):
    pages_text[i + 1] = page.get_text()

# 1. Rural Maharashtra, Tamil Nadu, West Bengal
p1 = pages_text[1]
print("P1 contains Maharashtra:", "Maharashtra" in p1)
print("P1 contains Tamil Nadu:", "Tamil Nadu" in p1)
print("P1 contains West Bengal:", "West Bengal" in p1)

# 2. Section 13.5 Optimistic updates
p34 = pages_text[34]
print("P34 contains 13.5:", "13.5" in p34)
print("P34 contains Optimistic:", "Optimistic" in p34)
print("P34 contains Prepare:", "Prepare" in p34)

# 3. Section 12.5 Recommended indexes
p33 = pages_text[33]
print("P33 contains 12.5:", "12.5" in p33)
print("P33 contains Recommendations for Scale:", "Recommendations for Scale" in p33)

# 4. Section 6.5 vs 11.1
p12 = pages_text[12]
p32 = pages_text[32]
print("P12 contains 86400:", "86400" in p12)
print("P32 contains 86400:", "86400" in p32)

# 5. Section 8.8
p23 = pages_text[23]
print("P23 contains 8.8:", "8.8" in p23)
print("P23 contains ig_user:", "ig_user" in p23)

# 6. Section 4.6 comparison table
p6 = pages_text[6]
print("P6 contains 4.6:", "4.6" in p6)
print("P6 contains Comparison Table:", "Comparison Table" in p6)
