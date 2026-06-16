import os
import re
import requests
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

app = App(token=os.environ["SLACK_BOT_TOKEN"])

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]

EMAIL_REGEX = r"[\w\.-]+@[\w\.-]+\.\w+"

@app.command("/entitlements")
def handle(ack, respond, command):
    ack()

    text = command["text"].lower()

    email_match = re.search(EMAIL_REGEX, text)
    if not email_match:
        respond("Please provide an email.")
        return

    email = email_match.group(0)

    system_match = re.search(r"system\s+([a-z0-9_\- ]+)", text)
    system = system_match.group(1).strip() if system_match else None

    params = {
        "user_email": f"eq.{email}",
        "select": "system_name,permission_level,granted_date",
    }

    if system:
        params["system_name"] = f"ilike.*{system}*"

    resp = requests.get(
        f"{SUPABASE_URL}/rest/v1/entitlements",
        headers={
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
        },
        params=params,
    )

    data = resp.json()

    if not data:
        respond(f"No entitlements found for {email}")
        return

    lines = [f"*Access entitlements for {email}*"]
    for e in data:
        line = f"• {e['system_name']} — {e['permission_level']}"
        lines.append(line)

    respond("\n".join(lines))


if __name__ == "__main__":
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()