import csv
import os
from datetime import datetime

import psycopg2
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash


class CursorAdapter:
    """Adapter kecil agar query lama berbentuk tanda tanya cocok dengan PostgreSQL."""
    def __init__(self, cursor):
        self._cursor = cursor

    def execute(self, query, params=None):
        query = query.replace("?", "%s")
        if params is None:
            return self._cursor.execute(query)
        return self._cursor.execute(query, params)

    def executemany(self, query, params_seq):
        query = query.replace("?", "%s")
        return self._cursor.executemany(query, params_seq)

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    @property
    def rowcount(self):
        return self._cursor.rowcount

    def close(self):
        self._cursor.close()


class ConnectionAdapter:
    def __init__(self, connection):
        self._connection = connection

    def cursor(self):
        return CursorAdapter(self._connection.cursor(cursor_factory=RealDictCursor))

    def commit(self):
        self._connection.commit()

    def rollback(self):
        self._connection.rollback()

    def close(self):
        self._connection.close()


def get_connection():
    """Membuka koneksi ke Supabase PostgreSQL melalui DATABASE_URL."""
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL belum diatur. Tambahkan connection string Supabase "
            "pada Environment Variables di Vercel atau file .env lokal."
        )
    connection = psycopg2.connect(database_url, sslmode="require", connect_timeout=10)
    return ConnectionAdapter(connection)


def init_db():
    """Membuat tabel aplikasi pada Supabase PostgreSQL jika belum tersedia."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS Admin (
                id_admin BIGSERIAL PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                nama TEXT NOT NULL
            );
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS Ulasan (
                id_ulasan BIGSERIAL PRIMARY KEY,
                id_admin BIGINT NOT NULL REFERENCES Admin(id_admin) ON DELETE CASCADE,
                nama_pengguna TEXT DEFAULT 'Pengguna Google Play',
                isi_ulasan TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                tanggal_ulasan TEXT NOT NULL,
                label_aktual TEXT CHECK (label_aktual IN ('Positif', 'Negatif'))
            );
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS Hasil_Analisis (
                id_hasil BIGSERIAL PRIMARY KEY,
                id_ulasan BIGINT NOT NULL UNIQUE REFERENCES Ulasan(id_ulasan) ON DELETE CASCADE,
                sentimen TEXT NOT NULL CHECK (sentimen IN ('Positif', 'Negatif')),
                prob_positif DOUBLE PRECISION NOT NULL DEFAULT 0.0,
                prob_negatif DOUBLE PRECISION NOT NULL DEFAULT 0.0,
                hasil_case_folding TEXT DEFAULT '',
                hasil_tokenizing TEXT DEFAULT '',
                hasil_filtering TEXT DEFAULT '',
                hasil_normalisasi TEXT DEFAULT '',
                hasil_stemming TEXT DEFAULT '',
                tanggal_analisis TEXT NOT NULL
            );
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS Evaluasi_Model (
                id_evaluasi BIGSERIAL PRIMARY KEY,
                total_data INTEGER NOT NULL,
                jumlah_latih INTEGER NOT NULL,
                jumlah_uji INTEGER NOT NULL,
                rasio_latih DOUBLE PRECISION NOT NULL,
                tp INTEGER NOT NULL,
                tn INTEGER NOT NULL,
                fp INTEGER NOT NULL,
                fn INTEGER NOT NULL,
                accuracy DOUBLE PRECISION NOT NULL,
                precision_score DOUBLE PRECISION NOT NULL,
                recall_score DOUBLE PRECISION NOT NULL,
                f1_score DOUBLE PRECISION NOT NULL,
                jumlah_fitur_tfidf INTEGER NOT NULL,
                top_kata_positif TEXT DEFAULT '[]',
                top_kata_negatif TEXT DEFAULT '[]',
                tanggal_evaluasi TEXT NOT NULL
            );
        """)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def _sample_reviews():
    """Membaca dataset awal dari CSV yang disertakan dalam project."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "dataset_brimo_google_play.csv")
    reviews = []
    if os.path.exists(csv_path):
        with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                isi = (row.get("content") or "").strip()
                if not isi:
                    continue
                try:
                    rating = min(max(int(float(row.get("score") or 5)), 1), 5)
                except (ValueError, TypeError):
                    rating = 5
                tgl = (row.get("at") or "").strip()[:10] or datetime.now().strftime("%Y-%m-%d")
                nama = (row.get("userName") or "Pengguna Google Play").strip()
                label = "Positif" if rating >= 4 else "Negatif"
                reviews.append({
                    "nama_pengguna": nama,
                    "isi_ulasan": isi,
                    "rating": rating,
                    "tanggal_ulasan": tgl,
                    "label_aktual": label,
                })
    return reviews


def seed_initial_data():
    """Membuat tabel, akun admin awal, dan dataset awal jika tabel ulasan kosong."""
    init_db()
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id_admin FROM Admin WHERE username = ?", ("admin",))
        admin_row = cur.fetchone()
        if not admin_row:
            cur.execute(
                "INSERT INTO Admin (username, password, nama) VALUES (?, ?, ?) RETURNING id_admin",
                ("admin", generate_password_hash("admin123"), "Adrian & Afansyah (Admin)"),
            )
            admin_id = cur.fetchone()["id_admin"]
        else:
            admin_id = admin_row["id_admin"]

        cur.execute("SELECT COUNT(*) AS cnt FROM Ulasan")
        count = cur.fetchone()["cnt"]
        if count == 0:
            reviews = _sample_reviews()
            if reviews:
                cur.executemany(
                    """INSERT INTO Ulasan
                    (id_admin, nama_pengguna, isi_ulasan, rating, tanggal_ulasan, label_aktual)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    [(
                        admin_id, r["nama_pengguna"], r["isi_ulasan"], r["rating"],
                        r["tanggal_ulasan"], r["label_aktual"]
                    ) for r in reviews],
                )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()
