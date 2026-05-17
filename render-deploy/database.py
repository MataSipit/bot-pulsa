# =============================================================
# database.py — Manajemen Database SQLite Bot Pulsa
# =============================================================

import sqlite3
from contextlib import closing
from datetime import datetime

from config import DATABASE_PATH


# ── Koneksi ───────────────────────────────────────────────────

def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ── Inisialisasi Tabel ────────────────────────────────────────

def init_db() -> None:
    """Buat tabel agen dan transaksi kalau belum ada."""
    with closing(get_connection()) as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS agen (
                telegram_id  INTEGER PRIMARY KEY,
                username     TEXT    NOT NULL,
                nama         TEXT    NOT NULL DEFAULT '',
                no_hp        TEXT    NOT NULL DEFAULT '',
                alamat       TEXT    NOT NULL DEFAULT '',
                saldo        INTEGER NOT NULL DEFAULT 0,
                status       TEXT    NOT NULL DEFAULT 'aktif',
                tgl_daftar   TEXT    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS transaksi (
                ref_id          TEXT    PRIMARY KEY,
                agen_id         INTEGER NOT NULL,
                produk          TEXT    NOT NULL,
                no_tujuan       TEXT    NOT NULL,
                harga           INTEGER NOT NULL,
                status          TEXT    NOT NULL DEFAULT 'pending',
                tgl_transaksi   TEXT    NOT NULL,
                FOREIGN KEY (agen_id) REFERENCES agen(telegram_id)
            );
        """)
        conn.commit()


# ══════════════════════════════════════════════════════════════
# FUNGSI AGEN
# ══════════════════════════════════════════════════════════════

def tambah_agen(
    telegram_id: int,
    username: str,
    nama: str = "",
    no_hp: str = "",
    alamat: str = "",
) -> bool:
    """Daftarkan agen baru. Return True jika berhasil, False jika sudah ada."""
    try:
        with closing(get_connection()) as conn:
            conn.execute(
                "INSERT INTO agen "
                "(telegram_id, username, nama, no_hp, alamat, saldo, status, tgl_daftar) "
                "VALUES (?, ?, ?, ?, ?, 0, 'aktif', ?)",
                (
                    telegram_id, username, nama, no_hp, alamat,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                )
            )
            conn.commit()
            return True
    except sqlite3.IntegrityError:
        return False


def get_agen(telegram_id: int) -> sqlite3.Row | None:
    with closing(get_connection()) as conn:
        return conn.execute(
            "SELECT * FROM agen WHERE telegram_id = ?", (telegram_id,)
        ).fetchone()


def get_agen_by_username(username: str) -> sqlite3.Row | None:
    with closing(get_connection()) as conn:
        return conn.execute(
            "SELECT * FROM agen WHERE LOWER(username) = LOWER(?)",
            (username.lstrip("@"),)
        ).fetchone()


def get_semua_agen() -> list[sqlite3.Row]:
    with closing(get_connection()) as conn:
        return conn.execute(
            "SELECT * FROM agen ORDER BY tgl_daftar DESC"
        ).fetchall()


def get_semua_agen_aktif() -> list[sqlite3.Row]:
    with closing(get_connection()) as conn:
        return conn.execute(
            "SELECT * FROM agen WHERE status = 'aktif'"
        ).fetchall()


def update_status_agen(telegram_id: int, status: str) -> bool:
    with closing(get_connection()) as conn:
        cur = conn.execute(
            "UPDATE agen SET status = ? WHERE telegram_id = ?",
            (status, telegram_id)
        )
        conn.commit()
        return cur.rowcount > 0


def hapus_agen(telegram_id: int) -> bool:
    with closing(get_connection()) as conn:
        cur = conn.execute(
            "DELETE FROM agen WHERE telegram_id = ?", (telegram_id,)
        )
        conn.commit()
        return cur.rowcount > 0


def tambah_saldo(telegram_id: int, jumlah: int) -> bool:
    with closing(get_connection()) as conn:
        cur = conn.execute(
            "UPDATE agen SET saldo = saldo + ? WHERE telegram_id = ?",
            (jumlah, telegram_id)
        )
        conn.commit()
        return cur.rowcount > 0


def kurangi_saldo(telegram_id: int, jumlah: int) -> bool:
    """Kurangi saldo, hanya jika mencukupi (tidak bisa minus)."""
    with closing(get_connection()) as conn:
        cur = conn.execute(
            "UPDATE agen SET saldo = saldo - ? "
            "WHERE telegram_id = ? AND saldo >= ?",
            (jumlah, telegram_id, jumlah)
        )
        conn.commit()
        return cur.rowcount > 0


# ══════════════════════════════════════════════════════════════
# FUNGSI TRANSAKSI
# ══════════════════════════════════════════════════════════════

def simpan_transaksi(
    ref_id: str,
    agen_id: int,
    produk: str,
    no_tujuan: str,
    harga: int,
    status: str,
) -> bool:
    try:
        with closing(get_connection()) as conn:
            conn.execute(
                "INSERT INTO transaksi "
                "(ref_id, agen_id, produk, no_tujuan, harga, status, tgl_transaksi) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    ref_id, agen_id, produk, no_tujuan, harga, status,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                )
            )
            conn.commit()
            return True
    except sqlite3.IntegrityError:
        return False


def update_status_transaksi(ref_id: str, status: str) -> bool:
    with closing(get_connection()) as conn:
        cur = conn.execute(
            "UPDATE transaksi SET status = ? WHERE ref_id = ?",
            (status, ref_id)
        )
        conn.commit()
        return cur.rowcount > 0


def get_transaksi(ref_id: str) -> sqlite3.Row | None:
    with closing(get_connection()) as conn:
        return conn.execute(
            "SELECT * FROM transaksi WHERE ref_id = ?", (ref_id,)
        ).fetchone()


def get_riwayat_agen(agen_id: int, limit: int = 10) -> list[sqlite3.Row]:
    with closing(get_connection()) as conn:
        return conn.execute(
            "SELECT * FROM transaksi WHERE agen_id = ? "
            "ORDER BY tgl_transaksi DESC LIMIT ?",
            (agen_id, limit)
        ).fetchall()


def get_transaksi_hari_ini() -> list[sqlite3.Row]:
    today = datetime.now().strftime("%Y-%m-%d")
    with closing(get_connection()) as conn:
        return conn.execute(
            "SELECT * FROM transaksi WHERE tgl_transaksi LIKE ? "
            "ORDER BY tgl_transaksi DESC",
            (f"{today}%",)
        ).fetchall()


def get_transaksi_minggu_ini() -> list[sqlite3.Row]:
    with closing(get_connection()) as conn:
        return conn.execute(
            "SELECT * FROM transaksi "
            "WHERE tgl_transaksi >= datetime('now', '-7 days') "
            "ORDER BY tgl_transaksi DESC"
        ).fetchall()