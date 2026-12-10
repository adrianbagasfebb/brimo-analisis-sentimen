# Migrasi SQLite ke Supabase PostgreSQL (Vercel)

Project ini disesuaikan agar memakai PostgreSQL Supabase melalui variabel lingkungan `DATABASE_URL`.

## 1. Buat database Supabase
1. Buat project di https://supabase.com/.
2. Buka **Project Settings → Database → Connection string**.
3. Pilih **Transaction pooler** untuk aplikasi serverless Vercel, lalu salin URI koneksinya.
4. Jangan membagikan URI tersebut karena berisi kredensial database.

## 2. Atur variabel lingkungan di Vercel
1. Buka project di Vercel → **Settings → Environment Variables**.
2. Tambahkan nama `DATABASE_URL`.
3. Isi nilainya dengan URI Supabase yang disalin tadi.
4. Aktifkan untuk Production (dan Preview bila diperlukan), lalu simpan.
5. Lakukan redeploy setelah variabel ditambahkan.

Untuk lokal, atur `DATABASE_URL` di environment terminal sebelum menjalankan Flask. Jangan commit file `.env` yang berisi password.

## 3. Jalankan dan verifikasi
Saat aplikasi berjalan, `database.py` membuat tabel `Admin`, `Ulasan`, `Hasil_Analisis`, dan `Evaluasi_Model` jika belum ada. Aplikasi juga membuat akun awal `admin` jika belum tersedia.

**Penting:** akun awal memakai password default `admin123` seperti project sebelumnya. Setelah deployment, segera ubah password admin.

## 4. Data SQLite lama
Kode ini membuat tabel PostgreSQL baru dan memuat dataset awal dari `dataset_brimo_google_play.csv` jika tabel ulasan kosong. Data tambahan dan riwayat analisis di `brimo_sentiment.db` tidak otomatis disalin. Cadangkan dan migrasikan data lama secara terpisah jika ingin mempertahankannya.

## 5. Keamanan
- Jangan memasukkan `DATABASE_URL` ke kode sumber atau repository GitHub.
- Koneksi database dilakukan dari backend Python, bukan browser.
- Simpan SQLite lokal sebagai cadangan saja; jangan mengandalkannya di Vercel.
