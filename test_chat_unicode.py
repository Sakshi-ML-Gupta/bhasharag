import requests

url = "http://127.0.0.1:8000/api/v1/chat"

query = "महाराष्ट्र हे भारताच्या पश्चिम भागात वसलेले एक राज्य आहे."

response = requests.post(
    url,
    data={"query": query},
    timeout=120
)

print("HTTP Status:", response.status_code)
print("Response:")
print(response.text)
