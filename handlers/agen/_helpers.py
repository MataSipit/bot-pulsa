# handlers/agen/_helpers.py — Helpers & Konstanta Bersama

import uuid
from telegram import Update
from database import get_agen


# ── Konstanta ─────────────────────────────────────────────────

STATUS_ICON: dict[str, str] = {
    "sukses":  "✅",
    "gagal":   "❌",
    "pending": "⏳",
}

# Mapping kategori /order ke brand VIPayment
# Pulsa & Kuota share brand yang sama — dibedakan via keyword nama produk
PULSA_BRANDS  = ["TELKOMSEL", "XL", "AXIS", "INDOSAT", "TRI", "SMARTFREN", "BY.U"]
KUOTA_BRANDS  = ["TELKOMSEL", "XL", "AXIS", "INDOSAT", "TRI", "SMARTFREN", "BY.U"]
PLN_BRANDS    = ["PLN"]
EWALLET_BRANDS = ["DANA", "OVO", "GOPAY", "SHOPEE", "LINKAJA", "SAKUKU"]

# Keyword yang menandakan produk KUOTA (bukan pulsa)
KUOTA_KEYWORDS = ["gb", "mb", "kuota", "data", "internet", "paket"]


# ── Guard ─────────────────────────────────────────────────────

async def get_agen_aktif(update: Update) -> dict | None:
    """Validasi pengirim adalah agen aktif. Return dict agen atau None."""
    agen = get_agen(update.effective_user.id)

    if not agen:
        await update.message.reply_text(
            "⛔ Kamu belum terdaftar sebagai agen.\n"
            "Hubungi admin untuk pendaftaran."
        )
        return None

    if agen["status"] == "blokir":
        await update.message.reply_text(
            "⛔ Akun kamu diblokir.\n"
            "Hubungi admin untuk informasi lebih lanjut."
        )
        return None

    return dict(agen)


# ── Ref ID ────────────────────────────────────────────────────

def buat_ref_id(agen_id: int) -> str:
    """Buat ref_id unik: TRX-<6 hex>-<agen_id>"""
    return f"TRX-{uuid.uuid4().hex[:6].upper()}-{agen_id}"


# ── Filter Produk ─────────────────────────────────────────────

def is_produk_kuota(nama_produk: str) -> bool:
    """Return True jika nama produk mengandung keyword kuota/data."""
    nama = nama_produk.lower()
    return any(kw in nama for kw in KUOTA_KEYWORDS)
