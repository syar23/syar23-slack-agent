import os, re, logging, requests
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "info").upper())
log = logging.getLogger(__name__)

app = App(token=os.environ["SLACK_BOT_TOKEN"])

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
}

EMAIL_REGEX = r"[\w\.-]+@[\w\.-]+\.\w+"


def fetch_entitlements(email: str):
    resp = requests.get(
        f"{SUPABASE_URL}/rest/v1/entitlements",
        headers=HEADERS,
        params={
            "user_email": f"eq.{email}",
            "select": "system_name,permission_level,granted_date",
        },
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


@app.command("/entitlements")
def handle(ack, respond, command):
    ack()

    text = command["text"].strip().lower()

    # 1. extract email
    email_match = re.search(EMAIL_REGEX, text)
    if not email_match:
        respond("I couldn't find an email. Example: /entitlements user@company.com system Jira")
        return

    email = email_match.group(0)

    # 2. extract system (optional but recommended)
    system_match = re.search(r"system\s+([a-z0-9_\- ]+)", text)
    if not system_match:
        respond("Please specify system. Example: /entitlements user@company.com system Jira")
        return

    system = system_match.group(1).strip().lower()

    log.info("Lookup email=%s system=%s user=%s", email, system, command["user_name"])

    try:
        rows = fetch_entitlements(email)
    except requests.RequestException as exc:
        log.error("Supabase error: %s", exc)
        respond("Error contacting database. Try again later.")
        return

    if not rows:
        respond(f"No entitlements found for {email}")
        return

    # 3. filter in Python (FIXES your issue)
    filtered = [
        r for r in rows
        if system in r["system_name"].lower()
    ]

    if not filtered:
        respond(f"No entitlements found for *{email}* in system *{system}*")
        return

    # 4. pick latest record
    latest = max(
        filtered,
        key=lambda x: x.get("granted_date") or "0000-00-00"
    )

    line = f"• *{latest['system_name']}* — {latest['permission_level']}"
    if latest.get("granted_date"):
        line += f" _(since {latest['granted_date']})_"

    respond({
        "response_type": "ephemeral",
        "text": f"*Access for {email} in {system}*\n{line}"
    })


if __name__ == "__main__":
    log.info("Starting Slack entitlements bot...")
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()