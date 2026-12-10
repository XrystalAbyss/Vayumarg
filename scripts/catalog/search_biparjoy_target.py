import os
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN_URL = "https://mosdac.gov.in/download_api/gettoken"
SEARCH_URL = "https://mosdac.gov.in/download_api/search"

user = os.getenv("MOSDAC_USERNAME")
pwd = os.getenv("MOSDAC_PASSWORD")

resp = requests.post(TOKEN_URL, json={"username": user, "password": pwd}, timeout=25)
token = resp.json().get("token")
print("Token acquired:", bool(token))

headers = {"Authorization": f"Bearer {token}"}
payload = {
    "satellite": "3R",
    "sensor": "IMG",
    "product": "3RIMG_L1B_STD",
    "start_date": "2023-06-13",
    "end_date": "2023-06-13",
}
resp = requests.post(SEARCH_URL, json=payload, headers=headers, timeout=30)
print("Search status:", resp.status_code)
results = resp.json().get("results", [])
print(f"Total results for 2023-06-13: {len(results)}")

candidates = [r for r in results if "13JUN2023" in r.get("filename", "")]
candidates.sort(key=lambda x: x.get("filename", ""))

for c in candidates:
    fn = c.get("filename", "")
    if any(h in fn for h in ["0158", "0215", "0245", "0258", "0300", "0315", "0345", "0558"]):
        print(f"Candidate: gId={c.get('gId')}, File={fn}, Size={c.get('size')}, Time={c.get('time')}")
