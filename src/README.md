# ITP Event Management System — Panduan Menjalankan Aplikasi (`src/`)

Aplikasi **Command Line Interface (CLI)** berbasis **Python** dengan penyimpanan lokal **JSON** (`data/itp_data.json`) untuk memusatkan pengelolaan serta informasi event kampus di **Institut Teknologi Palangka Raya (ITP)**.

> **Status Implementasi Saat Ini:** Seluruh role utama (**Guest**, **Student**, dan **Admin**) sudah tersedia dan terintegrasi.

---

## 1. Prasyarat (Prerequisites)

Pastikan di laptop kamu sudah terpasang:
- **Python 3.10+** *(dikembangkan & diuji pada Python 3.14)*
- **pip** *(opsional, untuk memasang `bcrypt`)*

---

## 2. Struktur Folder `src/`

```text
src/
├── main.py                  # Entrypoint aplikasi CLI & setup Admin awal interaktif
├── config.py                # Konfigurasi path file penyimpanan JSON (data/itp_data.json)
├── requirements.txt         # Dependensi Python (bcrypt)
├── storage/
│   ├── json_store.py        # Baca/tulis atomik file JSON & transaksi rollback
│   └── setup.py             # Inisialisasi file JSON & role default (Admin, Student)
├── menus/
│   ├── guest_menu.py        # Antarmuka CLI untuk role Guest
│   ├── student_menu.py      # Antarmuka CLI untuk role Student
│   └── admin_menu.py        # Antarmuka CLI untuk role Admin
├── services/
│   ├── auth_service.py      # Login, registrasi Student, & setup Admin awal
│   ├── user_service.py      # CRUD User & Role
│   ├── organization_service.py  # CRUD Organisasi/UKM/Himpunan
│   ├── category_service.py  # CRUD Kategori Event
│   ├── event_service.py     # CRUD Event, Search, Quota, & Verify Event
│   └── registration_service.py  # Pendaftaran event Student & monitoring Admin
└── utils/
    ├── security.py          # Hashing & verifikasi password (bcrypt / PBKDF2 fallback)
    ├── validators.py        # Validasi input fail-fast
    └── ui.py                # Komponen tampilan CLI (tabel, header, prompt)
```

---

## 3. Cara Instalasi & Menjalankan di Laptop

> Jalankan seluruh perintah terminal di bawah ini dari **folder root proyek (`fp-pmpl`)**.

### Langkah 1 — Buat & Aktifkan Virtual Environment *(Disarankan)*

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### Langkah 2 — Install Dependensi Python

```bash
pip install -r src/requirements.txt
```

### Langkah 3 — Jalankan Aplikasi

```bash
python3 src/main.py
```

*(Di Windows yang memakai alias `python`, jalankan: `python src/main.py`)*

- Saat pertama kali dijalankan, sistem otomatis membuat folder & file `data/itp_data.json` beserta role `Admin` dan `Student`.
- Karena belum ada akun Admin, aplikasi akan langsung menampilkan **Setup Awal** untuk membuat akun Admin pertamamu secara interaktif (tanpa `.env` dan tanpa password hardcoded).

---

## 4. Alur Uji Coba Cepat (Quick Walkthrough)

1. **Setup Admin Pertama:**
   - Saat pertama kali menjalankan `python3 src/main.py`, isi Nama, Email, dan Password untuk akun Admin pertama.
2. **Masuk sebagai Admin:**
   - Pada Main Menu (Guest), pilih **`4. Login`** dan masukkan akun Admin yang baru dibuat.
3. **Buat Data Master di Admin Dashboard:**
   - Pilih **`2. Manage Organizations`** -> tambah minimal 1 organisasi (misal: `HMTI ITP`).
   - Pilih **`3. Manage Event Categories`** -> tambah minimal 1 kategori (misal: `Workshop` / `Seminar`).
