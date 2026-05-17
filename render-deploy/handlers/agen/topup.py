# handlers/agen/topup.py — Request Deposit Saldo
# Command: /topup | Callback: topup:mulai | Handler: input jumlah

from telegram import Update
from telegram.ext import ContextTypes

from config import ADMIN_ID
from ._helpers import get_agen_aktif


# ── Helper kirim request topup ────────────────────────────────

async def _kirim_request_topup(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    agen: dict,
    jumlah: int,
) -> None:
    """Kirim notif request topup ke agen & admin."""
    user = update.effective_user

    await update.message.reply_text(
        "✅ *Request Topup Terkirim!*\n\n"
        f"💰 Jumlah    : *Rp{jumlah:,}*\n\n"
        "Segera transfer ke rekening admin dan kirimkan bukti transfer.\n"
        "Saldo akan ditambahkan setelah admin konfirmasi.",
        parse_mode="Markdown"
    )

    try:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                "📥 *Request Deposit Masuk*\n\n"
                f"👤 Nama      : {agen.get('nama') or '—'}\n"
                f"📱 No HP     : {agen.get('no_hp') or '—'}\n"
                f"🔗 Username  : @{user.username or user.first_name}\n"
                f"🆔 ID        : {user.id}\n"
                f"💰 Jumlah   : Rp{jumlah:,}\n"
                f"💳 Saldo saat ini: Rp{agen['saldo']:,}\n\n"
                f"Untuk konfirmasi:\n"
                f"`/deposit approve @{user.username or user.id} {jumlah}`\n\n"
                f"Untuk tolak:\n"
                f"`/deposit reject @{user.username or user.id}`"
            ),
            parse_mode="Markdown"
        )
    except Exception:
        pass


# ── /topup <jumlah> ───────────────────────────────────────────

async def cmd_topup(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/topup <jumlah> — Langsung kirim request topup."""
    agen = await get_agen_aktif(update)
    if not agen:
        return

    if not context.args:
        await update.message.reply_text(
            "⚠️ Format salah.\n"
            "Gunakan: /topup <jumlah>\n"
            "Contoh : /topup 500000"
        )
        return

    try:
        jumlah = int(context.args[0])
    except ValueError:
        await update.message.reply_text("⚠️ Jumlah harus berupa angka.")
        return

    if jumlah <= 0:
        await update.message.reply_text("⚠️ Jumlah topup harus lebih dari 0.")
        return

    await _kirim_request_topup(update, context, agen, jumlah)


# ── Callback: tombol Topup dari /saldo ───────────────────────

async def callback_topup_mulai(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Callback topup:mulai — Minta agen input jumlah topup."""
    query = update.callback_query
    await query.answer()

    agen = await get_agen_aktif(update)
    if not agen:
        return

    context.user_data["step"] = "topup_tunggu_jumlah"

    await query.edit_message_text(
        "💰 *Request Topup Saldo*\n\n"
        f"Saldo saat ini: *Rp{agen['saldo']:,}*\n\n"
        "Ketik jumlah topup yang diinginkan (contoh: `500000`):",
        parse_mode="Markdown"
    )


# ── Handler teks: tangkap jumlah topup ───────────────────────

async def handle_topup_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Tangkap input jumlah topup dari tombol /saldo."""
    if context.user_data.get("step") != "topup_tunggu_jumlah":
        return

    agen = await get_agen_aktif(update)
    if not agen:
        context.user_data.pop("step", None)
        return

    teks = update.message.text.strip().replace(".", "").replace(",", "")
    try:
        jumlah = int(teks)
    except ValueError:
        await update.message.reply_text(
            "⚠️ Jumlah tidak valid. Ketik angka saja, contoh: `500000`",
            parse_mode="Markdown"
        )
        return

    if jumlah <= 0:
        await update.message.reply_text("⚠️ Jumlah harus lebih dari 0.")
        return

    context.user_data.pop("step", None)
    await _kirim_request_topup(update, context, agen, jumlah)
