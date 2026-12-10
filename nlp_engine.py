import math
import re
from collections import Counter
from typing import Dict, List, Tuple
import numpy as np

# Kamus normalisasi kata tidak baku / singkatan ulasan Google Play Store (Bahasa Indonesia)
NORMALIZATION_DICT: Dict[str, str] = {
    "gk": "tidak",
    "gak": "tidak",
    "ga": "tidak",
    "ngga": "tidak",
    "nggak": "tidak",
    "tdk": "tidak",
    "tak": "tidak",
    "kagak": "tidak",
    "g": "tidak",
    "bgt": "sangat",
    "banget": "sangat",
    "bngt": "sangat",
    "bgus": "bagus",
    "bgs": "bagus",
    "lemot": "lambat",
    "lelet": "lambat",
    "lola": "lambat",
    "muter": "lambat",
    "ngebug": "bug",
    "eror": "error",
    "errornya": "error",
    "apk": "aplikasi",
    "app": "aplikasi",
    "apps": "aplikasi",
    "aplikasinya": "aplikasi",
    "tf": "transfer",
    "trf": "transfer",
    "mutasi": "mutasi",
    "rek": "rekening",
    "ribet": "rumit",
    "simpel": "sederhana",
    "simple": "sederhana",
    "mantul": "mantap",
    "mantab": "mantap",
    "bikin": "membuat",
    "pake": "gunakan",
    "pakai": "gunakan",
    "dipake": "digunakan",
    "dipakai": "digunakan",
    "udah": "sudah",
    "udh": "sudah",
    "sdh": "sudah",
    "blm": "belum",
    "blom": "belum",
    "jg": "juga",
    "jga": "juga",
    "dgn": "dengan",
    "dg": "dengan",
    "utk": "untuk",
    "buat": "untuk",
    "krn": "karena",
    "karna": "karena",
    "trs": "terus",
    "trus": "terus",
    "skrg": "sekarang",
    "hp": "ponsel",
    "hape": "ponsel",
    "cs": "layanan",
    "ok": "oke",
    "oke": "bagus",
    "recommended": "rekomendasi",
    "top": "bagus",
    "good": "bagus",
    "best": "terbaik",
    "helpful": "membantu",
    "friendly": "ramah",
    "fast": "cepat",
    "ngebut": "cepat",
    "lag": "macet",
    "hang": "macet",
    "freeze": "macet",
    "crash": "rusak",
    "force": "keluar",
    "kacau": "buruk",
    "parah": "buruk",
    "jelek": "buruk",
    "susah": "sulit",
    "gampang": "mudah",
    "ngerti": "paham",
    "tau": "tahu",
    "aja": "saja",
    "kalo": "kalau",
    "kl": "kalau",
    "klo": "kalau",
    "yg": "yang",
    "dr": "dari",
    "pd": "pada",
    "dlm": "dalam",
    "sy": "saya",
    "aku": "saya",
    "gue": "saya",
    "gw": "saya",
    "sampe": "sampai",
    "ampe": "sampai",
    "bisa": "bisa",
    "gabisa": "tidak bisa",
    "gagal": "gagal",
    "ui": "tampilan",
    "update": "pembaruan",
    "login": "masuk",
    "logout": "keluar",
    "down": "gangguan",
    "maintenance": "gangguan",
    "maintanance": "gangguan",
    "loading": "memuat",
    "solutif": "membantu",
    "stabil": "stabil",
    "mantaaap": "mantap",
    "mntap": "mantap",
    "siiipp": "bagus",
    "burruk": "buruk",
    "memmbantu": "membantu",
    "membatu": "membantu",
    "ngelek": "macet",
    "sekrensot": "screenshot",
    "ss": "screenshot",
    "qrish": "qris",
    "keblokir": "blokir",
    "kepotong": "potong",
    "terpotong": "potong",
    "ilang": "hilang",
    "kesel": "kesal",
    "ngak": "tidak",
    "ngk": "tidak",
    "dak": "tidak",
    "gajelas": "tidak jelas",
    "jelass": "jelas",
    "mhl": "mahal",
    "bego": "buruk",
    "sampah": "buruk",
    "bobrok": "buruk",
    "meresahkan": "ganggu",
    "joss": "bagus",
    "jiss": "bagus",
    "waww": "bagus",
    "sip": "bagus",
    "verry": "sangat",
    "super": "bagus",
    "blum": "belum",
    "teros": "terus",
    "mulu": "terus",
    "tpi": "tapi",
    "sm": "sama",
    "sma": "sama",
    "atw": "atau",
    "knp": "kenapa",
    "gmn": "bagaimana",
    "bisaa": "bisa",
    "bisaaa": "bisa",
    "rekomended": "rekomendasi",
}

