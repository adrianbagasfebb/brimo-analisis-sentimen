import json
from datetime import datetime
from typing import Any, Dict, List, Optional
import numpy as np
from werkzeug.security import check_password_hash

from database import get_connection
from nlp_engine import (
    MultinomialNaiveBayesCustom,
    TfidfVectorizerCustom,
    compute_confusion_matrix,
    preprocess_text,
    stratified_split,
)


class Admin:
    """Kelas Admin sesuai Class Diagram (Bab 3.3.4) untuk mengelola akses sistem."""

    def __init__(self, id_admin: int, username: str, nama: str):
        self.id_admin = id_admin
        self.username = username
        self.nama = nama

    @staticmethod
    def authenticate(username: str, password: str) -> Optional["Admin"]:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM Admin WHERE username = ?", (username.strip(),))
        row = cur.fetchone()
        conn.close()

        if row and check_password_hash(row["password"], password):
            return Admin(row["id_admin"], row["username"], row["nama"])
        return None

    @staticmethod
    def get_by_id(id_admin: int) -> Optional["Admin"]:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id_admin, username, nama FROM Admin WHERE id_admin = ?", (id_admin,))
        row = cur.fetchone()
        conn.close()
        if row:
            return Admin(row["id_admin"], row["username"], row["nama"])
        return None


