import csv
import io
import os
from datetime import datetime
from functools import wraps
from typing import Optional

from flask import (
    Flask,
    Response,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from database import seed_initial_data
from models import Admin, HasilAnalisis, ProsesAnalisis, Ulasan

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "brimo-naive-bayes-unpam-2026-secret")

# Inisialisasi database, dataset awal, dan model Naïve Bayes saat startup
seed_initial_data()
ProsesAnalisis.ensure_initialized()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "admin_id" not in session:
            flash("Silakan login sebagai Admin untuk mengakses halaman pengelolaan.", "warning")
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)

    return decorated


@app.context_processor
def inject_globals():
    admin_user = None
    if "admin_id" in session:
        admin_user = {
            "id": session.get("admin_id"),
            "username": session.get("admin_username"),
            "nama": session.get("admin_nama"),
        }
    return {
        "current_admin": admin_user,
        "app_year": 2026,
    }


@app.route("/")
def dashboard():
    """Halaman Dashboard Publik: Statistik sentimen, grafik distribusi, tren, dan ringkasan evaluasi model."""
    stats = HasilAnalisis.get_dashboard_stats()
    evaluation = ProsesAnalisis.get_latest_evaluation()
    recent_reviews = Ulasan.get_all(limit=6, offset=0)
    return render_template(
        "dashboard.html",
        active_page="dashboard",
        stats=stats,
        evaluation=evaluation,
        recent_reviews=recent_reviews,
    )


