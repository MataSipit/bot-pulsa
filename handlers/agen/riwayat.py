# handlers/agen/riwayat.py — Cek Status & Riwayat Transaksi
# Command: /cek, /riwayat

from telegram import Update
from telegram.ext import ContextTypes

from config import RIWAYAT_LIMIT
from database import (
    get_transaksi,
    get_riwayat_agen,
    tambah_saldo,
    update_status_transaksi,
)
from vipayment import cek_status_order, normalize_status
from ._helpers import get_agen_aktif, STATUS_ICON


async def cmd_cek(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/cek <ref_id> — Cek status transaksi."""
    agen = await get_agen_aktif(update)
    if not agen:
        return

    if not context.args:
        await update.message.reply_text(
            "⚠️ Format salah.\n"
            "Gunakan: /cek <ref_id>\n"
            "Contoh : /cek TRX-ABC123-987654"
        )
        return

    ref_id = context.args[0]
    trx    = get_transaksi(ref_id)

    if not trx:
        await update.message.reply_text(
            f"⚠️ Transaksi `{ref_id}` tidak ditemukan.", parse_mode="Markdown"
        )
        return

    if trx["agen_id"] != agen["telegram_id"]:
        await update.message.reply_text("⛔ Transaksi ini bukan milikmu.")
        return

    # Sinkron ke VIPayment jika masih pending
    if trx["status"] == "pending":
        hasil = cek_status_order(ref_id=ref_id)
        if hasil.get("result"):
            data       = hasil.get("data", {})
            status_raw = (
                data[0].get("status", "waiting")
                if isinstance(data, list)
                else data.get("status", "waiting")
            )
            status_baru = normalize_status(status_raw)
            if status_baru != "pending":
                update_status_transaksi(ref_id, status_baru)
                if status_baru == "gagal":
                    tambah_saldo(agen["telegram_id"], trx["harga"])
                trx = dict(trx)
                trx["status"] = status_baru

    icon = STATUS_ICON.get(trx["status"], "❓")

    await update.message.reply_text(
        "🔍 *Detail Transaksi*\n\n"
        f"🔖 Ref ID  : `{trx['ref_id']}`\n"
        f"📦 Produk  : {trx['produk']}\n"
        f"📱 Tujuan  : {trx['no_tujuan']}\n"
        f"💰 Harga   : Rp{trx['harga']:,}\n"
        f"📅 Tanggal : {trx['tgl_transaksi']}\n"
        f"Status    : {icon} {trx['status'].upper()}",
        parse_mode="Markdown"
    )


async def cmd_riwayat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/riwayat — Tampilkan N transaksi terakhir."""
    agen = await get_agen_aktif(update)
    if not agen:
        return

    riwayat = get_riwayat_agen(agen["telegram_id"], RIWAYAT_LIMIT)
    if not riwayat:
        await update.message.reply_text("📭 Belum ada transaksi.")
        return

    baris = [f"📋 *{RIWAYAT_LIMIT} Transaksi Terakhir*\n"]
    for trx in riwayat:
        icon = STATUS_ICON.get(trx["status"], "❓")
        baris.append(
            f"{icon} `{trx['ref_id']}`\n"
            f"   {trx['produk']} → {trx['no_tujuan']}\n"
            f"   Rp{trx['harga']:,} | {trx['tgl_transaksi'][:10]}\n"
        )

    await update.message.reply_text("\n".join(baris), parse_mode="Markdown")
