# =============================================================
# config.py — Konfigurasi Global Bot Pulsa
# =============================================================

import os
from dotenv import load_dotenv

load_dotenv()

# ── Telegram ──────────────────────────────────────────────────
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
ADMIN_ID:  int = int(os.getenv("ADMIN_ID", "0"))

# ── VIPayment API ─────────────────────────────────────────────
VIP_API_ID:  str = os.getenv("VIP_API_ID",  "")
VIP_API_KEY: str = os.getenv("VIP_API_KEY", "")
VIP_API_URL: str = os.getenv("VIP_API_URL", "https://vip-reseller.co.id/api/prepaid")

# ── Database ──────────────────────────────────────────────────
DATABASE_PATH: str = os.getenv("DATABASE_PATH", "bot_pulsa.db")

# ── Bisnis ────────────────────────────────────────────────────
MARGIN_ADMIN:   int = int(os.getenv("MARGIN_ADMIN",   "500"))
RIWAYAT_LIMIT:  int = int(os.getenv("RIWAYAT_LIMIT",  "10"))