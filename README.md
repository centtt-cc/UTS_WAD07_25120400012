# Dashboard Inventaris Barang (UTS Web Application Development — Soal B)

Mini dashboard full-stack untuk manajemen inventaris gudang yang dibangun menggunakan **Vue 3 (Composition API)** di sisi frontend dan **FastAPI** di sisi backend.

## Struktur Folder

```text
uts-soal-b-dashboard-inventaris/
├── backend/
│   ├── main.py              # Aplikasi FastAPI, skema Pydantic, CORS, dan endpoint REST
│   ├── seed_data.json       # 24 data barang awal (in-memory seed)
│   └── requirements.txt     # Dependensi Python backend
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── main.js
│       ├── App.vue          # Composition API, computed berantai, Fetch API, visualisasi CSS
│       └── style.css        # Layout responsif (Desktop, Tablet, Mobile)
├── .gitignore
└── README.md
```

## Cara Menjalankan Proyek

Pastikan **Python 3.10+** dan **Node.js 18+** sudah terpasang di perangkat Anda. Jalankan backend dan frontend di **dua terminal terpisah**.

### 1. Menjalankan Backend (FastAPI)

```bash
cd backend

# (Opsional tapi disarankan) Buat dan aktifkan virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# Install dependensi
pip install -r requirements.txt

# Jalankan server pengembangan
uvicorn main:app --reload --port 8000
```

- Server API aktif di: `http://127.0.0.1:8000`
- Dokumentasi interaktif OpenAPI (Swagger UI): `http://127.0.0.1:8000/docs`

### 2. Menjalankan Frontend (Vue 3 + Vite)

Buka terminal baru:

```bash
cd frontend
npm install
npm run dev
```

- Aplikasi frontend aktif di: `http://localhost:5173`

## Ambang Batas (Threshold) Status Stok

Status stok setiap barang ditampilkan secara otomatis melalui *conditional class binding* berdasarkan nilai `jumlah_stok`:

| Status | Ambang Batas (`jumlah_stok`) | Warna Badge | Keterangan |
| :--- | :--- | :--- | :--- |
| **Habis** | `= 0` | Merah | Stok kosong, perlu segera pengadaan ulang (*restock*). |
| **Menipis** | `1 – 10` | Kuning / Amber | Stok mendekati batas minimum operasional gudang. |
| **Aman** | `> 10` | Hijau | Stok mencukupi untuk kebutuhan operasional rutin. |

Ambang batas `10` unit dipilih sebagai batas aman operasional umum untuk barang inventaris kantor dan gudang skala menengah, sehingga tim gudang memiliki waktu tunggu (*lead time*) yang cukup sebelum stok benar-benar habis.

## Daftar Endpoint API

| Method | Endpoint | Deskripsi |
| :--- | :--- | :--- |
| `GET` | `/api/barang` | Mengambil seluruh daftar barang inventaris |
| `GET` | `/api/barang/{id}` | Mengambil detail satu barang berdasarkan ID |
| `POST` | `/api/barang` | Menambahkan barang baru (validasi Pydantic aktif) |
| `PUT` / `PATCH` | `/api/barang/{id}` | *(Bonus)* Memperbarui data atau jumlah stok barang |
| `DELETE` | `/api/barang/{id}` | Menghapus barang berdasarkan ID |

## Fitur Utama & Bonus

- **4 Tile Ringkasan (`computed`)**: Total Barang, Stok Menipis + Habis, Jumlah Kategori unik, dan Total Unit menggunakan method array native JS (`.filter()`, `.map()`, `.reduce()`).
- **Pencarian & Pengurutan Berantai (`computed`)**: Filter berdasarkan nama atau kategori barang, dilanjutkan pengurutan nama A–Z / Z–A.
- **Penanganan Status UI**: Menampilkan state *Loading*, *Error* (jika backend mati), *Kosong* (hasil pencarian nihil), dan *Berhasil*.
- **Responsif 3 Breakpoint**: Desktop (`>= 1024px`), Tablet (`768px – 1023px`), dan Mobile (`< 768px`, tabel otomatis berubah menjadi tampilan kartu sehingga bebas *horizontal scroll* pada lebar `375px`).
- **Fitur Bonus**:
  - Endpoint `PUT`/`PATCH` + modal **Edit Barang** di frontend.
  - Dokumentasi OpenAPI (`/docs`) dengan deskripsi dan tag rapi.
  - Visualisasi **Ringkasan Stok per Kategori** berupa bar horizontal berbasis CSS murni tanpa library chart.
