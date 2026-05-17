# handlers/agen/menu.py — Menu Interaktif /order
# Level 1: Kategori (Pulsa, Kuota, PLN, E-Wallet)
# Level 2: Operator / Brand
# Level 3: Daftar Produk
# Level 4: Input Nomor Tujuan → _proses_order

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from vipayment import get_daftar_produk, ambil_harga, hitung_harga_agen
from ._helpers import (
    get_agen_aktif,
    PULSA_BRANDS, KUOTA_BRANDS, PLN_BRANDS, EWALLET_BRANDS,
    is_produk_kuota,
)
from .order import _proses_order


# ══════════════════════════════════════════════════════════════
# KONSTANTA
# ══════════════════════════════════════════════════════════════

KATEGORI_LABEL = {
    "pulsa":   "📱 Pulsa",
    "kuota":   "📶 Kuota",
    "pln":     "⚡ PLN",
    "ewallet": "💳 E-Wallet",
}

# Callback pattern: ord:kat:<kat> | ord:op:<brand>|<kat> | ord:p:<kode>|<brand>|<kat>
# ord:back:main | ord:back:op|<kat> | ord:back:prod|<brand>|<kat>


# ══════════════════════════════════════════════════════════════
# HELPER KEYBOARD
# ══════════════════════════════════════════════════════════════

def _keyboard_kategori() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📱 Pulsa",    callback_data="ord:kat:pulsa"),
            InlineKeyboardButton("📶 Kuota",    callback_data="ord:kat:kuota"),
        ],
        [
            InlineKeyboardButton("⚡ PLN",       callback_data="ord:kat:pln"),
            InlineKeyboardButton("💳 E-Wallet",  callback_data="ord:kat:ewallet"),
        ],
    ])


def _keyboard_operator(brand_list: list[str], kat: str) -> InlineKeyboardMarkup:
    """Keyboard tombol operator/brand (2 kolom) + tombol kembali."""
    tombol = []
    baris  = []
    for brand in brand_list:
        # callback: ord:op:<brand>|<kat>  (max ~30 char, aman)
        cb = f"ord:op:{brand}|{kat}"
        baris.append(InlineKeyboardButton(brand.title(), callback_data=cb))
        if len(baris) == 2:
            tombol.append(baris)
            baris = []
    if baris:
        tombol.append(baris)
    tombol.append([InlineKeyboardButton("🔙 Kembali", callback_data="ord:back:main")])
    return InlineKeyboardMarkup(tombol)


def _keyboard_produk(produk_list: list, brand: str, kat: str) -> InlineKeyboardMarkup:
    """Keyboard daftar produk (1 per baris) + tombol kembali."""
    tombol = []
    for p in produk_list:
        harga = hitung_harga_agen(ambil_harga(p.get("price", {})))
        nama  = p.get("name", p.get("code", ""))
        label = f"{nama} — Rp{harga:,}"
        # callback: ord:p:<kode>|<brand>|<kat>
        cb = f"ord:p:{p.get('code')}|{brand}|{kat}"
        tombol.append([InlineKeyboardButton(label, callback_data=cb)])
    tombol.append([InlineKeyboardButton("🔙 Kembali", callback_data=f"ord:back:op|{brand}|{kat}")])
    return InlineKeyboardMarkup(tombol)


# ══════════════════════════════════════════════════════════════
# FILTER PRODUK BERDASARKAN KATEGORI
# ══════════════════════════════════════════════════════════════

def _filter_produk(semua: list, brand: str, kat: str) -> list:
    """Filter produk berdasarkan brand dan kategori (pulsa/kuota)."""
    hasil = [
        p for p in semua
        if p.get("brand", "").upper() == brand.upper()
        and p.get("status") != "empty"
    ]
    if kat == "pulsa":
        return [p for p in hasil if not is_produk_kuota(p.get("name", ""))]
    if kat == "kuota":
        return [p for p in hasil if is_produk_kuota(p.get("name", ""))]
    return hasil  # PLN & E-Wallet: tampilkan semua


def _brand_tersedia(semua: list, brand_list: list, kat: str) -> list[str]:
    """Kembalikan brand yang punya minimal 1 produk tersedia."""
    aktif = []
    for brand in brand_list:
        produk = _filter_produk(semua, brand, kat)
        if produk:
            aktif.append(brand)
    return aktif


