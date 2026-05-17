# =============================================================
# bot.py — Main Entry Point Bot KKNRTReload
# =============================================================

import asyncio
import logging
import traceback
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from telegram import Update, BotCommand, BotCommandScopeChat
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from config import BOT_TOKEN, ADMIN_ID
from database import init_db, get_semua_agen

from handlers.admin import (
    cmd_addagen,
    cmd_listagen,
    cmd_blockagen,
    cmd_removeagen,
    cmd_deposit,
    cmd_laporan,
    cmd_laporan_harian,
    cmd_laporan_mingguan,
    cmd_broadcast,
)
from handlers.agen import (
    # Info
    cmd_start,
    cmd_help,
    cmd_profil,
    cmd_saldo,
    # Topup
    cmd_topup,
    callback_topup_mulai,
    handle_topup_input,
    # Order
    cmd_order,
    callback_order_kategori,
    callback_order_operator,
    callback_order_produk,
    callback_order_back,
    handle_input_order,
    # Produk (view only)
    cmd_produk,
    callback_produk_kategori,
    callback_produk_operator,
    callback_produk_back,
    # Riwayat
    cmd_cek,
    cmd_riwayat,
)

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════
# MENU BOT PER ROLE
# ══════════════════════════════════════════════════════════════

MENU_AGEN = [
    BotCommand("start",   "🏠 Beranda"),
    BotCommand("profil",  "👤 Profil agenku"),
    BotCommand("saldo",   "💳 Cek saldo deposit"),
    BotCommand("order",   "🛒 Menu pembelian produk"),
    BotCommand("produk",  "📦 Daftar produk & harga"),
    BotCommand("topup",   "💰 Request topup saldo"),
    BotCommand("cek",     "🔍 Cek status transaksi"),
    BotCommand("riwayat", "📋 10 transaksi terakhir"),
    BotCommand("help",    "❓ Panduan lengkap"),
]

MENU_ADMIN = [
    BotCommand("start",      "🏠 Beranda"),
    BotCommand("addagen",    "➕ Daftarkan agen baru"),
    BotCommand("listagen",   "👥 Lihat semua agen"),
    BotCommand("blockagen",  "🔴 Blokir agen"),
    BotCommand("removeagen", "🗑️ Hapus agen"),
    BotCommand("deposit",    "✅ Approve / reject deposit"),
    BotCommand("laporan",    "📊 Laporan harian & mingguan"),
    BotCommand("broadcast",  "📢 Kirim pengumuman ke agen"),
]


async def setup_menu(app) -> None:
    # Set menu admin (dibungkus try-except karena butuh admin sudah pernah /start)
    try:
        await app.bot.set_my_commands(
            commands=MENU_ADMIN,
            scope=BotCommandScopeChat(chat_id=ADMIN_ID)
        )
        logger.info(f"Menu admin di-set untuk ID {ADMIN_ID}")
    except Exception as e:
        logger.warning(f"Gagal set menu admin: {e}")

    # Set menu default (untuk semua pengguna yang belum punya scope khusus)
    await app.bot.set_my_commands(commands=MENU_AGEN)
    logger.info("Menu default agen di-set.")

    # Set menu per agen terdaftar
    agen_list = get_semua_agen()
    for agen in agen_list:
        try:
            await app.bot.set_my_commands(
                commands=MENU_AGEN,
                scope=BotCommandScopeChat(chat_id=agen["telegram_id"])
            )
        except Exception as e:
            logger.warning(f"Gagal set menu agen {agen['username']}: {e}")

    logger.info(f"Menu agen di-set untuk {len(agen_list)} agen.")


