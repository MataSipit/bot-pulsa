# handlers/agen/order.py — Core Proses Order (dipanggil oleh menu.py)

from telegram import Update
from telegram.ext import ContextTypes

from database import (
    simpan_transaksi,
    kurangi_saldo,
    tambah_saldo,
    update_status_transaksi,
)
from vipayment import (
    get_produk_by_kode,
    beli_produk,
    ambil_harga,
    hitung_harga_agen,
    normalize_status,
)
from ._helpers import buat_ref_id


async def _proses_order(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    agen: dict,
    no_tujuan: str,
    kode_produk: str,
) -> None:
    """Inti proses order — dipanggil oleh handle_input_order di menu.py."""

    # 1. Validasi produk
    produk = get_produk_by_kode(kode_produk)
    if not produk:
        await update.message.reply_text(
            f"⚠️ Kode produk `{kode_produk}` tidak ditemukan.",
            parse_mode="Markdown"
        )
        return

    if produk.get("status") == "empty":
        await update.message.reply_text(
            f"⚠️ Produk `{kode_produk}` sedang kosong / tidak tersedia.",
            parse_mode="Markdown"
        )
        return

    harga_vip  = ambil_harga(produk.get("price", {}))
    harga_agen = hitung_harga_agen(harga_vip)

    # 2. Validasi saldo
    if agen["saldo"] < harga_agen:
        await update.message.reply_text(
            "❌ *Saldo tidak mencukupi*\n\n"
            f"💳 Saldo kamu   : Rp{agen['saldo']:,}\n"
            f"💰 Harga produk : Rp{harga_agen:,}\n\n"
            "Topup saldo dengan /topup atau tombol di /saldo",
            parse_mode="Markdown"
        )
        return

    # 3. Ref ID & info memproses
    ref_id = buat_ref_id(agen["telegram_id"])
    await update.message.reply_text(
        "⏳ *Memproses order...*\n\n"
        f"📦 Produk  : {produk.get('name', kode_produk)}\n"
        f"📱 Tujuan  : {no_tujuan}\n"
        f"💰 Harga   : Rp{harga_agen:,}\n"
        f"🔖 Ref ID  : `{ref_id}`",
        parse_mode="Markdown"
    )

    # 4. Potong saldo
    if not kurangi_saldo(agen["telegram_id"], harga_agen):
        await update.message.reply_text("❌ Gagal memotong saldo. Coba lagi.")
        return

    # 5. Simpan transaksi pending
    simpan_transaksi(
        ref_id=ref_id, agen_id=agen["telegram_id"],
        produk=kode_produk, no_tujuan=no_tujuan,
        harga=harga_agen, status="pending"
    )

    # 6. Kirim ke VIPayment
    hasil = beli_produk(ref_id, kode_produk, no_tujuan)

    # 7. Proses hasil
    if not hasil.get("result"):
        tambah_saldo(agen["telegram_id"], harga_agen)
        update_status_transaksi(ref_id, "gagal")
        await update.message.reply_text(
            "❌ *Order Gagal*\n\n"
            f"Alasan : {hasil.get('message', 'Tidak diketahui')}\n"
            "Saldo kamu telah dikembalikan.\n"
            f"🔖 Ref ID: `{ref_id}`",
            parse_mode="Markdown"
        )
        return

    status_vip = normalize_status(hasil.get("data", {}).get("status", "waiting"))

    if status_vip == "sukses":
        update_status_transaksi(ref_id, "sukses")
        await update.message.reply_text(
            "✅ *Order SUKSES!*\n\n"
            f"📦 Produk  : {produk.get('name', kode_produk)}\n"
            f"📱 Tujuan  : {no_tujuan}\n"
            f"💰 Harga   : Rp{harga_agen:,}\n"
            f"🔖 Ref ID  : `{ref_id}`",
            parse_mode="Markdown"
        )
    elif status_vip == "gagal":
        tambah_saldo(agen["telegram_id"], harga_agen)
        update_status_transaksi(ref_id, "gagal")
        await update.message.reply_text(
            "❌ *Order Gagal diproses VIPayment*\n\n"
            "Saldo kamu telah dikembalikan.\n"
            f"🔖 Ref ID: `{ref_id}`",
            parse_mode="Markdown"
        )
    else:
        update_status_transaksi(ref_id, "pending")
        await update.message.reply_text(
            "⏳ *Order PENDING — Sedang Diproses*\n\n"
            f"📦 Produk  : {produk.get('name', kode_produk)}\n"
            f"📱 Tujuan  : {no_tujuan}\n"
            f"💰 Harga   : Rp{harga_agen:,}\n"
            f"🔖 Ref ID  : `{ref_id}`\n\n"
            f"Cek status: /cek {ref_id}",
            parse_mode="Markdown"
        )
