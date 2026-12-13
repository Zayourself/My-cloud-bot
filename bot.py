import os
from google import genai
from playwright.sync_api import sync_playwright

# 1. Connect to your free Gemini API key
client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])

# 2. Example: Use a cloud virtual browser to check a page or automate a web task
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto("https://news.ycombinator.com")
    headlines = page.inner_text("body")[:3000]
    browser.close()

# 3. Ask Gemini to generate your social media post or summary
prompt = f"""
Based on these trending topics, write 1 engaging social media post (under 250 characters) with 2 hashtags:

{headlines}
"""

response = client.models.generate_content(
    model="gemini-2.5-flash-lite",
    contents=prompt,
)

print("=== GENERATED SOCIAL MEDIA POST ===")
print(response.text)
