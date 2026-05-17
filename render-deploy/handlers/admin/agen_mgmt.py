# handlers/admin/agen_mgmt.py — Manajemen Agen
# Command: /addagen, /listagen, /blockagen, /removeagen

from telegram import Update
from telegram.ext import ContextTypes

from database import (
    tambah_agen,
    get_agen_by_username,
    get_semua_agen,
    update_status_agen,
    hapus_agen,
)
from ._guards import admin_only


async def cmd_addagen(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/addagen @username <id> <nama> <no_hp> <alamat>"""
    if not await admin_only(update):
        return

    if len(context.args) < 5:
        await update.message.reply_text(
            "⚠️ Format salah.\n"
            "Gunakan: /addagen @username <telegram_id> <nama> <no_hp> <alamat>\n\n"
            "Contoh:\n"
            "/addagen @agenpulsa1 987654321 Budi\\ Santoso 081234567890 Jakarta\\ Selatan"
        )
        return

    username    = context.args[0].lstrip("@")
    try:
        telegram_id = int(context.args[1])
    except ValueError:
        await update.message.reply_text("⚠️ Telegram ID harus berupa angka.")
        return

    nama   = context.args[2].replace("_", " ")
    no_hp  = context.args[3]
    alamat = " ".join(context.args[4:]).replace("_", " ")

    if tambah_agen(telegram_id, username, nama, no_hp, alamat):
        await update.message.reply_text(
            "✅ *Agen Berhasil Didaftarkan*\n\n"
            f"👤 Nama        : {nama}\n"
            f"📱 No HP       : {no_hp}\n"
            f"🔗 Username    : @{username}\n"
            f"🆔 Telegram ID : `{telegram_id}`\n"
            f"🏠 Alamat      : {alamat}\n"
            f"💰 Saldo Awal  : Rp0",
            parse_mode="Markdown"
        )
        # Notifikasi ke agen
        try:
            await context.bot.send_message(
                chat_id=telegram_id,
                text=(
                    "🎉 *Selamat! Kamu terdaftar sebagai agen.*\n\n"
                    f"📛 Nama   : {nama}\n"
                    f"📱 No HP  : {no_hp}\n"
                    f"🏠 Alamat : {alamat}\n\n"
                    "Ketik /menu untuk lihat profil kamu.\n"
                    "Ketik /order untuk mulai transaksi."
                ),
                parse_mode="Markdown"
            )
        except Exception:
            pass
    else:
        await update.message.reply_text(
            f"⚠️ Agen dengan ID `{telegram_id}` sudah terdaftar.",
            parse_mode="Markdown"
        )


async def cmd_listagen(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/listagen — Tampilkan semua agen."""
    if not await admin_only(update):
        return

    agen_list = get_semua_agen()
    if not agen_list:
        await update.message.reply_text("📭 Belum ada agen yang terdaftar.")
        return

    baris = ["📋 *Daftar Semua Agen*\n"]
    for i, agen in enumerate(agen_list, start=1):
        icon = "✅" if agen["status"] == "aktif" else "🔴"
        baris.append(
            f"{i}. {icon} *{agen['nama'] or agen['username']}*\n"
            f"   @{agen['username']} | ID: `{agen['telegram_id']}`\n"
            f"   📱 {agen['no_hp'] or '—'} | 🏠 {agen['alamat'] or '—'}\n"
            f"   💰 Rp{agen['saldo']:,} | {agen['status']}\n"
        )

    await update.message.reply_text("\n".join(baris), parse_mode="Markdown")


async def cmd_blockagen(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/blockagen @username — Blokir agen."""
    if not await admin_only(update):
        return

    if len(context.args) < 1:
        await update.message.reply_text("⚠️ Format salah.\nGunakan: /blockagen @username")
        return

    username = context.args[0].lstrip("@")
    agen = get_agen_by_username(username)

    if not agen:
        await update.message.reply_text(f"⚠️ Agen @{username} tidak ditemukan.")
        return
    if agen["status"] == "blokir":
        await update.message.reply_text(f"⚠️ Agen @{username} sudah diblokir.")
        return

    update_status_agen(agen["telegram_id"], "blokir")
    await update.message.reply_text(
        f"🔴 Agen @{username} berhasil diblokir.\n"
        "Agen tidak dapat melakukan transaksi sampai diaktifkan kembali."
    )


async def cmd_removeagen(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/removeagen @username — Hapus agen secara permanen."""
    if not await admin_only(update):
        return

    if len(context.args) < 1:
        await update.message.reply_text("⚠️ Format salah.\nGunakan: /removeagen @username")
        return

    username = context.args[0].lstrip("@")
    agen = get_agen_by_username(username)

    if not agen:
        await update.message.reply_text(f"⚠️ Agen @{username} tidak ditemukan.")
        return

    hapus_agen(agen["telegram_id"])
    await update.message.reply_text(f"🗑️ Agen @{username} berhasil dihapus dari database.")
