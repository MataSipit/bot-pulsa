# handlers/admin/_guards.py — Guard admin

from telegram import Update
from config import ADMIN_ID


async def admin_only(update: Update) -> bool:
    """Return True jika pengirim adalah admin. Kirim pesan penolakan jika bukan."""
    if update.effective_user.id == ADMIN_ID:
        return True
    await update.message.reply_text("⛔ Perintah ini hanya untuk admin.")
    return False
