
import sys
sys.path.insert(0, '/app')
import httpx
import os

host = os.getenv("AVMOO_HOST", "avmoo.shop")
url = f"https://{host}/cn/search/桃永さりな"
print(f"Testing: {url}")

try:
    r = httpx.get(url, timeout=30, follow_redirects=True, verify=False, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    })
    print(f"Status: {r.status_code}")
    print(f"Length: {len(r.text)}")
    print(f"Preview: {r.text[:500]}")
except Exception as e:
    print(f"Error: {e}")
