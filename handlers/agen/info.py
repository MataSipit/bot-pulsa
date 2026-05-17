# handlers/agen/info.py — Profil, Saldo, Start, Help

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from database import get_agen
from ._helpers import get_agen_aktif


# ── /start ────────────────────────────────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/start — Sambutan singkat."""
    user = update.effective_user
    agen = get_agen(user.id)

    if not agen:
        await update.message.reply_text(
            f"👋 Halo, {user.first_name}!\n\n"
            "Kamu belum terdaftar sebagai agen.\n"
            "Hubungi admin untuk mendaftarkan akunmu."
        )
        return

    if agen["status"] == "blokir":
        await update.message.reply_text("⛔ Akun kamu sedang diblokir. Hubungi admin.")
        return

    nama_tampil = agen["nama"] or user.first_name
    await update.message.reply_text(
        f"👋 Selamat datang, *{nama_tampil}*!\n\n"
        f"💳 Saldo: *Rp{agen['saldo']:,}*\n\n"
        f"Gunakan /profil untuk lihat profil lengkap\n"
        f"Gunakan /order untuk mulai transaksi",
        parse_mode="Markdown"
    )


# ── /menu (Profil Agen) ───────────────────────────────────────

async def cmd_profil(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/profil — Tampilkan kartu profil agen."""
    agen = await get_agen_aktif(update)
    if not agen:
        return

    user = update.effective_user
    nama   = agen.get("nama")   or "—"
    no_hp  = agen.get("no_hp")  or "—"
    alamat = agen.get("alamat") or "—"

    status_icon = "✅ Aktif" if agen["status"] == "aktif" else "🔴 Diblokir"

    await update.message.reply_text(
        "👤 *Profil Agen*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"📛 Nama       : {nama}\n"
        f"📱 No HP      : {no_hp}\n"
        f"🔗 Username   : @{user.username or '—'}\n"
        f"🆔 Telegram ID: `{agen['telegram_id']}`\n"
        f"🏠 Alamat     : {alamat}\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"💳 Saldo      : *Rp{agen['saldo']:,}*\n"
        f"📊 Status     : {status_icon}\n"
        f"📅 Tgl Daftar : {agen['tgl_daftar'][:10]}",
        parse_mode="Markdown"
    )


# ── /saldo ────────────────────────────────────────────────────

async def cmd_saldo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/saldo — Tampilkan saldo + tombol topup."""
    agen = await get_agen_aktif(update)
    if not agen:
        return

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("💰 Topup Saldo", callback_data="topup:mulai")]
    ])

    await update.message.reply_text(
        "💳 *Saldo Deposit Kamu*\n\n"
        f"*Rp{agen['saldo']:,}*\n\n"
        "Tekan tombol di bawah untuk request topup saldo.",
        parse_mode="Markdown",
        reply_markup=keyboard
    )


# ── /help ─────────────────────────────────────────────────────

async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/help — Panduan lengkap."""
    if not await get_agen_aktif(update):
        return

    await update.message.reply_text(
        "*📖 Panduan Bot KKNRTReload*\n\n"
        "*Menu Utama:*\n"
        "/profil — Lihat profil agenmu\n"
        "/saldo — Cek saldo deposit\n"
        "/order — Menu pembelian produk\n"
        "/produk — Lihat daftar produk & harga\n"
        "/topup — Request topup saldo\n\n"
        "*Riwayat:*\n"
        "/cek `<ref_id>` — Cek status transaksi\n"
        "/riwayat — 10 transaksi terakhir\n\n"
        "*Cara Order:*\n"
        "Ketik /order → pilih kategori → pilih produk → input nomor tujuan\n\n"
        "*Cara Topup:*\n"
        "Ketik /saldo → tekan tombol Topup, atau\n"
        "Langsung ketik /topup `<jumlah>`",
        parse_mode="Markdown"
    )
