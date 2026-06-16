.PHONY: help setup install run-bot test-ingest deploy logs secrets open

# Load .env if it exists
ifneq (,$(wildcard .env))
  include .env
  export
endif

help:
	@echo ""
	@echo "  make setup        First-time setup (venv + fly + git)"
	@echo "  make install      Install/update Python dependencies"
	@echo "  make run-bot      Run Slack bot locally (hot-reloads on file save)"
	@echo "  make test-ingest  Run the SFTP ingestion once right now"
	@echo "  make deploy       Build + deploy to Fly.io"
	@echo "  make logs         Tail live logs from Fly.io"
	@echo "  make secrets      Re-push all secrets from .env to Fly.io"
	@echo "  make open         Open your Fly.io app dashboard"
	@echo "  make gen-tokens   Generate two secure API tokens and print them"
	@echo ""

setup:
	@bash setup.sh

install:
	@source .venv/bin/activate && pip install -r requirements.txt

run-bot:
	@echo "Starting Slack bot locally — press Ctrl+C to stop"
	@source .venv/bin/activate && python slack_bot.py

test-ingest:
	@echo "Running ingestion now..."
	@source .venv/bin/activate && python ingest.py

deploy:
	@fly deploy

logs:
	@fly logs --tail

secrets:
	@fly secrets set \
		SLACK_BOT_TOKEN="$(SLACK_BOT_TOKEN)" \
		SLACK_APP_TOKEN="$(SLACK_APP_TOKEN)" \
		SUPABASE_URL="$(SUPABASE_URL)" \
		SUPABASE_SERVICE_KEY="$(SUPABASE_SERVICE_KEY)"
	@echo "Secrets updated on Fly.io"

open:
	@fly dashboard

gen-tokens:
	@echo "Slack bot token:     $$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
	@echo "Confluence token:    $$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
