# Project Requirements & Technology Stack

## 1. Project Requirements

| No. | Requirements | Description | Status |
|---|---|---|---|
| 1 | Python CLI | Sebagai Bahasa Utama Yang Dipakai Untuk Final Projek Ini | Done |
| 2 | JSON File Storage | Sebagai Media Penyimpanan Data Lokal Berbasis File JSON (`data/itp_data.json`) | Done |
| 3 | JSON Storage Handler | Sebagai Pengelola Baca, Tulis Atomik, dan Transaksi Pada File JSON | Done |
| 4 | CRUD Operations | Sebagai Tools Untuk Melakukan Operasi Create, Read, Update, Delete Pada Penyimpanan JSON | Done |
| 5 | Input Validation | Sebagai Validasi Fail-Fast Untuk Menghindari Kesalahan Tipe Data & ID Saat Input | Done |
| 6 | Authentication | Memiliki Keamanan Untuk Verifikasi Login Menggunakan Password Hashing | Done |
| 7 | Role-Based Access Control | Memisah Hak Akses Sehingga Masing-Masing Role (Guest, Student, Admin) Mempunyai Hak Tertentu | Done |
| 8 | Error Handling | Sebagai Tanda Apabila Terjadi Kesalahan Input, Integritas Data, Maupun Penyimpanan | Done |

## 2. Functional Requirements

| No. | Requirements | Description | Status |
|---|---|---|---|
| 1 | User Management | Pengelolaan akun pengguna (Admin & Student) | Done |
| 2 | Organization Management | Pengelolaan data UKM, organisasi, dan himpunan | Done |
| 3 | Event Management | Pengelolaan data event kampus (CRUD) | Done |
| 4 | Event Discovery | Daftar event, pencarian kata kunci, filter kategori/organisasi, detail & kuota | Done |
| 5 | Event Registration | Pendaftaran event oleh Student dengan cek kuota, deadline, dan duplikat | Done |
| 6 | Participant Management | Monitoring peserta oleh Admin & daftar/batal pendaftaran oleh Student | Done |
| 7 | Event Categorization | Pengelolaan kategori event | Done |
| 8 | Event Status Management | Verifikasi (`Approved`/`Rejected`) dan pengelolaan status event | Done |
| 9 | Authentication & Authorization | Registrasi Student, Login, Logout, Setup Admin Awal, dan RBAC | Done |

## 3. Non-Functional Requirements

| No. | Requirements | Description | Status |
|---|---|---|---|
| 1 | Performance | Akses baca/tulis file JSON lokal yang cepat tanpa overhead server eksternal | Done |
| 2 | Security | Hashing password dengan `bcrypt` (fallback PBKDF2-SHA256) tanpa kredensial hardcoded & tanpa `.env` | Done |
| 3 | Scalability | Struktur koleksi JSON terpisah per entitas dan mudah dimigrasikan ke backend lain di masa depan | Done |
| 4 | Portability | Berjalan lintas OS (macOS, Windows, Linux) tanpa instalasi server database | Done |
| 5 | Usability | Antarmuka CLI terstruktur, konsisten, dan dilengkapi pesan `[SUCCESS]`/`[ERROR]` | Done |
| 6 | Reliability | Penulisan file JSON secara atomik (`tmp` -> `os.replace`) mencegah file rusak saat error | Done |
| 7 | Maintainability | Arsitektur modular (`storage`, `services`, `menus`, `utils`) + unit test otomatis | Done |

## 4. Technology Stack

| Layer | Technology | Description | Status |
|---|---|---|---|
| Programming Language | Python 3.14.7 | Sebagai Bahasa Utama Yang Dipakai Untuk Final Projek Ini | Done |
| Data Storage | JSON (Local File) | Sebagai Media Penyimpanan Data Lokal (`data/itp_data.json`) | Done |
| Storage Handler | Python Built-in `json` Module | Untuk Membaca dan Menulis Data ke File JSON Secara Atomik | Done |
| Password Hashing | bcrypt | Untuk Mengamankan Password Pengguna | Done |
| Input Validation | Bawaan Python (`re`, `datetime`) | Untuk Melakukan Validasi Input Data Secara Fail-Fast | Done |

## 5. Development Tools

| No. | Tools | Purpose | Status |
|---|---|---|---|
| 1 | Python | Bahasa Utama Yang Digunakan Untuk Aplikasi CLI Ini | Done |
| 2 | JSON File Storage | Penyimpanan Data Lokal Berbasis File JSON Tanpa Server Database | Done |
| 3 | Git | Version Control Untuk Mengelola Perubahan Kode & Dokumentasi | Done |

## 6. Data Storage Requirements

| No. | Requirements | Description | Status |
|---|---|---|---|
| 1 | Data Schema Design | Struktur 6 koleksi utama (`roles`, `users`, `organizations`, `categories`, `events`, `event_registrations`) | Done |
| 2 | Entity Relationship Diagram (ERD) | Pemodelan relasi antar 6 entitas sistem | Done |
| 3 | Primary Key | Auto-increment ID unik pada setiap koleksi melalui `counters` JSON | Done |
| 4 | Foreign Key Reference Integrity | Validasi relasi antar ID serta proteksi hapus / cascade pada lapisan service | Done |
| 5 | Data Normalization | Pemisahan entitas per koleksi JSON untuk menghindari duplikasi data | Done |
| 6 | Data Constraints | Validasi unik (email, NIM, kategori, pendaftaran) dan enum status | Done |
| 7 | Atomic Transaction Management | Snapshot & rollback otomatis jika terjadi error sebelum penulisan atomik ke disk | Done |

## 7. Project Environment

| No. | Requirements | Description | Status |
|---|---|---|---|
| 1 | Operating System | MacOS 27.0.1 | Done |
| 2 | Python Version | Python 3.14.7 | Done |
| 3 | Data Storage Format | JSON (`data/itp_data.json`) | Done |
