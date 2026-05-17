# handlers/admin/laporan.py — Laporan Transaksi
# Command: /laporan harian | mingguan

from telegram import Update
from telegram.ext import ContextTypes

from config import MARGIN_ADMIN
from database import get_transaksi_hari_ini, get_transaksi_minggu_ini
from ._guards import admin_only


def _format_laporan(transaksi_list: list, judul: str) -> str:
    if not transaksi_list:
        return f"📊 *{judul}*\n\nTidak ada transaksi."

    total   = len(transaksi_list)
    sukses  = sum(1 for t in transaksi_list if t["status"] == "sukses")
    gagal   = sum(1 for t in transaksi_list if t["status"] == "gagal")
    pending = sum(1 for t in transaksi_list if t["status"] == "pending")
    omset   = sum(t["harga"] for t in transaksi_list if t["status"] == "sukses")
    margin  = sukses * MARGIN_ADMIN

    return (
        f"📊 *{judul}*\n\n"
        f"Total Transaksi : {total}\n"
        f"✅ Sukses        : {sukses}\n"
        f"❌ Gagal         : {gagal}\n"
        f"⏳ Pending       : {pending}\n\n"
        f"💰 Total Omset   : Rp{omset:,}\n"
        f"📈 Margin Admin  : Rp{margin:,}"
    )


async def cmd_laporan_harian(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await admin_only(update):
        return
    await update.message.reply_text(
        _format_laporan(get_transaksi_hari_ini(), "Laporan Harian"),
        parse_mode="Markdown"
    )


async def cmd_laporan_mingguan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await admin_only(update):
        return
    await update.message.reply_text(
        _format_laporan(get_transaksi_minggu_ini(), "Laporan Mingguan (7 Hari)"),
        parse_mode="Markdown"
    )


async def cmd_laporan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/laporan harian | mingguan"""
    if not await admin_only(update):
        return

    if not context.args:
        await update.message.reply_text(
            "⚠️ Format salah.\n"
            "Gunakan: /laporan harian\n"
            "Atau   : /laporan mingguan"
        )
        return

    sub = context.args[0].lower()
    if sub == "harian":
        await cmd_laporan_harian(update, context)
    elif sub == "mingguan":
        await cmd_laporan_mingguan(update, context)
    else:
        await update.message.reply_text("⚠️ Gunakan: /laporan harian atau /laporan mingguan")