# ══════════════════════════════════════════════════════════════
# GLOBAL ERROR HANDLER
# ══════════════════════════════════════════════════════════════

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log semua exception yang terjadi saat bot berjalan."""
    logger.error("Exception saat handle update:", exc_info=context.error)

    # Kirim pesan error ke user jika memungkinkan
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "⚠️ Terjadi kesalahan internal. Silakan coba lagi."
            )
        except Exception:
            pass


# ══════════════════════════════════════════════════════════════
# TEXT ROUTER — dispatch berdasarkan state user_data['step']
# ══════════════════════════════════════════════════════════════

async def handle_text_router(update: Update, context) -> None:
    step = context.user_data.get("step")
    if step == "order_tunggu_nomor":
        await handle_input_order(update, context)
    elif step == "topup_tunggu_jumlah":
        await handle_topup_input(update, context)


# ══════════════════════════════════════════════════════════════
# DUMMY SERVER FOR RENDER (WEB SERVICE)
# ══════════════════════════════════════════════════════════════

class DummyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        self.wfile.write(b"Bot is running!")
    def log_message(self, format, *args):
        pass # Matikan log bawaan http.server

def run_dummy_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(('0.0.0.0', port), DummyHandler)
    server.serve_forever()


# ══════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════

def main() -> None:
    # Menjalankan dummy server jika di deploy di cloud (seperti Render)
    if os.environ.get("PORT"):
        logger.info("Menjalankan dummy server untuk Render Web Service...")
        threading.Thread(target=run_dummy_server, daemon=True).start()

    logger.info("Inisialisasi database...")
    init_db()
    logger.info("Database siap.")

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    # ── Handler Agen ──────────────────────────────────────────
    app.add_handler(CommandHandler("start",   cmd_start))
    app.add_handler(CommandHandler("help",    cmd_help))
    app.add_handler(CommandHandler("profil",  cmd_profil))
    app.add_handler(CommandHandler("menu",    cmd_profil))   # alias /menu → /profil
    app.add_handler(CommandHandler("saldo",   cmd_saldo))
    app.add_handler(CommandHandler("topup",   cmd_topup))
    app.add_handler(CommandHandler("order",   cmd_order))
    app.add_handler(CommandHandler("produk",  cmd_produk))
    app.add_handler(CommandHandler("cek",     cmd_cek))
    app.add_handler(CommandHandler("riwayat", cmd_riwayat))

    # ── Handler Admin ─────────────────────────────────────────
    app.add_handler(CommandHandler("addagen",    cmd_addagen))
    app.add_handler(CommandHandler("listagen",   cmd_listagen))
    app.add_handler(CommandHandler("blockagen",  cmd_blockagen))
    app.add_handler(CommandHandler("removeagen", cmd_removeagen))
    app.add_handler(CommandHandler("deposit",    cmd_deposit))
    app.add_handler(CommandHandler("laporan",    cmd_laporan))
    app.add_handler(CommandHandler("broadcast",  cmd_broadcast))

    # ── Callback /order ───────────────────────────────────────
    app.add_handler(CallbackQueryHandler(callback_order_kategori, pattern=r"^ord:kat:"))
    app.add_handler(CallbackQueryHandler(callback_order_operator, pattern=r"^ord:op:"))
    app.add_handler(CallbackQueryHandler(callback_order_produk,   pattern=r"^ord:p:"))
    app.add_handler(CallbackQueryHandler(callback_order_back,     pattern=r"^ord:back:"))

    # ── Callback /produk ──────────────────────────────────────
    app.add_handler(CallbackQueryHandler(callback_produk_kategori, pattern=r"^prd:kat:"))
    app.add_handler(CallbackQueryHandler(callback_produk_operator, pattern=r"^prd:op:"))
    app.add_handler(CallbackQueryHandler(callback_produk_back,     pattern=r"^prd:back:"))

    # ── Callback /saldo topup ─────────────────────────────────
    app.add_handler(CallbackQueryHandler(callback_topup_mulai, pattern=r"^topup:mulai$"))

    # ── Handler Teks ──────────────────────────────────────────
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        handle_text_router
    ))

    # ── Global Error Handler ──────────────────────────────────
    app.add_error_handler(error_handler)

    app.post_init = setup_menu

    logger.info("Bot berjalan. Tekan Ctrl+C untuk berhenti.")
    app.run_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True
    )


if __name__ == "__main__":
    asyncio.set_event_loop(asyncio.new_event_loop())
    main()