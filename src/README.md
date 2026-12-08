# ITP Event Management System — Panduan Menjalankan Aplikasi (`src/`)

Aplikasi **Command Line Interface (CLI)** berbasis **Python** dan **MySQL** untuk memusatkan pengelolaan serta informasi event kampus di **Institut Teknologi Palangka Raya (ITP)**.

> **Status Implementasi Saat Ini:** Seluruh role utama (**Guest**, **Student**, dan **Admin**) sudah tersedia dan terintegrasi.

---

## 1. Prasyarat (Prerequisites)

Pastikan di laptop kamu sudah terpasang:
- **Python 3.10+** *(dikembangkan & diuji pada Python 3.14)*
- **MySQL 8.x** *(bisa melalui MySQL Server, XAMPP, MAMP, Laragon, atau Homebrew)*
- **pip** *(package manager Python)*
- *(Opsional)* **phpMyAdmin** untuk import SQL dan melihat isi database

---

## 2. Struktur Folder `src/`

```text
src/
├── main.py                  # Entrypoint aplikasi CLI
├── config.py                # Loader konfigurasi dari file .env
├── requirements.txt         # Daftar library Python yang dibutuhkan
├── database/
│   ├── connection.py        # Koneksi MySQL & transaction management
│   └── setup.py             # Inisialisasi role & akun Admin awal dari .env
├── menus/
│   ├── guest_menu.py        # Antarmuka CLI untuk role Guest
│   ├── student_menu.py      # Antarmuka CLI untuk role Student
│   └── admin_menu.py        # Antarmuka CLI untuk role Admin
├── services/
│   ├── auth_service.py      # Login & registrasi akun Student
│   ├── user_service.py      # CRUD User & Role
│   ├── organization_service.py  # CRUD Organisasi/UKM/Himpunan
│   ├── category_service.py  # CRUD Kategori Event
│   ├── event_service.py     # CRUD Event, Search, Quota, & Verify Event
│   └── registration_service.py  # Pendaftaran event Student & monitoring Admin
└── utils/
    ├── security.py          # Hashing & verifikasi password (bcrypt)
    ├── validators.py        # Validasi input pengguna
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

### Langkah 3 — Siapkan Database MySQL

1. Pastikan service **MySQL** sudah berjalan di laptop kamu.
2. Import file skema database [../database/schema.sql](../database/schema.sql) untuk membuat database `itp`, 6 tabel utama (`roles`, `users`, `organizations`, `categories`, `events`, `event_registrations`), serta seed role `Admin` dan `Student`.
   - **Via phpMyAdmin:** Buka tab **Import** -> pilih file `database/schema.sql` -> klik **Go / Import**.
   - **Via MySQL CLI:**
     ```bash
     mysql -u root -p < database/schema.sql
     ```

### Langkah 4 — Konfigurasi File `.env`

Salin file `.env.example` menjadi `.env` di folder root proyek:

**macOS / Linux:**
```bash
cp .env.example .env
```

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

Lalu buka file `.env` dan isi sesuai konfigurasi MySQL lokal serta akun Admin awal yang kamu inginkan:

```env
# MySQL Database Configuration
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=password_mysql_kamu
DB_NAME=itp

# Initial Admin Account (otomatis dibuat jika belum ada Admin di tabel users)
DEFAULT_ADMIN_NAME=Administrator ITP
DEFAULT_ADMIN_EMAIL=admin@contoh.com
DEFAULT_ADMIN_PASSWORD=ganti_password_aman
```

> **Keamanan:** File `.env` sudah masuk di `.gitignore` sehingga kredensial tidak ikut ter-commit ke Git. Jangan membagikan isi file `.env` ke publik.

### Langkah 5 — Jalankan Aplikasi

```bash
python3 src/main.py
```

*(Di Windows yang memakai alias `python`, jalankan: `python src/main.py`)*

---

## 4. Alur Uji Coba Cepat (Quick Walkthrough)

Saat pertama kali dijalankan, aplikasi akan otomatis mengecek koneksi MySQL dan membuat akun **Admin awal** dari `.env` (jika belum ada Admin di database).

1. **Masuk sebagai Admin:**
   - Pada Main Menu (Guest), pilih **`4. Login`**.
   - Masukkan `DEFAULT_ADMIN_EMAIL` dan `DEFAULT_ADMIN_PASSWORD` yang kamu tulis di `.env`.
2. **Buat Data Master di Admin Dashboard:**
   - Pilih **`2. Manage Organizations`** -> tambah minimal 1 organisasi (misal: `HMTI ITP`).
   - Pilih **`3. Manage Event Categories`** -> tambah minimal 1 kategori (misal: `Workshop` / `Seminar`).
3. **Buat & Verifikasi Event:**
   - Pilih **`4. Manage Events`** -> **`4. Tambah Event Baru`**.
   - Jika disimpan sebagai `Pending`, masuk ke **`5. Verify Events`** lalu pilih **`1. Approve`** agar event terpublikasi.
4. **Uji sebagai Guest & Student:**
   - Pilih **`0. Logout`** dari Admin Dashboard.
   - Di menu Guest, coba **`1. View Event List`**, **`2. Search / Filter Event`**, **`3. View Event Details & Quota`**, lalu buat akun mahasiswa melalui **`5. Register Account (Student)`**.
   - Pilih **`4. Login`** memakai akun Student yang baru dibuat untuk masuk ke **Student Dashboard**, lalu coba **Browse Events**, **Register for Event**, dan **My Registrations**.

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
- **Register for Event** — Mendaftar sebagai peserta event (otomatis memvalidasi status `Approved`, batas waktu pendaftaran, ketersediaan kuota, serta mencegah pendaftaran duplikat).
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

Untuk menjalankan pengujian otomatis (tidak memerlukan koneksi MySQL aktif dan tidak mengubah data asli):

```bash
python3 -m unittest discover -s tests -v
```

---

## 7. Troubleshooting

| Masalah | Solusi |
|---|---|
| `Driver MySQL (pymysql) belum terpasang` | Jalankan `pip install -r src/requirements.txt` (pastikan virtual environment aktif jika memakainya). |
| `Gagal terhubung ke MySQL` | Pastikan service MySQL berjalan dan `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, serta `DB_NAME` di `.env` sudah benar. |
| `Unknown database 'itp'` atau tabel belum ada | Import ulang file `database/schema.sql` melalui phpMyAdmin atau MySQL CLI. |
| `Belum ada akun Admin di database` | Isi `DEFAULT_ADMIN_NAME`, `DEFAULT_ADMIN_EMAIL`, dan `DEFAULT_ADMIN_PASSWORD` di `.env`, lalu jalankan ulang `python3 src/main.py`. |