class Ulasan:
    """Kelas Ulasan sesuai Class Diagram (Bab 3.3.4) untuk menampung data komentar pengguna BRImo."""

    @staticmethod
    def get_all(
        search: str = "",
        sentimen: str = "",
        rating: Optional[int] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        conn = get_connection()
        cur = conn.cursor()

        query = """
            SELECT
                u.id_ulasan,
                u.id_admin,
                u.nama_pengguna,
                u.isi_ulasan,
                u.rating,
                u.tanggal_ulasan,
                u.label_aktual,
                h.id_hasil,
                h.sentimen,
                h.prob_positif,
                h.prob_negatif,
                h.hasil_case_folding,
                h.hasil_tokenizing,
                h.hasil_filtering,
                h.hasil_normalisasi,
                h.hasil_stemming,
                h.tanggal_analisis
            FROM Ulasan u
            LEFT JOIN Hasil_Analisis h ON u.id_ulasan = h.id_ulasan
            WHERE 1=1
        """
        params: List[Any] = []

        if search:
            query += " AND (u.isi_ulasan LIKE ? OR u.nama_pengguna LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like])

        if sentimen in ("Positif", "Negatif"):
            query += " AND h.sentimen = ?"
            params.append(sentimen)

        if rating is not None and 1 <= rating <= 5:
            query += " AND u.rating = ?"
            params.append(rating)

        query += " ORDER BY u.tanggal_ulasan DESC, u.id_ulasan DESC"

        if limit is not None:
            query += " LIMIT ? OFFSET ?"
            params.extend([limit, offset])

        cur.execute(query, params)
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def count_filtered(search: str = "", sentimen: str = "", rating: Optional[int] = None) -> int:
        conn = get_connection()
        cur = conn.cursor()
        query = """
            SELECT COUNT(*) AS cnt
            FROM Ulasan u
            LEFT JOIN Hasil_Analisis h ON u.id_ulasan = h.id_ulasan
            WHERE 1=1
        """
        params: List[Any] = []
        if search:
            query += " AND (u.isi_ulasan LIKE ? OR u.nama_pengguna LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like])
        if sentimen in ("Positif", "Negatif"):
            query += " AND h.sentimen = ?"
            params.append(sentimen)
        if rating is not None and 1 <= rating <= 5:
            query += " AND u.rating = ?"
            params.append(rating)

        cur.execute(query, params)
        cnt = cur.fetchone()["cnt"]
        conn.close()
        return cnt

    @staticmethod
    def create(
        id_admin: int,
        isi_ulasan: str,
        rating: int,
        tanggal_ulasan: str,
        nama_pengguna: str = "Pengguna Google Play",
        label_aktual: Optional[str] = None,
    ) -> int:
        if label_aktual not in ("Positif", "Negatif"):
            label_aktual = "Positif" if rating >= 4 else "Negatif"

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO Ulasan (id_admin, nama_pengguna, isi_ulasan, rating, tanggal_ulasan, label_aktual)
            VALUES (?, ?, ?, ?, ?, ?) RETURNING id_ulasan
            """,
            (id_admin, nama_pengguna.strip() or "Pengguna Google Play", isi_ulasan.strip(), int(rating), tanggal_ulasan, label_aktual),
        )
        new_id = cur.fetchone()["id_ulasan"]
        conn.commit()
        conn.close()
        return new_id

    @staticmethod
    def update(
        id_ulasan: int,
        isi_ulasan: str,
        rating: int,
        tanggal_ulasan: str,
        nama_pengguna: str,
        label_aktual: Optional[str] = None,
    ) -> None:
        if label_aktual not in ("Positif", "Negatif"):
            label_aktual = "Positif" if rating >= 4 else "Negatif"

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE Ulasan
            SET nama_pengguna = ?, isi_ulasan = ?, rating = ?, tanggal_ulasan = ?, label_aktual = ?
            WHERE id_ulasan = ?
            """,
            (nama_pengguna.strip() or "Pengguna Google Play", isi_ulasan.strip(), int(rating), tanggal_ulasan, label_aktual, id_ulasan),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def delete(id_ulasan: int) -> None:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM Ulasan WHERE id_ulasan = ?", (id_ulasan,))
        conn.commit()
        conn.close()


class HasilAnalisis:
    """Kelas HasilAnalisis sesuai Class Diagram (Bab 3.3.4) untuk menyimpan & menyajikan statistik sentimen."""

    @staticmethod
    def get_dashboard_stats() -> Dict[str, Any]:
        conn = get_connection()
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) AS total FROM Ulasan")
        total_ulasan = cur.fetchone()["total"]

        cur.execute("""
            SELECT
                SUM(CASE WHEN sentimen = 'Positif' THEN 1 ELSE 0 END) AS positif,
                SUM(CASE WHEN sentimen = 'Negatif' THEN 1 ELSE 0 END) AS negatif,
                COUNT(*) AS terklasifikasi
            FROM Hasil_Analisis
        """)
        s_row = cur.fetchone()
        positif = s_row["positif"] or 0
        negatif = s_row["negatif"] or 0
        terklasifikasi = s_row["terklasifikasi"] or 0

        persen_positif = round((positif / terklasifikasi) * 100, 1) if terklasifikasi else 0.0
        persen_negatif = round((negatif / terklasifikasi) * 100, 1) if terklasifikasi else 0.0

        # Distribusi berdasarkan rating (1-5)
        cur.execute("""
            SELECT
                u.rating,
                COUNT(*) AS total,
                SUM(CASE WHEN h.sentimen = 'Positif' THEN 1 ELSE 0 END) AS positif,
                SUM(CASE WHEN h.sentimen = 'Negatif' THEN 1 ELSE 0 END) AS negatif
            FROM Ulasan u
            LEFT JOIN Hasil_Analisis h ON u.id_ulasan = h.id_ulasan
            GROUP BY u.rating
            ORDER BY u.rating ASC
        """)
        rating_dist = [dict(r) for r in cur.fetchall()]

        # Tren sentimen per bulan (atau per tanggal jika seluruh data berasal dari bulan yang sama)
        cur.execute("""
            SELECT
                substr(u.tanggal_ulasan, 1, 7) AS bulan,
                SUM(CASE WHEN h.sentimen = 'Positif' THEN 1 ELSE 0 END) AS positif,
                SUM(CASE WHEN h.sentimen = 'Negatif' THEN 1 ELSE 0 END) AS negatif
            FROM Ulasan u
            INNER JOIN Hasil_Analisis h ON u.id_ulasan = h.id_ulasan
            GROUP BY substr(u.tanggal_ulasan, 1, 7)
            ORDER BY bulan ASC
        """)
        monthly_trend = [dict(r) for r in cur.fetchall()]
        if len(monthly_trend) <= 1:
            cur.execute("""
                SELECT
                    u.tanggal_ulasan AS bulan,
                    SUM(CASE WHEN h.sentimen = 'Positif' THEN 1 ELSE 0 END) AS positif,
                    SUM(CASE WHEN h.sentimen = 'Negatif' THEN 1 ELSE 0 END) AS negatif
                FROM Ulasan u
                INNER JOIN Hasil_Analisis h ON u.id_ulasan = h.id_ulasan
                GROUP BY u.tanggal_ulasan
                ORDER BY bulan ASC
            """)
            daily_trend = [dict(r) for r in cur.fetchall()]
            if daily_trend:
                monthly_trend = daily_trend

        # Rata-rata rating
        cur.execute("SELECT AVG(rating) AS avg_rating FROM Ulasan")
        avg_rating_val = cur.fetchone()["avg_rating"]
        avg_rating = round(avg_rating_val, 2) if avg_rating_val is not None else 0.0

        conn.close()
        return {
            "total_ulasan": total_ulasan,
            "terklasifikasi": terklasifikasi,
            "positif": positif,
            "negatif": negatif,
            "persen_positif": persen_positif,
            "persen_negatif": persen_negatif,
            "avg_rating": avg_rating,
            "rating_dist": rating_dist,
            "monthly_trend": monthly_trend,
        }