# ══════════════════════════════════════════════════════════════
# /order — Level 1: Pilih Kategori
# ══════════════════════════════════════════════════════════════

async def cmd_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/order — Tampilkan menu kategori pembelian."""
    if not await get_agen_aktif(update):
        return

    await update.message.reply_text(
        "🛒 *Menu Order*\n\nPilih kategori produk:",
        reply_markup=_keyboard_kategori(),
        parse_mode="Markdown"
    )


# ══════════════════════════════════════════════════════════════
# Callback: ord:kat:<kat> — Level 2: Pilih Operator
# ══════════════════════════════════════════════════════════════

async def callback_order_kategori(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Tampilkan tombol operator berdasarkan kategori yang dipilih."""
    query = update.callback_query
    await query.answer()

    kat = query.data.replace("ord:kat:", "")

    brand_map = {
        "pulsa":   PULSA_BRANDS,
        "kuota":   KUOTA_BRANDS,
        "pln":     PLN_BRANDS,
        "ewallet": EWALLET_BRANDS,
    }
    brand_list = brand_map.get(kat, [])

    # Ambil pricelist & filter brand aktif
    result = get_daftar_produk()
    if not result.get("result"):
        await query.edit_message_text("❌ Gagal memuat produk. Coba lagi.")
        return

    semua = result.get("data", [])
    brand_aktif = _brand_tersedia(semua, brand_list, kat)

    if not brand_aktif:
        await query.edit_message_text(
            f"📭 Tidak ada produk tersedia untuk kategori *{KATEGORI_LABEL.get(kat, kat)}*.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Kembali", callback_data="ord:back:main")]
            ])
        )
        return

    label = KATEGORI_LABEL.get(kat, kat.title())
    await query.edit_message_text(
        f"🛒 *{label}*\n\nPilih operator:",
        reply_markup=_keyboard_operator(brand_aktif, kat),
        parse_mode="Markdown"
    )


# ══════════════════════════════════════════════════════════════
# Callback: ord:op:<brand>|<kat> — Level 3: Pilih Produk
# ══════════════════════════════════════════════════════════════

