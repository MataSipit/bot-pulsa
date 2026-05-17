# handlers/admin/deposit.py — Konfirmasi Deposit
# Command: /deposit approve|reject

from telegram import Update
from telegram.ext import ContextTypes

from database import get_agen_by_username, tambah_saldo
from ._guards import admin_only


async def cmd_deposit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/deposit approve @username <jumlah>
    /deposit reject @username"""
    if not await admin_only(update):
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "⚠️ Format salah.\n"
            "Approve : /deposit approve @username <jumlah>\n"
            "Reject  : /deposit reject @username"
        )
        return

    action   = context.args[0].lower()
    username = context.args[1].lstrip("@")
    agen     = get_agen_by_username(username)

    if not agen:
        await update.message.reply_text(f"⚠️ Agen @{username} tidak ditemukan.")
        return

    if action == "approve":
        if len(context.args) < 3:
            await update.message.reply_text(
                "⚠️ Jumlah deposit wajib disertakan.\n"
                "Contoh: /deposit approve @agenpulsa1 500000"
            )
            return
        try:
            jumlah = int(context.args[2])
        except ValueError:
            await update.message.reply_text("⚠️ Jumlah deposit harus berupa angka.")
            return
        if jumlah <= 0:
            await update.message.reply_text("⚠️ Jumlah harus lebih dari 0.")
            return

        tambah_saldo(agen["telegram_id"], jumlah)
        saldo_baru = agen["saldo"] + jumlah

        await update.message.reply_text(
            "✅ *Deposit Dikonfirmasi*\n\n"
            f"👤 Agen       : {agen['nama'] or '@' + username}\n"
            f"💰 Jumlah     : Rp{jumlah:,}\n"
            f"💳 Saldo baru : Rp{saldo_baru:,}",
            parse_mode="Markdown"
        )
        try:
            await context.bot.send_message(
                chat_id=agen["telegram_id"],
                text=(
                    "✅ *Deposit kamu berhasil dikonfirmasi!*\n\n"
                    f"💰 Jumlah     : Rp{jumlah:,}\n"
                    f"💳 Saldo baru : Rp{saldo_baru:,}\n\n"
                    "Silakan mulai order dengan /order"
                ),
                parse_mode="Markdown"
            )
        except Exception:
            pass

    elif action == "reject":
        await update.message.reply_text(f"❌ Deposit @{username} ditolak.")
        try:
            await context.bot.send_message(
                chat_id=agen["telegram_id"],
                text=(
                    "❌ Deposit kamu ditolak oleh admin.\n"
                    "Hubungi admin untuk informasi lebih lanjut."
                )
            )
        except Exception:
            pass

    else:
        await update.message.reply_text(
            "⚠️ Action tidak dikenal. Gunakan 'approve' atau 'reject'."
        )
