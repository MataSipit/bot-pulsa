# =============================================================
# vipayment.py — Integrasi VIPayment API (Prepaid)
# =============================================================

import hashlib
import httpx
from config import VIP_API_ID, VIP_API_KEY, VIP_API_URL, MARGIN_ADMIN


# ── Signature & POST ─────────────────────────────────────────

def _buat_sign() -> str:
    """md5(API_ID + API_KEY)"""
    return hashlib.md5((VIP_API_ID + VIP_API_KEY).encode()).hexdigest()


def _post(payload: dict) -> dict:
    """POST ke VIPayment API. key & sign di-inject otomatis."""
    payload["key"]  = VIP_API_KEY
    payload["sign"] = _buat_sign()
    try:
        r = httpx.post(VIP_API_URL, data=payload, timeout=30)
        r.raise_for_status()
        return r.json()
    except httpx.TimeoutException:
        return {"result": False, "message": "Timeout ke VIPayment API"}
    except httpx.HTTPStatusError as e:
        return {"result": False, "message": f"HTTP error: {e.response.status_code}"}
    except Exception as e:
        return {"result": False, "message": f"Error: {str(e)}"}


# ── Harga ─────────────────────────────────────────────────────

def ambil_harga(price_obj: dict) -> int:
    """Ambil harga terbaik: special → premium → basic"""
    if isinstance(price_obj, dict):
        return int(
            price_obj.get("special")
            or price_obj.get("premium")
            or price_obj.get("basic")
            or 0
        )
    return int(price_obj or 0)


def hitung_harga_agen(harga_vip: int) -> int:
    """Harga jual ke agen = harga VIPayment + margin admin."""
    return harga_vip + MARGIN_ADMIN


# ══════════════════════════════════════════════════════════════
# PRICELIST
# ══════════════════════════════════════════════════════════════

def get_daftar_produk(filter_type: str = None, filter_value: str = None) -> dict:
    """Ambil semua layanan aktif. Bisa difilter by type/brand."""
    payload = {"type": "services"}
    if filter_type and filter_value:
        payload["filter_type"]  = filter_type
        payload["filter_value"] = filter_value
    return _post(payload)


def get_produk_by_kode(kode: str) -> dict | None:
    """Cari satu produk berdasarkan kode. Return None jika tidak ditemukan."""
    result = get_daftar_produk()
    if not result.get("result"):
        return None
    for p in result.get("data", []):
        if p.get("code", "").lower() == kode.lower():
            return p
    return None


# ══════════════════════════════════════════════════════════════
# ORDER
# ══════════════════════════════════════════════════════════════

def beli_produk(ref_id: str, kode_produk: str, no_tujuan: str) -> dict:
    """Kirim order ke VIPayment."""
    return _post({
        "type":    "order",
        "service": kode_produk,
        "data_no": no_tujuan,
        "ref_id":  ref_id,
    })


def cek_status_order(trxid: str = None, ref_id: str = None) -> dict:
    """Cek status transaksi via trxid atau ref_id."""
    payload = {"type": "status"}
    if trxid:
        payload["trxid"] = trxid
    elif ref_id:
        payload["trxid"] = ref_id
    return _post(payload)


# ── Normalisasi Status ────────────────────────────────────────

def normalize_status(status_vip: str) -> str:
    """Konversi status VIPayment → status internal bot."""
    return {
        "waiting": "pending",
        "process": "pending",
        "success": "sukses",
        "failed":  "gagal",
    }.get((status_vip or "").lower(), "pending")