async def callback_order_operator(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Tampilkan daftar produk berdasarkan operator yang dipilih."""
    query = update.callback_query
    await query.answer()

    # Parse: ord:op:<brand>|<kat>
    payload = query.data.replace("ord:op:", "")
    parts   = payload.split("|", 1)
    brand   = parts[0]
    kat     = parts[1] if len(parts) > 1 else "pulsa"

    result = get_daftar_produk()
    if not result.get("result"):
        await query.edit_message_text("❌ Gagal memuat produk. Coba lagi.")
        return

    semua       = result.get("data", [])
    produk_list = _filter_produk(semua, brand, kat)

    if not produk_list:
        await query.edit_message_text(
            f"📭 Tidak ada produk tersedia untuk *{brand.title()}*.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Kembali", callback_data=f"ord:kat:{kat}")]
            ])
        )
        return

    label = KATEGORI_LABEL.get(kat, kat.title())
    try:
        await query.edit_message_text(
            f"🛒 *{label} — {brand.title()}*\n\nPilih produk:",
            reply_markup=_keyboard_produk(produk_list, brand, kat),
            parse_mode="Markdown"
        )
    except Exception:
        # Pesan tidak berubah (edit sama)
        pass


# ══════════════════════════════════════════════════════════════
# Callback: ord:p:<kode>|<brand>|<kat> — Level 4: Input Nomor
# ══════════════════════════════════════════════════════════════

async def callback_order_produk(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Simpan produk yang dipilih dan minta nomor tujuan."""
    query = update.callback_query
    await query.answer()

    # Parse: ord:p:<kode>|<brand>|<kat>
    payload = query.data.replace("ord:p:", "")
    parts   = payload.split("|", 2)
    kode    = parts[0]
    brand   = parts[1] if len(parts) > 1 else ""
    kat     = parts[2] if len(parts) > 2 else ""

    # Simpan state
    context.user_data["step"]          = "order_tunggu_nomor"
    context.user_data["order_kode"]    = kode
    context.user_data["order_brand"]   = brand
    context.user_data["order_kat"]     = kat

    # Ambil info harga
    from vipayment import get_produk_by_kode
    produk     = get_produk_by_kode(kode)
    nama_produk = produk.get("name", kode) if produk else kode
    harga_agen  = hitung_harga_agen(ambil_harga(produk.get("price", {}))) if produk else 0

    # Label input sesuai kategori
    label_input = {
        "pln":     "Nomor ID Pelanggan PLN:",
        "ewallet": "Nomor HP / ID Akun E-Wallet tujuan:",
    }.get(kat, "Nomor HP tujuan:")

    await query.edit_message_text(
        f"📦 *{nama_produk}*\n"
        f"💰 Harga : Rp{harga_agen:,}\n\n"
        f"Ketik *{label_input}*",
        parse_mode="Markdown"
    )


# ══════════════════════════════════════════════════════════════
# Callback: ord:back:<level> — Tombol Kembali
# ══════════════════════════════════════════════════════════════

async def callback_order_back(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle tombol kembali di semua level."""
    query = update.callback_query
    await query.answer()

    # Bersihkan state order jika ada
    context.user_data.pop("step", None)
    context.user_data.pop("order_kode", None)
    context.user_data.pop("order_brand", None)
    context.user_data.pop("order_kat", None)

    payload = query.data.replace("ord:back:", "")
    parts   = payload.split("|", 2)
    level   = parts[0]

    if level == "main":
        # Kembali ke menu kategori
        await query.edit_message_text(
            "🛒 *Menu Order*\n\nPilih kategori produk:",
            reply_markup=_keyboard_kategori(),
            parse_mode="Markdown"
        )

    elif level == "op":
        # Kembali ke pilih operator (level 2)
        # payload: op|<brand>|<kat>  → kita butuh kat saja
        kat   = parts[2] if len(parts) > 2 else parts[1] if len(parts) > 1 else "pulsa"
        brand_map = {
            "pulsa":   PULSA_BRANDS,
            "kuota":   KUOTA_BRANDS,
            "pln":     PLN_BRANDS,
            "ewallet": EWALLET_BRANDS,
        }
        brand_list = brand_map.get(kat, [])

        result = get_daftar_produk()
        semua  = result.get("data", []) if result.get("result") else []
        brand_aktif = _brand_tersedia(semua, brand_list, kat)

        label = KATEGORI_LABEL.get(kat, kat.title())
        await query.edit_message_text(
            f"🛒 *{label}*\n\nPilih operator:",
            reply_markup=_keyboard_operator(brand_aktif, kat),
            parse_mode="Markdown"
        )

    elif level == "prod":
        # Kembali ke daftar produk (level 3)
        # payload: prod|<brand>|<kat>
        brand = parts[1] if len(parts) > 1 else ""
        kat   = parts[2] if len(parts) > 2 else "pulsa"

        result = get_daftar_produk()
        semua  = result.get("data", []) if result.get("result") else []
        produk_list = _filter_produk(semua, brand, kat)

        label = KATEGORI_LABEL.get(kat, kat.title())
        await query.edit_message_text(
            f"🛒 *{label} — {brand.title()}*\n\nPilih produk:",
            reply_markup=_keyboard_produk(produk_list, brand, kat),
            parse_mode="Markdown"
        )


# ══════════════════════════════════════════════════════════════
# Handler Teks: Tangkap Nomor Tujuan
# ══════════════════════════════════════════════════════════════

async def handle_input_order(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Tangkap nomor tujuan setelah agen memilih produk."""
    if context.user_data.get("step") != "order_tunggu_nomor":
        return

    agen = await get_agen_aktif(update)
    if not agen:
        context.user_data.clear()
        return

    no_tujuan   = update.message.text.strip()
    kode_produk = context.user_data.pop("order_kode", None)

    # Bersihkan state
    context.user_data.pop("step", None)
    context.user_data.pop("order_brand", None)
    context.user_data.pop("order_kat", None)

    if not kode_produk:
        await update.message.reply_text("⚠️ Sesi order habis. Mulai ulang dengan /order.")
        return

    await _proses_order(update, context, agen, no_tujuan, kode_produk)
