import json
import os
import re
import time
import smtplib
import schedule
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

CONFIG_FILE = "items.json"
LOG_FILE = "price_log.txt"


def load_config():
    if not os.path.exists(CONFIG_FILE):
        print("ERROR: items.json not found. Please create it using the template.")
        exit(1)
    with open(CONFIG_FILE) as f:
        return json.load(f)


def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def log(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def get_price(url, product_name, api_key):
    """Use Claude API with web search to extract the current price from any product URL."""
    try:
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01"
            },
            json={
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 500,
                "system": (
                    "You are a price extraction assistant. When given a product URL, "
                    "visit the page and find the current listed price. "
                    "Respond with ONLY a valid JSON object — no explanation, no markdown, no backticks. "
                    "Format: {\"price\": 49999.00, \"currency\": \"INR\", \"available\": true, \"name\": \"Exact product name\"} "
                    "If price cannot be found or item is out of stock: {\"price\": null, \"available\": false, \"name\": \"unknown\"}"
                ),
                "tools": [{"type": "web_search_20250305", "name": "web_search"}],
                "messages": [{
                    "role": "user",
                    "content": f"Find the current price of this product:\nURL: {url}\nProduct hint: {product_name}"
                }]
            },
            timeout=45
        )

        if response.status_code != 200:
            log(f"API error {response.status_code}: {response.text[:200]}")
            return None

        data = response.json()
        text_blocks = [b["text"] for b in data.get("content", []) if b.get("type") == "text"]
        full_text = " ".join(text_blocks).strip()

        # Extract JSON from response
        match = re.search(r'\{.*?\}', full_text, re.DOTALL)
        if match:
            return json.loads(match.group())
        return None

    except Exception as e:
        log(f"Error fetching price for '{product_name}': {e}")
        return None


def send_email(settings, subject, body):
    try:
        msg = MIMEMultipart()
        msg['From'] = settings['gmail_address']
        msg['To'] = settings['notify_email']
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(settings['gmail_address'], settings['gmail_app_password'])
            server.send_message(msg)
        log("Email alert sent.")
    except Exception as e:
        log(f"Email error: {e}")


def send_whatsapp(settings, message):
    try:
        from twilio.rest import Client
        client = Client(settings['twilio_account_sid'], settings['twilio_auth_token'])
        client.messages.create(
            from_=f"whatsapp:{settings['twilio_whatsapp_from']}",
            to=f"whatsapp:{settings['notify_whatsapp']}",
            body=message
        )
        log("WhatsApp alert sent.")
    except Exception as e:
        log(f"WhatsApp error: {e}")


def check_prices():
    config = load_config()
    settings = config.get("settings", {})
    items = config.get("items", [])
    api_key = settings.get("anthropic_api_key") or os.environ.get("ANTHROPIC_API_KEY", "")

    if not api_key:
        log("ERROR: No Anthropic API key found. Set it in items.json or as env variable ANTHROPIC_API_KEY.")
        return

    log(f"--- Checking {len(items)} tracked item(s) ---")

    for item in items:
        if not item.get("active", True):
            log(f"Skipping (inactive): {item['name']}")
            continue

        result = get_price(item["url"], item["name"], api_key)

        if not result or result.get("price") is None:
            log(f"Could not get price for: {item['name']}")
            item["last_checked"] = datetime.now().isoformat()
            continue

        current_price = float(result["price"])
        target_price = float(item["target_price"])
        product_name = result.get("name") or item["name"]

        log(f"{item['name']} | Current: ₹{current_price:,.0f} | Target: ₹{target_price:,.0f}")

        # Update tracking info
        item["last_price"] = current_price
        item["last_checked"] = datetime.now().isoformat()

        if current_price <= target_price:
            savings = target_price - current_price
            alert_msg = (
                f"PRICE ALERT: {product_name}\n"
                f"\nCurrent Price: Rs.{current_price:,.0f}"
                f"\nYour Target:   Rs.{target_price:,.0f}"
                f"\nYou Save:      Rs.{savings:,.0f}\n"
                f"\nBuy now: {item['url']}"
            )

            log(f"TARGET REACHED for: {item['name']}!")

            if settings.get("notify_email"):
                send_email(
                    settings,
                    subject=f"Price Drop! {item['name']} is now Rs.{current_price:,.0f}",
                    body=alert_msg
                )

            if settings.get("notify_whatsapp"):
                send_whatsapp(settings, alert_msg)

            # Optionally deactivate item after alert so you don't get spammed
            if item.get("alert_once", True):
                item["active"] = False
                log(f"Item deactivated after alert (alert_once=true): {item['name']}")

    save_config(config)
    log("--- Check complete ---\n")


def main():
    config = load_config()
    interval_hours = config.get("settings", {}).get("check_interval_hours", 6)

    log("=" * 50)
    log("Price Tracker Started")
    log(f"Checking prices every {interval_hours} hour(s)")
    log("=" * 50)

    # Run once immediately on startup
    check_prices()

    # Schedule recurring checks
    schedule.every(interval_hours).hours.do(check_prices)

    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    main()
