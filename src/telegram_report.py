
import os
import requests


def send_report(message):
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    if not token or not chat_id:
        print("Telegram is not configured. Report skipped.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    try:
        response = requests.post(
            url,
            data={
                "chat_id": chat_id,
                "text": message
            },
            timeout=20
        )

        response.raise_for_status()

        print("Telegram report sent successfully.")
        return True

    except requests.RequestException as error:
        print(f"Telegram error: {error}")
        return False