4. **Buat & Verifikasi Event:**
   - Pilih **`4. Manage Events`** -> **`4. Tambah Event Baru`**.
   - Jika disimpan sebagai `Pending`, masuk ke **`5. Verify Events`** lalu pilih **`1. Approve`** agar event terpublikasi.
5. **Uji sebagai Guest & Student:**
   - Pilih **`0. Logout`** dari Admin Dashboard.
   - Di menu Guest, coba **`1. View Event List`**, **`2. Search / Filter Event`**, **`3. View Event Details & Quota`**, lalu buat akun mahasiswa melalui **`5. Register Account (Student)`**.
   - Pilih **`4. Login`** memakai akun Student tersebut untuk masuk ke **Student Dashboard**, lalu coba **Browse Events**, **Register for Event**, dan **My Registrations**.

---

## 5. Fitur yang Tersedia

### Role Guest
- **View Event List** — Melihat daftar event yang sudah disetujui (`Approved`) beserta sisa kuota.
- **Search / Filter Event** — Mencari event berdasarkan kata kunci, kategori, atau organisasi.
- **View Event Details & Quota** — Melihat detail lengkap event termasuk total kuota, peserta terdaftar, dan sisa kuota.
- **Register Account** — Mendaftarkan akun mahasiswa (`Student`) baru.
- **Login** — Masuk ke sistem sesuai role (RBAC).

### Role Student
- **Dashboard Statistik** — Ringkasan event tersedia serta jumlah pendaftaran aktif, hadir, dan dibatalkan.
- **Browse Events** — Melihat seluruh daftar event `Approved` beserta sisa kuota.
- **Search / Filter Events** — Mencari event berdasarkan kata kunci, kategori, atau organisasi.
- **View Event Details & Quota** — Melihat detail lengkap event, sisa kuota, dan status pendaftaran pribadi.
- **Register for Event** — Mendaftar sebagai peserta event (memvalidasi status `Approved`, batas waktu pendaftaran, ketersediaan kuota, serta mencegah pendaftaran duplikat).
- **My Registrations** — Melihat daftar event yang diikuti dan membatalkan pendaftaran (`Cancel`) sebelum event dimulai.
- **Logout** — Mengakhiri sesi dan kembali ke Main Menu.

### Role Admin
- **Dashboard Statistik** — Ringkasan jumlah user, organisasi, kategori, event per status, dan total pendaftaran.
- **Manage Users** — Lihat, cari, tambah, edit, dan hapus user (mencegah hapus akun sendiri).
- **Manage Organizations** — CRUD data UKM, organisasi, dan himpunan mahasiswa.
- **Manage Event Categories** — CRUD kategori event.
- **Manage Events** — Lihat semua event, filter berdasarkan status, lihat detail, tambah, edit/ubah status, dan hapus event.
- **Verify Events** — Menyetujui (`Approved`) atau menolak (`Rejected`) event sebelum tampil ke publik.
- **Monitoring Registrations** — Ringkasan kuota per event, daftar peserta per event, dan ubah status pendaftaran (`Registered` / `Attended` / `Cancelled`).

---

## 6. Menjalankan Unit Test

Untuk menjalankan pengujian otomatis (menggunakan file JSON sementara sehingga tidak mengubah data aslimu):

```bash
python3 -m unittest discover -s tests -v
```

---

## 7. Troubleshooting

| Masalah | Solusi |
|---|---|
| `File JSON rusak atau tidak valid` | Periksa format JSON pada `data/itp_data.json`, atau hapus file tersebut agar dibuat ulang otomatis saat menjalankan `python3 src/main.py`. |
| Ingin reset seluruh data dari awal | Hapus file `data/itp_data.json` lalu jalankan ulang `python3 src/main.py`. |
| `ModuleNotFoundError: No module named 'bcrypt'` | Jalankan `pip install -r src/requirements.txt` (opsional — jika belum terpasang, aplikasi tetap bisa hashing dengan fallback PBKDF2-SHA256 bawaan Python). |