# Stopword Bahasa Indonesia (kata negasi seperti 'tidak', 'bukan', 'belum', 'jangan', 'tanpa', 'kurang'
# sengaja DIPERTAHANKAN agar polaritas sentimen tidak hilang).
INDONESIAN_STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "pada", "dalam", "untuk", "dengan", "ini", "itu",
    "adalah", "sebagai", "oleh", "atau", "juga", "sudah", "telah", "akan", "dapat", "bisa",
    "ada", "saya", "kami", "kita", "anda", "mereka", "dia", "ia", "nya", "pun", "lah", "kah",
    "sih", "deh", "dong", "nih", "tuh", "kok", "ya", "yah", "halo", "hai", "seperti", "saat",
    "ketika", "karena", "sebab", "jika", "kalau", "bila", "agar", "supaya", "namun", "tetapi",
    "tapi", "melainkan", "sedangkan", "padahal", "walaupun", "meskipun", "meski", "lalu",
    "kemudian", "setelah", "sebelum", "selama", "sejak", "hingga", "sampai", "bahwa",
    "tentang", "mengenai", "terhadap", "kepada", "bagi", "demi", "secara", "hanya", "saja",
    "cuma", "lagi", "masih", "sedang", "pernah", "selalu", "sering", "kadang", "baru",
    "mau", "ingin", "harus", "perlu", "boleh", "mungkin", "lebih", "paling", "sangat",
    "amat", "terlalu", "cukup", "agak", "sekali", "banget", "semua", "seluruh", "setiap",
    "tiap", "beberapa", "banyak", "sedikit", "para", "antara", "lain", "sama", "sekarang",
    "hari", "kali", "waktu", "jam", "bulan", "tahun", "orang", "hal", "bagian", "cara",
    "brimo", "bri", "bank", "aplikasi", "mobile", "banking", "fitur", "menu", "halaman",
}

# Pemetaan akar kata (lexicon stemming) untuk istilah domain perbankan & ulasan Indonesia
STEM_LEXICON: Dict[str, str] = {
    "menggunakan": "guna",
    "digunakan": "guna",
    "pengguna": "guna",
    "penggunaan": "guna",
    "kegunaan": "guna",
    "berguna": "guna",
    "memudahkan": "mudah",
    "kemudahan": "mudah",
    "dipermudah": "mudah",
    "mempermudah": "mudah",
    "membantu": "bantu",
    "terbantu": "bantu",
    "bantuan": "bantu",
    "mengganggu": "ganggu",
    "terganggu": "ganggu",
    "gangguan": "ganggu",
    "mengecewakan": "kecewa",
    "kecewa": "kecewa",
    "menyulitkan": "sulit",
    "kesulitan": "sulit",
    "persulit": "sulit",
    "menyusahkan": "susah",
    "memperbaiki": "baik",
    "perbaikan": "baik",
    "terbaik": "baik",
    "pembayaran": "bayar",
    "membayar": "bayar",
    "dibayar": "bayar",
    "pengembalian": "kembali",
    "mengembalikan": "kembali",
    "pembaruan": "baru",
    "terbaru": "baru",
    "memperbarui": "baru",
    "pembelian": "beli",
    "membeli": "beli",
    "pengecekan": "cek",
    "mengecek": "cek",
    "pengiriman": "kirim",
    "mengirim": "kirim",
    "terkirim": "kirim",
    "penerimaan": "terima",
    "menerima": "terima",
    "penarikan": "tarik",
    "menarik": "tarik",
    "penyimpanan": "simpan",
    "menyimpan": "simpan",
    "tersimpan": "simpan",
    "pengaturan": "atur",
    "mengatur": "atur",
    "pengaduan": "adu",
    "mengadu": "adu",
    "keamanan": "aman",
    "mengamankan": "aman",
    "kenyamanan": "nyaman",
    "kepuasan": "puas",
    "memuaskan": "puas",
    "kecepatan": "cepat",
    "mempercepat": "cepat",
    "kestabilan": "stabil",
    "kelengkapan": "lengkap",
    "kejelasan": "jelas",
    "menjelaskan": "jelas",
    "membingungkan": "bingung",
    "kebingungan": "bingung",
    "merugikan": "rugi",
    "kerugian": "rugi",
    "menghambat": "hambat",
    "hambatan": "hambat",
    "menjengkelkan": "jengkel",
    "mengkhawatirkan": "khawatir",
    "bermasalah": "masalah",
    "permasalahan": "masalah",
    "kesalahan": "salah",
    "terpotong": "potong",
    "potongan": "potong",
    "terblokir": "blokir",
    "diblokir": "blokir",
    "terkunci": "kunci",
    "mengunci": "kunci",
    "terverifikasi": "verifikasi",
    "memverifikasi": "verifikasi",
    "transaksinya": "transaksi",
    "bertransaksi": "transaksi",
    "keterangannya": "keterangan",
    "berulang": "ulang",
    "mengulang": "ulang",
    "mengalami": "alami",
    "pengalaman": "alami",
    "pelayanan": "layan",
    "melayani": "layan",
    "layanan": "layan",
    "tampilan": "tampil",
    "menampilkan": "tampil",
    "keluhan": "keluh",
    "mengeluh": "keluh",
    "pembukaan": "buka",
    "membuka": "buka",
    "terbuka": "buka",
    "penutupan": "tutup",
    "tertutup": "tutup",
    "berhasil": "hasil",
    "kegagalan": "gagal",
    "mengunduh": "unduh",
    "diunduh": "unduh",
    "memasukkan": "masuk",
    "memuat": "muat",
    "dimuat": "muat",
    "menurun": "turun",
    "penurunan": "turun",
    "berkurang": "kurang",
    "mengurangi": "kurang",
    "berjalan": "jalan",
    "menjalankan": "jalan",
    "membaca": "baca",
    "terbaca": "baca",
    "mengerti": "erti",
    "dipahami": "paham",
    "memahami": "paham",
    "dipercaya": "percaya",
    "terpercaya": "percaya",
    "merekomendasikan": "rekomendasi",
    "menghemat": "hemat",
    "dipertahankan": "tahan",
    "diperbaiki": "baik",
    "diselesaikan": "selesai",
    "terkendala": "kendala",
    "responsif": "responsif",
    "merespon": "respon",
    "responnya": "respon",
    "jaringannya": "jaringan",
    "sinyalnya": "sinyal",
    "servernya": "server",
    "saldonya": "saldo",
    "kualitasnya": "kualitas",
    "performanya": "performa",
}


