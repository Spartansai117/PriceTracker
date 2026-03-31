# Price Tracker — Setup Guide

## What you need (all free)
- Anthropic API key (claude.ai → Settings → API)
- Gmail account + App Password
- Twilio account (free trial gives WhatsApp credits)
- Railway.app account (free tier, runs 24/7)

---

## Step 1 — Get your Anthropic API Key
1. Go to https://console.anthropic.com
2. Sign up / log in
3. Click "API Keys" → Create new key
4. Copy it into `items.json` under `anthropic_api_key`

---

## Step 2 — Set up Gmail App Password
(So the script can send email without your real password)

1. Go to your Google Account → Security
2. Enable 2-Step Verification (if not already)
3. Search "App passwords" → Create one → name it "Price Tracker"
4. Copy the 16-character password into `items.json` under `gmail_app_password`
   Example: `"gmail_app_password": "abcd efgh ijkl mnop"`

---

## Step 3 — Set up Twilio for WhatsApp
1. Go to https://www.twilio.com → Sign up free
2. Go to Console → Messaging → Try it out → WhatsApp
3. Follow instructions to join the sandbox:
   - Send "join <your-keyword>" to +1 415 523 8886 from YOUR WhatsApp number
4. Copy from Console:
   - Account SID → `twilio_account_sid`
   - Auth Token → `twilio_auth_token`
   - From number (usually +14155238886) → `twilio_whatsapp_from`
5. Your Indian number (with country code) → `notify_whatsapp`
   Example: `"+919876543210"`

---

## Step 4 — Add items to track
Edit `items.json` → add entries to the `items` array:

```json
{
  "name": "PS5 Spider-Man 2 Bundle",
  "url": "https://www.amazon.in/dp/XXXXXXXX",
  "target_price": 55000,
  "active": true,
  "alert_once": false
}
```

- `target_price` — alert fires when price drops TO or BELOW this (in INR)
- `alert_once: false` — keeps alerting every check until you manually deactivate
- `alert_once: true` — alerts once, then auto-deactivates (good to avoid spam)

---

## Step 5 — Deploy to Railway (runs 24/7, free)
Railway runs your script in the cloud even when your laptop is off.

1. Go to https://railway.app → Sign up with GitHub
2. Click "New Project" → "Deploy from GitHub repo"
   - Or use "Deploy from template" → Python
3. Upload your 3 files: `price_tracker.py`, `items.json`, `requirements.txt`
4. Set start command: `python price_tracker.py`
5. Click Deploy

That's it! Railway will keep it running forever.

---

## Optional — Run locally on your laptop (simpler, but only works when laptop is on)

1. Install Python from https://python.org
2. Open Terminal / Command Prompt in your project folder
3. Run:
   ```
   pip install -r requirements.txt
   python price_tracker.py
   ```
4. Keep the terminal open — it checks every 6 hours automatically

---

## Adjusting check frequency
In `items.json`, change `check_interval_hours`:
- `6` = checks 4 times a day (recommended)
- `1` = every hour (uses more API credits)
- `12` = twice a day

---

## Supported websites
Works with most product pages:
- Amazon India (amazon.in)
- PlayStation Store India
- Flipkart
- Croma
- Reliance Digital
- Most other retailer product pages

---

## Troubleshooting
- Check `price_log.txt` for all activity and errors
- If WhatsApp stops working, re-join the Twilio sandbox (they expire after 72hrs of inactivity on free tier)
- If price shows null, the product page may need a login — try a different retailer link for the same product
