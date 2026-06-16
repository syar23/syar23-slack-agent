import csv
import io
import os
import logging
from datetime import date

import paramiko
import requests

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "info").upper())
log = logging.getLogger(__name__)

SFTP_HOST   = os.environ["SFTP_HOST"]
SFTP_USER   = os.environ["SFTP_USER"]
SFTP_PASS   = os.environ["SFTP_PASS"]
SFTP_PATH   = f"/entitlements.csv"

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]


def fetch_csv_from_sftp() -> list[dict]:
    log.info("Connecting to SFTP %s ...", SFTP_HOST)
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(
    SFTP_HOST,
    username=SFTP_USER,
    password=SFTP_PASS,
    look_for_keys=False,
    allow_agent=False
)
    
    sftp = ssh.open_sftp()
    buf  = io.BytesIO()
    log.info("Downloading %s ...", SFTP_PATH)
    sftp.getfo(SFTP_PATH, buf)
    sftp.close()
    ssh.close()

    buf.seek(0)
    rows = list(csv.DictReader(io.TextIOWrapper(buf, encoding="utf-8")))
    log.info("Downloaded %d rows", len(rows))
    return rows


def upsert_rows(rows: list[dict]) -> None:
    payload = []
    for r in rows:
        email = r.get("user_email", "").strip().lower()
        system = r.get("system", "").strip()
        level  = r.get("permission_level", "").strip()

        if not email or not system or not level:
            log.warning("Skipping incomplete row: %s", r)
            continue

        payload.append({
            "user_email":       email,
            "system_name":      system,
            "permission_level": level,
            "granted_date":     r.get("granted_date", "").strip() or None,
            "updated_at":       "now()",
        })

    if not payload:
        log.warning("No valid rows to upsert — check your CSV columns")
        return

    log.info("Upserting %d rows into Supabase ...", len(payload))
    resp = requests.post(
        f"{SUPABASE_URL}/rest/v1/entitlements",
        headers={
            "apikey":        SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "Content-Type":  "application/json",
            "Prefer":        "resolution=merge-duplicates",
        },
        json=payload,
        timeout=30,
    )
    resp.raise_for_status()
    log.info("Done — HTTP %s", resp.status_code)


if __name__ == "__main__":
    rows = fetch_csv_from_sftp()
    upsert_rows(rows)