def stem_indonesian_word(word: str) -> str:
    """
    Algoritma stemming Bahasa Indonesia berbasis kamus akar + aturan afiks Nazief-Adriani sederhana.
    Menghapus partikel (-lah, -kah, -pun), kata ganti milik (-ku, -mu, -nya),
    serta prefiks/sufiks umum dengan menjaga panjang kata dasar minimal 3 huruf.
    """
    if not word or len(word) <= 3:
        return word

    if word in STEM_LEXICON:
        return STEM_LEXICON[word]

    w = word

    # 1. Hapus partikel & pronomina posesif
    for suffix in ("lah", "kah", "tah", "pun"):
        if w.endswith(suffix) and len(w) - len(suffix) >= 3:
            w = w[: -len(suffix)]
            break

    for suffix in ("ku", "mu", "nya"):
        if w.endswith(suffix) and len(w) - len(suffix) >= 3:
            w = w[: -len(suffix)]
            if w in STEM_LEXICON:
                return STEM_LEXICON[w]
            break

    # 2. Hapus prefiks umum
    prefixes = (
        ("meng", ""),
        ("meny", "s"),
        ("men", ""),
        ("mem", ""),
        ("me", ""),
        ("peng", ""),
        ("peny", "s"),
        ("pen", ""),
        ("pem", ""),
        ("per", ""),
        ("ber", ""),
        ("ter", ""),
        ("di", ""),
        ("ke", ""),
        ("se", ""),
    )
    for pref, repl in prefixes:
        if w.startswith(pref) and len(w) - len(pref) + len(repl) >= 4:
            w = repl + w[len(pref):]
            break

    # 3. Hapus sufiks derivasional
    for suffix in ("kan", "an", "i"):
        if w.endswith(suffix) and len(w) - len(suffix) >= 3:
            # Hindari memotong kata serapan seperti 'transaksi', 'verifikasi', 'notifikasi'
            if w.endswith("si") or w.endswith("asi"):
                break
            w = w[: -len(suffix)]
            break

    return STEM_LEXICON.get(w, w)


