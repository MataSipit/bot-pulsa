# handlers/agen/produk.py — Daftar Produk & Harga (/produk)
# Navigasi: Kategori → Operator/Brand → Tampil harga (view only, bukan order)

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from vipayment import get_daftar_produk, ambil_harga, hitung_harga_agen
from ._helpers import (
    get_agen_aktif,
    PULSA_BRANDS, KUOTA_BRANDS, PLN_BRANDS, EWALLET_BRANDS,
    is_produk_kuota,
)

# Label kategori
KATEGORI_LABEL = {
    "pulsa":   "📱 Pulsa",
    "kuota":   "📶 Kuota",
    "pln":     "⚡ PLN",
    "ewallet": "💳 E-Wallet",
}


# ══════════════════════════════════════════════════════════════
# HELPER KEYBOARD
# ══════════════════════════════════════════════════════════════

def _keyboard_kategori_produk() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📱 Pulsa",   callback_data="prd:kat:pulsa"),
            InlineKeyboardButton("📶 Kuota",   callback_data="prd:kat:kuota"),
        ],
        [
            InlineKeyboardButton("⚡ PLN",      callback_data="prd:kat:pln"),
            InlineKeyboardButton("💳 E-Wallet", callback_data="prd:kat:ewallet"),
        ],
    ])


def _keyboard_operator_produk(brand_list: list[str], kat: str) -> InlineKeyboardMarkup:
    tombol = []
    baris  = []
    for brand in brand_list:
        cb = f"prd:op:{brand}|{kat}"
        baris.append(InlineKeyboardButton(brand.title(), callback_data=cb))
        if len(baris) == 2:
            tombol.append(baris)
            baris = []
    if baris:
        tombol.append(baris)
    tombol.append([InlineKeyboardButton("🔙 Kembali", callback_data="prd:back:main")])
    return InlineKeyboardMarkup(tombol)


# ══════════════════════════════════════════════════════════════
# FILTER
# ══════════════════════════════════════════════════════════════

def _filter_produk_prd(semua: list, brand: str, kat: str) -> list:
    hasil = [
        p for p in semua
        if p.get("brand", "").upper() == brand.upper()
        and p.get("status") != "empty"
    ]
    if kat == "pulsa":
        return [p for p in hasil if not is_produk_kuota(p.get("name", ""))]
    if kat == "kuota":
        return [p for p in hasil if is_produk_kuota(p.get("name", ""))]
    return hasil


def _brand_tersedia_prd(semua: list, brand_list: list, kat: str) -> list[str]:
    return [b for b in brand_list if _filter_produk_prd(semua, b, kat)]


# ══════════════════════════════════════════════════════════════
# /produk — Level 1: Pilih Kategori
# ══════════════════════════════════════════════════════════════

async def cmd_produk(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/produk — Tampilkan menu kategori untuk lihat daftar harga."""
    if not await get_agen_aktif(update):
        return

    await update.message.reply_text(
        "📦 *Daftar Produk & Harga*\n\nPilih kategori:",
        reply_markup=_keyboard_kategori_produk(),
        parse_mode="Markdown"
    )


# ══════════════════════════════════════════════════════════════
# Callback: prd:kat:<kat> — Level 2: Pilih Operator
# ══════════════════════════════════════════════════════════════

async def callback_produk_kategori(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()

    kat = query.data.replace("prd:kat:", "")
    brand_map = {
        "pulsa":   PULSA_BRANDS,
        "kuota":   KUOTA_BRANDS,
        "pln":     PLN_BRANDS,
        "ewallet": EWALLET_BRANDS,
    }
    brand_list = brand_map.get(kat, [])

    result = get_daftar_produk()
    if not result.get("result"):
        await query.edit_message_text("❌ Gagal memuat produk. Coba lagi.")
        return

    semua       = result.get("data", [])
    brand_aktif = _brand_tersedia_prd(semua, brand_list, kat)

    if not brand_aktif:
        await query.edit_message_text(
            f"📭 Tidak ada produk untuk *{KATEGORI_LABEL.get(kat, kat)}*.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Kembali", callback_data="prd:back:main")]
            ])
        )
        return

    label = KATEGORI_LABEL.get(kat, kat.title())
    await query.edit_message_text(
        f"📦 *{label}*\n\nPilih operator:",
        reply_markup=_keyboard_operator_produk(brand_aktif, kat),
        parse_mode="Markdown"
    )


# ══════════════════════════════════════════════════════════════
# Callback: prd:op:<brand>|<kat> — Level 3: Tampil Daftar Harga
# ══════════════════════════════════════════════════════════════

async def callback_produk_operator(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()

    payload = query.data.replace("prd:op:", "")
    parts   = payload.split("|", 1)
    brand   = parts[0]
    kat     = parts[1] if len(parts) > 1 else "pulsa"

    result = get_daftar_produk()
    if not result.get("result"):
        await query.edit_message_text("❌ Gagal memuat produk. Coba lagi.")
        return

    semua       = result.get("data", [])
    produk_list = _filter_produk_prd(semua, brand, kat)

    tombol_back = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Kembali", callback_data=f"prd:kat:{kat}")]
    ])

    if not produk_list:
        await query.edit_message_text(
            f"📭 Tidak ada produk untuk *{brand.title()}*.",
            parse_mode="Markdown",
            reply_markup=tombol_back
        )
        return

    label = KATEGORI_LABEL.get(kat, kat.title())
    baris = [f"📦 *{label} — {brand.title()}*\n"]
    for p in produk_list:
        harga = hitung_harga_agen(ambil_harga(p.get("price", {})))
        baris.append(
            f"`{p.get('code')}` {p.get('name', '—')}\n"
            f"   💰 Rp{harga:,}\n"
        )

    teks = "\n".join(baris)

    # Telegram max 4096 char, potong kalau terlalu panjang
    if len(teks) > 4000:
        teks = teks[:3990] + "\n\n_(daftar terpotong — terlalu panjang)_"

    try:
        await query.edit_message_text(
            teks,
            parse_mode="Markdown",
            reply_markup=tombol_back
        )
    except Exception:
        await query.edit_message_text(
            f"📦 *{label} — {brand.title()}*\n\n"
            f"Ada {len(produk_list)} produk tersedia.\n"
            f"Gunakan /order untuk memilih & memesan.",
            parse_mode="Markdown",
            reply_markup=tombol_back
        )


# ══════════════════════════════════════════════════════════════
# Callback: prd:back:<level> — Tombol Kembali
# ══════════════════════════════════════════════════════════════

async def callback_produk_back(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()

    level = query.data.replace("prd:back:", "")

    if level == "main":
        await query.edit_message_text(
            "📦 *Daftar Produk & Harga*\n\nPilih kategori:",
            reply_markup=_keyboard_kategori_produk(),
            parse_mode="Markdown"
        )