@app.route("/ulasan")
def ulasan():
    """Halaman Data Ulasan & Hasil Klasifikasi Sentimen (dengan filter, pencarian, dan detail preprocessing)."""
    search = request.args.get("q", "").strip()
    sentimen = request.args.get("sentimen", "").strip()
    rating_raw = request.args.get("rating", "").strip()
    page = max(1, request.args.get("page", 1, type=int))
    per_page = 12

    rating: Optional[int] = int(rating_raw) if rating_raw.isdigit() and 1 <= int(rating_raw) <= 5 else None

    total_filtered = Ulasan.count_filtered(search=search, sentimen=sentimen, rating=rating)
    total_pages = max(1, (total_filtered + per_page - 1) // per_page)
    page = min(page, total_pages)
    offset = (page - 1) * per_page

    reviews = Ulasan.get_all(
        search=search,
        sentimen=sentimen,
        rating=rating,
        limit=per_page,
        offset=offset,
    )
    stats = HasilAnalisis.get_dashboard_stats()

    return render_template(
        "ulasan.html",
        active_page="ulasan",
        reviews=reviews,
        stats=stats,
        search=search,
        sentimen=sentimen,
        rating=rating_raw,
        page=page,
        total_pages=total_pages,
        total_filtered=total_filtered,
    )


@app.route("/evaluasi")
def evaluasi():
    """Halaman Evaluasi Model (Confusion Matrix, metrik, bobot kata TF-IDF) & Simulasi Prediksi Live."""
    ProsesAnalisis.ensure_initialized()
    evaluation = ProsesAnalisis.get_latest_evaluation()
    stats = HasilAnalisis.get_dashboard_stats()

    # Contoh D1 & D2 dari Bab 3.5.1 sebagai default simulasi cepat
    sample_d1 = ProsesAnalisis.predict_single_text("Aplikasi mudah digunakan")
    sample_d2 = ProsesAnalisis.predict_single_text("Aplikasi sering error")

    return render_template(
        "evaluasi.html",
        active_page="evaluasi",
        evaluation=evaluation,
        stats=stats,
        sample_d1=sample_d1,
        sample_d2=sample_d2,
    )


@app.route("/api/simulate", methods=["POST"])
def api_simulate():
    """API untuk menguji kalimat ulasan secara langsung dengan Preprocessing -> TF-IDF -> Naïve Bayes."""
    payload = request.get_json(silent=True) or {}
    text = (payload.get("text") or "").strip()
    if not text:
        return jsonify({"error": "Teks ulasan tidak boleh kosong."}), 400
    result = ProsesAnalisis.predict_single_text(text)
    return jsonify(result)


@app.route("/login", methods=["GET", "POST"])
def login():
    """Halaman Login Admin (Bab 3.4.1)."""
    if "admin_id" in session:
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = Admin.authenticate(username, password)
        if admin:
            session["admin_id"] = admin.id_admin
            session["admin_username"] = admin.username
            session["admin_nama"] = admin.nama
            flash(f"Selamat datang, {admin.nama}.", "success")
            next_url = request.args.get("next") or url_for("admin_dashboard")
            return redirect(next_url)
        flash("Username atau password salah. Gunakan akun admin yang terdaftar.", "danger")

    return render_template("login.html", active_page="login")


@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah keluar dari sesi Admin.", "info")
    return redirect(url_for("dashboard"))


@app.route("/admin")
@login_required
def admin_dashboard():
    """Halaman Dashboard Admin: Kelola data ulasan, upload CSV, dan jalankan proses analisis Naïve Bayes."""
    search = request.args.get("q", "").strip()
    sentimen = request.args.get("sentimen", "").strip()
    page = max(1, request.args.get("page", 1, type=int))
    per_page = 10

    total_filtered = Ulasan.count_filtered(search=search, sentimen=sentimen)
    total_pages = max(1, (total_filtered + per_page - 1) // per_page)
    page = min(page, total_pages)
    offset = (page - 1) * per_page

    reviews = Ulasan.get_all(search=search, sentimen=sentimen, limit=per_page, offset=offset)
    stats = HasilAnalisis.get_dashboard_stats()
    evaluation = ProsesAnalisis.get_latest_evaluation()

    return render_template(
        "admin.html",
        active_page="admin",
        reviews=reviews,
        stats=stats,
        evaluation=evaluation,
        search=search,
        sentimen=sentimen,
        page=page,
        total_pages=total_pages,
        total_filtered=total_filtered,
        today=datetime.now().strftime("%Y-%m-%d"),
    )


@app.route("/admin/ulasan/add", methods=["POST"])
@login_required
def admin_add_ulasan():
    isi_ulasan = request.form.get("isi_ulasan", "").strip()
    nama_pengguna = request.form.get("nama_pengguna", "Pengguna Google Play").strip()
    rating = request.form.get("rating", 5, type=int)
    tanggal_ulasan = request.form.get("tanggal_ulasan", datetime.now().strftime("%Y-%m-%d")).strip()
    label_aktual = request.form.get("label_aktual", "").strip()

    if not isi_ulasan:
        flash("Isi ulasan tidak boleh kosong.", "danger")
        return redirect(url_for("admin_dashboard"))

    rating = min(max(rating, 1), 5)
    Ulasan.create(
        id_admin=session["admin_id"],
        isi_ulasan=isi_ulasan,
        rating=rating,
        tanggal_ulasan=tanggal_ulasan or datetime.now().strftime("%Y-%m-%d"),
        nama_pengguna=nama_pengguna,
        label_aktual=label_aktual if label_aktual in ("Positif", "Negatif") else None,
    )
    # Jalankan ulang analisis otomatis agar data baru langsung terklasifikasi dan metrik terupdate
    ProsesAnalisis.run_full_pipeline(train_ratio=0.8)
    flash("Data ulasan berhasil ditambahkan dan langsung dianalisis dengan Naïve Bayes.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/ulasan/edit/<int:id_ulasan>", methods=["POST"])
@login_required
def admin_edit_ulasan(id_ulasan: int):
    isi_ulasan = request.form.get("isi_ulasan", "").strip()
    nama_pengguna = request.form.get("nama_pengguna", "Pengguna Google Play").strip()
    rating = request.form.get("rating", 5, type=int)
    tanggal_ulasan = request.form.get("tanggal_ulasan", datetime.now().strftime("%Y-%m-%d")).strip()
    label_aktual = request.form.get("label_aktual", "").strip()

    if not isi_ulasan:
        flash("Isi ulasan tidak boleh kosong.", "danger")
        return redirect(url_for("admin_dashboard"))

    rating = min(max(rating, 1), 5)
    Ulasan.update(
        id_ulasan=id_ulasan,
        isi_ulasan=isi_ulasan,
        rating=rating,
        tanggal_ulasan=tanggal_ulasan or datetime.now().strftime("%Y-%m-%d"),
        nama_pengguna=nama_pengguna,
        label_aktual=label_aktual if label_aktual in ("Positif", "Negatif") else None,
    )
    ProsesAnalisis.run_full_pipeline(train_ratio=0.8)
    flash("Data ulasan berhasil diperbarui dan model dievaluasi ulang.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/ulasan/delete/<int:id_ulasan>", methods=["POST"])
@login_required
def admin_delete_ulasan(id_ulasan: int):
    Ulasan.delete(id_ulasan)
    if Ulasan.count_filtered() > 0:
        ProsesAnalisis.run_full_pipeline(train_ratio=0.8)
    flash("Data ulasan berhasil dihapus.", "info")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/ulasan/upload", methods=["POST"])
@login_required
def admin_upload_csv():
    file = request.files.get("csv_file")
    if not file or not file.filename:
        flash("Pilih file CSV terlebih dahulu.", "danger")
        return redirect(url_for("admin_dashboard"))

    try:
        raw_bytes = file.read()
        text_stream = io.StringIO(raw_bytes.decode("utf-8-sig"))
        reader = csv.DictReader(text_stream)
        if not reader.fieldnames:
            flash("Format file CSV tidak valid atau kosong.", "danger")
            return redirect(url_for("admin_dashboard"))

        # Normalisasi header kolom agar fleksibel (misal: isi_ulasan / ulasan / content / review)
        field_map = {f.strip().lower(): f for f in reader.fieldnames}
        text_col = (
            field_map.get("isi_ulasan")
            or field_map.get("ulasan")
            or field_map.get("content")
            or field_map.get("review")
            or field_map.get("komentar")
        )
        if not text_col:
            flash("CSV wajib memiliki kolom 'isi_ulasan' (atau 'ulasan' / 'content' / 'review').", "danger")
            return redirect(url_for("admin_dashboard"))

        rating_col = field_map.get("rating") or field_map.get("score")
        date_col = field_map.get("tanggal_ulasan") or field_map.get("tanggal") or field_map.get("at")
        user_col = field_map.get("nama_pengguna") or field_map.get("username") or field_map.get("user")
        label_col = field_map.get("label_aktual") or field_map.get("sentimen") or field_map.get("label")

        inserted = 0
        for row in reader:
            isi = (row.get(text_col) or "").strip()
            if not isi:
                continue
            rating_val = 5
            if rating_col and row.get(rating_col):
                try:
                    rating_val = min(max(int(float(row[rating_col])), 1), 5)
                except ValueError:
                    rating_val = 5
            tgl_val = (row.get(date_col) or "").strip()[:10] if date_col else ""
            if not tgl_val:
                tgl_val = datetime.now().strftime("%Y-%m-%d")
            nama_val = (row.get(user_col) or "Pengguna Google Play").strip() if user_col else "Pengguna Google Play"
            lbl_val = (row.get(label_col) or "").strip().capitalize() if label_col else ""
            if lbl_val not in ("Positif", "Negatif"):
                lbl_val = "Positif" if rating_val >= 4 else "Negatif"

            Ulasan.create(
                id_admin=session["admin_id"],
                isi_ulasan=isi,
                rating=rating_val,
                tanggal_ulasan=tgl_val,
                nama_pengguna=nama_val,
                label_aktual=lbl_val,
            )
            inserted += 1

        if inserted > 0:
            ProsesAnalisis.run_full_pipeline(train_ratio=0.8)
            flash(f"Berhasil mengimpor {inserted} ulasan dari CSV dan menjalankan klasifikasi Naïve Bayes.", "success")
        else:
            flash("Tidak ada baris ulasan valid yang dapat diimpor.", "warning")
    except Exception as exc:
        flash(f"Gagal memproses file CSV: {exc}", "danger")

    return redirect(url_for("admin_dashboard"))


@app.route("/admin/analisis/run", methods=["POST"])
@login_required
def admin_run_analysis():
    train_ratio = request.form.get("train_ratio", 0.8, type=float)
    try:
        result = ProsesAnalisis.run_full_pipeline(train_ratio=train_ratio)
        acc_pct = round(result["accuracy"] * 100, 2)
        flash(
            f"Pipeline Preprocessing, TF-IDF & Naïve Bayes selesai! Akurasi Confusion Matrix: {acc_pct}% "
            f"(Data Latih: {result['jumlah_latih']}, Data Uji: {result['jumlah_uji']}).",
            "success",
        )
    except Exception as exc:
        flash(f"Gagal menjalankan analisis: {exc}", "danger")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/export/csv")
@login_required
def admin_export_csv():
    rows = Ulasan.get_all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "id_ulasan",
        "nama_pengguna",
        "isi_ulasan",
        "rating",
        "tanggal_ulasan",
        "label_aktual",
        "sentimen_prediksi",
        "prob_positif",
        "prob_negatif",
        "hasil_stemming",
        "tanggal_analisis",
    ])
    for r in rows:
        writer.writerow([
            r["id_ulasan"],
            r["nama_pengguna"],
            r["isi_ulasan"],
            r["rating"],
            r["tanggal_ulasan"],
            r["label_aktual"],
            r["sentimen"] or "",
            r["prob_positif"] or 0,
            r["prob_negatif"] or 0,
            r["hasil_stemming"] or "",
            r["tanggal_analisis"] or "",
        ])

    csv_data = "\ufeff" + output.getvalue()
    return Response(
        csv_data,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=hasil_analisis_sentimen_brimo.csv"},
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