def preprocess_text(text: str) -> Dict[str, object]:
    """
    Menjalankan 5 tahapan text preprocessing sesuai Bab 1.4 poin 5 & Bab 2.6:
    1. Case Folding
    2. Tokenizing
    3. Filtering / Stopword Removal
    4. Normalisasi
    5. Stemming
    """
    raw = text or ""

    # 1. Case Folding: lowercase, hapus URL, angka, dan tanda baca
    cf = raw.lower()
    cf = re.sub(r"http\S+|www\S+", " ", cf)
    cf = re.sub(r"[^a-z\s]", " ", cf)
    cf = re.sub(r"\s+", " ", cf).strip()

    # 2. Tokenizing: memecah kalimat menjadi daftar token kata
    tokens = [t for t in cf.split(" ") if len(t) > 1]

    # 3. Normalisasi (sebelum & bersamaan filtering agar kata slang dikenali dengan akurat)
    # Disimpan berurutan: tampilkan hasil filtering (hapus stopword) dan hasil normalisasi
    normalized_tokens: List[str] = []
    for tok in tokens:
        mapped = NORMALIZATION_DICT.get(tok, tok)
        for sub in mapped.split():
            normalized_tokens.append(sub)

    # 4. Filtering / Stopword Removal
    filtered_tokens_raw = [t for t in tokens if t not in INDONESIAN_STOPWORDS]
    filtered_normalized = [t for t in normalized_tokens if t not in INDONESIAN_STOPWORDS]

    # 5. Stemming
    stemmed_tokens = [stem_indonesian_word(t) for t in filtered_normalized]
    stemmed_tokens = [t for t in stemmed_tokens if t and t not in INDONESIAN_STOPWORDS and len(t) > 1]

    # Fallback jika seluruh kata tersaring sebagai stopword
    if not stemmed_tokens and normalized_tokens:
        stemmed_tokens = [stem_indonesian_word(t) for t in normalized_tokens]

    return {
        "case_folding": cf,
        "tokenizing": tokens,
        "filtering": filtered_tokens_raw,
        "normalisasi": filtered_normalized,
        "stemming": stemmed_tokens,
        "clean_text": " ".join(stemmed_tokens),
    }


class TfidfVectorizerCustom:
    """
    Implementasi Term Frequency - Inverse Document Frequency (TF-IDF) secara transparan
    menggunakan NumPy untuk pembobotan kata ulasan BRImo.
    """

    def __init__(self, min_df: int = 1, max_features: int = 2000):
        self.min_df = min_df
        self.max_features = max_features
        self.vocabulary_: Dict[str, int] = {}
        self.idf_: np.ndarray = np.array([])
        self.df_: Dict[str, int] = {}
        self.n_docs_: int = 0

    def fit(self, tokenized_docs: List[List[str]]) -> "TfidfVectorizerCustom":
        self.n_docs_ = len(tokenized_docs)
        df_counter: Counter = Counter()
        tf_total: Counter = Counter()

        for tokens in tokenized_docs:
            unique_tokens = set(tokens)
            for t in unique_tokens:
                df_counter[t] += 1
            for t in tokens:
                tf_total[t] += 1

        # Filter berdasarkan min_df dan urutkan berdasarkan frekuensi total
        eligible = [t for t, df in df_counter.items() if df >= self.min_df]
        eligible.sort(key=lambda t: (-tf_total[t], t))
        if self.max_features:
            eligible = eligible[: self.max_features]

        self.vocabulary_ = {term: idx for idx, term in enumerate(sorted(eligible))}
        self.df_ = {term: df_counter[term] for term in self.vocabulary_}

        # Smooth IDF: log((N + 1) / (df + 1)) + 1
        idf_vals = np.zeros(len(self.vocabulary_), dtype=np.float64)
        for term, idx in self.vocabulary_.items():
            idf_vals[idx] = math.log((self.n_docs_ + 1) / (self.df_[term] + 1)) + 1.0
        self.idf_ = idf_vals
        return self

    def transform(self, tokenized_docs: List[List[str]]) -> np.ndarray:
        n_samples = len(tokenized_docs)
        n_features = len(self.vocabulary_)
        matrix = np.zeros((n_samples, n_features), dtype=np.float64)

        if n_features == 0:
            return matrix

        for row_idx, tokens in enumerate(tokenized_docs):
            if not tokens:
                continue
            counts = Counter(tokens)
            doc_len = len(tokens)
            for term, count in counts.items():
                col_idx = self.vocabulary_.get(term)
                if col_idx is not None:
                    tf = count / doc_len
                    matrix[row_idx, col_idx] = tf * self.idf_[col_idx]

            # L2 normalization
            norm = np.linalg.norm(matrix[row_idx])
            if norm > 0:
                matrix[row_idx] /= norm

        return matrix

    def fit_transform(self, tokenized_docs: List[List[str]]) -> np.ndarray:
        self.fit(tokenized_docs)
        return self.transform(tokenized_docs)


