# handlers/admin/broadcast.py — Broadcast ke Agen Aktif
# Command: /broadcast

from telegram import Update
from telegram.ext import ContextTypes

from database import get_semua_agen_aktif
from ._guards import admin_only


async def cmd_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/broadcast <pesan> — Kirim pesan ke semua agen aktif."""
    if not await admin_only(update):
        return

    if not context.args:
        await update.message.reply_text(
            "⚠️ Format salah.\n"
            "Gunakan: /broadcast <pesan>\n"
            "Contoh : /broadcast Harga produk Telkomsel naik mulai besok."
        )
        return

    pesan      = " ".join(context.args)
    agen_aktif = get_semua_agen_aktif()

    if not agen_aktif:
        await update.message.reply_text("📭 Tidak ada agen aktif.")
        return

    berhasil = gagal = 0
    for agen in agen_aktif:
        try:
            await context.bot.send_message(
                chat_id=agen["telegram_id"],
                text=f"📢 *Pengumuman dari Admin*\n\n{pesan}",
                parse_mode="Markdown"
            )
            berhasil += 1
        except Exception:
            gagal += 1

    await update.message.reply_text(
        f"📢 *Broadcast Selesai*\n\n"
        f"✅ Terkirim : {berhasil} agen\n"
        f"❌ Gagal    : {gagal} agen",
        parse_mode="Markdown"
    )
