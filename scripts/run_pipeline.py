import os
import json
import datetime
import requests
from google import genai
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from playwright.sync_api import sync_playwright

# 1. Load environment variables from GitHub Actions
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
GDRIVE_SA_JSON = json.loads(os.environ["GDRIVE_SERVICE_ACCOUNT"])
GDRIVE_FOLDER_ID = os.environ["GDRIVE_FOLDER_ID"]
TASK_TOPIC = os.environ.get("TASK_TOPIC", "Default topic")
ACTION_TYPE = os.environ.get("ACTION_TYPE", "generate_video")

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")


def generate_prompt_with_gemini(topic: str) -> str:
    """Uses Google AI Studio free tier to generate a clean video prompt."""
    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=(
            f"Write a concise, vivid 1-paragraph visual prompt for an AI video "
            f"generator about: {topic}. Output only the prompt text."
        ),
    )
    return response.text.strip()


def run_browser_automation(prompt_text: str, output_path: str) -> str:
    """
    Runs headless Chromium via Playwright.
    NOTE: Many AI video sites (like arena.ai) require login sessions or have
    anti-bot checks that block fresh cloud runners. Replace the navigation/selectors
    below with your target site's flow, or save downloaded media to `output_path`.
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()

        # Example placeholder: navigate and capture screenshot/download
        page.goto("https://example.com", timeout=30000)
        page.wait_for_timeout(2000)

        # Save a proof-of-execution artifact (replace this with `download.save_as(output_path)`
        # once wired to an actual file download button)
        screenshot_path = output_path.replace(".mp4", ".png")
        page.screenshot(path=screenshot_path)
        browser.close()
        return screenshot_path


def upload_to_gdrive(file_path: str, folder_id: str) -> str:
    """Uploads a local file to Google Drive and returns its web view link."""
    creds = service_account.Credentials.from_service_account_info(
        GDRIVE_SA_JSON,
        scopes=["https://www.googleapis.com/auth/drive.file"],
    )
    service = build("drive", "v3", credentials=creds)

    file_metadata = {
        "name": os.path.basename(file_path),
        "parents": [folder_id],
    }
    media = MediaFileUpload(file_path, resumable=True)
    uploaded = (
        service.files()
        .create(body=file_metadata, media_body=media, fields="id, webViewLink")
        .execute()
    )
    return uploaded.get("webViewLink", f"File ID: {uploaded.get('id')}")


def notify_phone(message: str) -> None:
    """Sends a completion alert to your phone via Telegram Bot API."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("Telegram credentials not set; skipping notification.")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    requests.post(
        url,
        json={"chat_id": TELEGRAM_CHAT_ID, "text": message},
        timeout=15,
    )


def main():
    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S")
    os.makedirs("outputs", exist_ok=True)

    print(f"[1/4] Generating AI prompt for topic: {TASK_TOPIC}")
    refined_prompt = generate_prompt_with_gemini(TASK_TOPIC)
    print(f"Prompt generated: {refined_prompt}")

    print("[2/4] Running headless browser automation...")
    target_file = f"outputs/output_{timestamp}.mp4"
    actual_file = run_browser_automation(refined_prompt, target_file)

    print(f"[3/4] Uploading {actual_file} to Google Drive...")
    drive_link = upload_to_gdrive(actual_file, GDRIVE_FOLDER_ID)
    print(f"Uploaded successfully: {drive_link}")

    print("[4/4] Sending notification...")
    notify_phone(
        f"✅ Cloud job finished!\n"
        f"Topic: {TASK_TOPIC}\n"
        f"Prompt: {refined_prompt[:120]}...\n"
        f"Google Drive: {drive_link}"
    )


if __name__ == "__main__":
    main()