class MultinomialNaiveBayesCustom:
    """
    Implementasi Algoritma Multinomial Naïve Bayes dengan Laplace Smoothing (alpha = 1.0)
    untuk klasifikasi sentimen Positif dan Negatif.
    """

    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha
        self.classes_: List[str] = ["Positif", "Negatif"]
        self.class_log_prior_: Dict[str, float] = {}
        self.feature_log_prob_: Dict[str, np.ndarray] = {}
        self.class_counts_: Dict[str, int] = {}

    def fit(self, X: np.ndarray, y: List[str]) -> "MultinomialNaiveBayesCustom":
        n_samples, n_features = X.shape
        self.class_counts_ = {c: 0 for c in self.classes_}
        for label in y:
            if label in self.class_counts_:
                self.class_counts_[label] += 1

        for c in self.classes_:
            indices = [i for i, label in enumerate(y) if label == c]
            count_c = len(indices)
            # Prior P(c)
            self.class_log_prior_[c] = math.log((count_c + 1e-9) / max(n_samples, 1))

            # Likelihood P(w | c) berbasis bobot TF-IDF dengan Laplace Smoothing
            if count_c > 0 and n_features > 0:
                class_tfidf_sum = X[indices].sum(axis=0)
            else:
                class_tfidf_sum = np.zeros(n_features, dtype=np.float64)

            total_weight = float(class_tfidf_sum.sum())
            smoothed = (class_tfidf_sum + self.alpha) / (total_weight + self.alpha * max(n_features, 1))
            self.feature_log_prob_[c] = np.log(smoothed)

        return self

    def predict_proba_and_labels(self, X: np.ndarray) -> List[Tuple[str, float, float]]:
        results: List[Tuple[str, float, float]] = []
        for i in range(X.shape[0]):
            vec = X[i]
            log_posteriors = {}
            for c in self.classes_:
                log_posteriors[c] = self.class_log_prior_[c] + float(np.dot(vec, self.feature_log_prob_[c]))

            # Log-sum-exp untuk konversi ke probabilitas yang terkalibrasi (jumlah = 1.0)
            max_log = max(log_posteriors.values())
            exp_pos = math.exp(log_posteriors["Positif"] - max_log)
            exp_neg = math.exp(log_posteriors["Negatif"] - max_log)
            total_exp = exp_pos + exp_neg
            prob_pos = exp_pos / total_exp
            prob_neg = exp_neg / total_exp

            label = "Positif" if prob_pos >= prob_neg else "Negatif"
            results.append((label, round(prob_pos, 4), round(prob_neg, 4)))
        return results


def compute_confusion_matrix(y_true: List[str], y_pred: List[str]) -> Dict[str, float]:
    """
    Menghitung Confusion Matrix (TP, TN, FP, FN) serta metrik evaluasi:
    Accuracy, Precision, Recall, dan F1-Score (Bab 2.5.2).
    Kelas positif acuan: 'Positif'.
    """
    tp = tn = fp = fn = 0
    for actual, pred in zip(y_true, y_pred):
        if actual == "Positif" and pred == "Positif":
            tp += 1
        elif actual == "Negatif" and pred == "Negatif":
            tn += 1
        elif actual == "Negatif" and pred == "Positif":
            fp += 1
        elif actual == "Positif" and pred == "Negatif":
            fn += 1

    total = tp + tn + fp + fn
    accuracy = (tp + tn) / total if total > 0 else 0.0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1_score = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

    return {
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1_score, 4),
    }


def stratified_split(
    indices: List[int], labels: List[str], train_ratio: float = 0.8, seed: int = 42
) -> Tuple[List[int], List[int]]:
    """Membagi indeks data secara stratified menjadi data latih dan data uji."""
    rng = np.random.default_rng(seed)
    pos_idx = [i for i, lbl in zip(indices, labels) if lbl == "Positif"]
    neg_idx = [i for i, lbl in zip(indices, labels) if lbl == "Negatif"]

    rng.shuffle(pos_idx)
    rng.shuffle(neg_idx)

    pos_cut = max(1, int(round(len(pos_idx) * train_ratio))) if pos_idx else 0
    neg_cut = max(1, int(round(len(neg_idx) * train_ratio))) if neg_idx else 0

    if len(pos_idx) > 1 and pos_cut >= len(pos_idx):
        pos_cut = len(pos_idx) - 1
    if len(neg_idx) > 1 and neg_cut >= len(neg_idx):
        neg_cut = len(neg_idx) - 1

    train_idx = pos_idx[:pos_cut] + neg_idx[:neg_cut]
    test_idx = pos_idx[pos_cut:] + neg_idx[neg_cut:]
    return train_idx, test_idx