class ProsesAnalisis:
    """
    Kelas ProsesAnalisis sesuai Class Diagram (Bab 3.3.4):
    Menangani tahapan preprocessing, pembobotan TF-IDF, pelatihan & prediksi Naïve Bayes,
    serta evaluasi Confusion Matrix.
    """

    _cached_vectorizer: Optional[TfidfVectorizerCustom] = None
    _cached_classifier: Optional[MultinomialNaiveBayesCustom] = None

    @classmethod
    def ensure_initialized(cls) -> None:
        """Memastikan analisis awal telah dijalankan apabila Hasil_Analisis atau Evaluasi_Model masih kosong."""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) AS cnt FROM Hasil_Analisis")
        hasil_cnt = cur.fetchone()["cnt"]
        cur.execute("SELECT COUNT(*) AS cnt FROM Evaluasi_Model")
        eval_cnt = cur.fetchone()["cnt"]
        conn.close()

        if hasil_cnt == 0 or eval_cnt == 0:
            cls.run_full_pipeline(train_ratio=0.8)
        elif cls._cached_vectorizer is None or cls._cached_classifier is None:
            cls._fit_in_memory_model()

    @classmethod
    def _fit_in_memory_model(cls) -> None:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT isi_ulasan, rating, label_aktual FROM Ulasan")
        rows = cur.fetchall()
        conn.close()

        if not rows:
            return

        tokenized = []
        labels = []
        for r in rows:
            prep = preprocess_text(r["isi_ulasan"])
            tokenized.append(prep["stemming"])
            lbl = r["label_aktual"] or ("Positif" if r["rating"] >= 4 else "Negatif")
            labels.append(lbl)

        vec = TfidfVectorizerCustom(min_df=1, max_features=2000)
        X = vec.fit_transform(tokenized)
        clf = MultinomialNaiveBayesCustom(alpha=1.0)
        clf.fit(X, labels)

        cls._cached_vectorizer = vec
        cls._cached_classifier = clf

    @classmethod
    def run_full_pipeline(cls, train_ratio: float = 0.8) -> Dict[str, Any]:
        """
        Menjalankan alur lengkap CRISP-DM (Data Preparation -> Modeling -> Evaluation):
        1. Preprocessing 5 tahap pada seluruh ulasan
        2. Pembagian data latih & uji secara stratified
        3. Pembobotan TF-IDF pada data latih & uji
        4. Pelatihan Naïve Bayes & evaluasi Confusion Matrix pada data uji
        5. Pelatihan final & penyimpanan hasil klasifikasi seluruh ulasan ke Hasil_Analisis
        """
        train_ratio = min(max(float(train_ratio), 0.5), 0.9)
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM Ulasan ORDER BY id_ulasan ASC")
        rows = [dict(r) for r in cur.fetchall()]

        if not rows:
            conn.close()
            raise ValueError("Dataset ulasan kosong. Tambahkan data ulasan terlebih dahulu.")

        preps = [preprocess_text(r["isi_ulasan"]) for r in rows]
        tokenized_docs = [p["stemming"] for p in preps]
        actual_labels = [
            r["label_aktual"] if r["label_aktual"] in ("Positif", "Negatif") else ("Positif" if r["rating"] >= 4 else "Negatif")
            for r in rows
        ]

        indices = list(range(len(rows)))
        train_idx, test_idx = stratified_split(indices, actual_labels, train_ratio=train_ratio, seed=42)

        train_tokens = [tokenized_docs[i] for i in train_idx]
        train_labels = [actual_labels[i] for i in train_idx]
        test_tokens = [tokenized_docs[i] for i in test_idx]
        test_labels = [actual_labels[i] for i in test_idx]

        # Evaluasi model pada split train/test
        eval_vec = TfidfVectorizerCustom(min_df=1, max_features=2000)
        X_train = eval_vec.fit_transform(train_tokens)
        X_test = eval_vec.transform(test_tokens)

        eval_clf = MultinomialNaiveBayesCustom(alpha=1.0)
        eval_clf.fit(X_train, train_labels)
        test_preds = eval_clf.predict_proba_and_labels(X_test)
        y_pred_test = [p[0] for p in test_preds]

        cm = compute_confusion_matrix(test_labels, y_pred_test)

        # Model final pada seluruh data latih untuk klasifikasi & simulasi interaktif
        full_vec = TfidfVectorizerCustom(min_df=1, max_features=2000)
        X_all = full_vec.fit_transform(tokenized_docs)
        full_clf = MultinomialNaiveBayesCustom(alpha=1.0)
        full_clf.fit(X_all, actual_labels)
        all_preds = full_clf.predict_proba_and_labels(X_all)

        cls._cached_vectorizer = full_vec
        cls._cached_classifier = full_clf

        # Hitung kata paling berpengaruh untuk Positif & Negatif berdasarkan log-likelihood ratio
        inv_vocab = {idx: term for term, idx in full_vec.vocabulary_.items()}
        log_pos = full_clf.feature_log_prob_["Positif"]
        log_neg = full_clf.feature_log_prob_["Negatif"]
        diff = log_pos - log_neg

        top_pos_indices = np.argsort(-diff)[:12]
        top_neg_indices = np.argsort(diff)[:12]

        top_kata_positif = [
            {
                "kata": inv_vocab[int(i)],
                "skor": round(float(diff[i]), 3),
                "df": full_vec.df_.get(inv_vocab[int(i)], 0),
                "idf": round(float(full_vec.idf_[i]), 3),
            }
            for i in top_pos_indices
            if int(i) in inv_vocab and diff[i] > 0
        ]
        top_kata_negatif = [
            {
                "kata": inv_vocab[int(i)],
                "skor": round(float(-diff[i]), 3),
                "df": full_vec.df_.get(inv_vocab[int(i)], 0),
                "idf": round(float(full_vec.idf_[i]), 3),
            }
            for i in top_neg_indices
            if int(i) in inv_vocab and diff[i] < 0
        ]

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Simpan ke tabel Hasil_Analisis (bersihkan hasil lama lalu insert hasil terbaru)
        cur.execute("DELETE FROM Hasil_Analisis")
        insert_rows = []
        for row, prep, pred in zip(rows, preps, all_preds):
            sentimen_pred, prob_pos, prob_neg = pred
            insert_rows.append(
                (
                    row["id_ulasan"],
                    sentimen_pred,
                    prob_pos,
                    prob_neg,
                    prep["case_folding"],
                    ", ".join(prep["tokenizing"]),
                    ", ".join(prep["filtering"]),
                    ", ".join(prep["normalisasi"]),
                    " ".join(prep["stemming"]),
                    now_str,
                )
            )

        cur.executemany(
            """
            INSERT INTO Hasil_Analisis (
                id_ulasan, sentimen, prob_positif, prob_negatif,
                hasil_case_folding, hasil_tokenizing, hasil_filtering,
                hasil_normalisasi, hasil_stemming, tanggal_analisis
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            insert_rows,
        )

        # Simpan hasil pengujian model ke Evaluasi_Model
        cur.execute(
            """
            INSERT INTO Evaluasi_Model (
                total_data, jumlah_latih, jumlah_uji, rasio_latih,
                tp, tn, fp, fn, accuracy, precision_score, recall_score, f1_score,
                jumlah_fitur_tfidf, top_kata_positif, top_kata_negatif, tanggal_evaluasi
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                len(rows),
                len(train_idx),
                len(test_idx),
                round(train_ratio, 2),
                cm["tp"],
                cm["tn"],
                cm["fp"],
                cm["fn"],
                cm["accuracy"],
                cm["precision"],
                cm["recall"],
                cm["f1_score"],
                len(full_vec.vocabulary_),
                json.dumps(top_kata_positif, ensure_ascii=False),
                json.dumps(top_kata_negatif, ensure_ascii=False),
                now_str,
            ),
        )

        conn.commit()
        conn.close()
        return cls.get_latest_evaluation()

    @classmethod
    def get_latest_evaluation(cls) -> Optional[Dict[str, Any]]:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM Evaluasi_Model ORDER BY id_evaluasi DESC LIMIT 1")
        row = cur.fetchone()
        conn.close()
        if not row:
            return None
        data = dict(row)
        data["top_kata_positif"] = json.loads(data.get("top_kata_positif") or "[]")
        data["top_kata_negatif"] = json.loads(data.get("top_kata_negatif") or "[]")
        return data

    @classmethod
    def predict_single_text(cls, text: str) -> Dict[str, Any]:
        """
        Melakukan prediksi dan menguraikan langkah demi langkah:
        1. 5 Tahap Preprocessing
        2. Pembobotan TF-IDF per token yang ditemukan di kosakata
        3. Probabilitas Naïve Bayes (Positif vs Negatif)
        """
        cls.ensure_initialized()
        prep = preprocess_text(text)
        tokens = prep["stemming"]

        vec = cls._cached_vectorizer
        clf = cls._cached_classifier

        if vec is None or clf is None:
            raise RuntimeError("Model belum terlatih.")

        X = vec.transform([tokens])
        pred_label, prob_pos, prob_neg = clf.predict_proba_and_labels(X)[0]

        # Rincian bobot TF-IDF & kontribusi Naïve Bayes per kata
        token_details = []
        unique_seen = set()
        for t in tokens:
            if t in unique_seen:
                continue
            unique_seen.add(t)
            idx = vec.vocabulary_.get(t)
            if idx is not None:
                tfidf_val = float(X[0, idx])
                idf_val = float(vec.idf_[idx])
                df_val = vec.df_.get(t, 0)
                ll_pos = float(clf.feature_log_prob_["Positif"][idx])
                ll_neg = float(clf.feature_log_prob_["Negatif"][idx])
                kecenderungan = "Positif" if ll_pos >= ll_neg else "Negatif"
                token_details.append({
                    "kata": t,
                    "ada_di_vocab": True,
                    "df": df_val,
                    "idf": round(idf_val, 4),
                    "tfidf": round(tfidf_val, 4),
                    "log_likelihood_pos": round(ll_pos, 4),
                    "log_likelihood_neg": round(ll_neg, 4),
                    "kecenderungan": kecenderungan,
                })
            else:
                token_details.append({
                    "kata": t,
                    "ada_di_vocab": False,
                    "df": 0,
                    "idf": 0.0,
                    "tfidf": 0.0,
                    "log_likelihood_pos": 0.0,
                    "log_likelihood_neg": 0.0,
                    "kecenderungan": "Netral (OOV)",
                })

        return {
            "teks_asli": text,
            "preprocessing": prep,
            "sentimen": pred_label,
            "prob_positif": round(prob_pos * 100, 2),
            "prob_negatif": round(prob_neg * 100, 2),
            "prior_positif": round(float(np.exp(clf.class_log_prior_["Positif"])) * 100, 2),
            "prior_negatif": round(float(np.exp(clf.class_log_prior_["Negatif"])) * 100, 2),
            "token_details": token_details,
        }
