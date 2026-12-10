# Data Schema & Entity Relationship
## ITP Event Management System

### 1. Overview

Penyimpanan data ITP Event Management System menggunakan file **JSON lokal** (`data/itp_data.json`) untuk menyimpan dan mengelola informasi pengguna, organisasi, kategori event, event, serta pendaftaran peserta tanpa memerlukan server database eksternal.

Struktur data dirancang menggunakan enam koleksi utama yang saling berelasi mengikuti rancangan ERD (`erd.png`) untuk mendukung seluruh kebutuhan sistem.

### 2. Data Collections

| No. | Collection Name | Description |
|---|---|---|
| 1 | `roles` | Menyimpan jenis role dan hak akses pengguna (`Admin`, `Student`). |
| 2 | `users` | Menyimpan informasi akun mahasiswa dan admin. |
| 3 | `organizations` | Menyimpan data UKM, organisasi, dan himpunan mahasiswa. |
| 4 | `categories` | Menyimpan kategori event. |
| 5 | `events` | Menyimpan informasi dan pengelolaan event. |
| 6 | `event_registrations` | Menyimpan data pendaftaran mahasiswa pada event. |

### 3. Entity Relationships

| No. | Relationship | Cardinality |
|---|---|---|
| 1 | `roles` - `users` | One-to-Many (1:N) |
| 2 | `organizations` - `events` | One-to-Many (1:N) |
| 3 | `categories` - `events` | One-to-Many (1:N) |
| 4 | `users` - `events` (`created_by`) | One-to-Many (1:N) |
| 5 | `users` - `events` (`verified_by`) | One-to-Many (1:N) |
| 6 | `users` - `event_registrations` | One-to-Many (1:N) |
| 7 | `events` - `event_registrations` | One-to-Many (1:N) |

### 4. Data Design Concept

- **User Management:** Mengelola akun pengguna berdasarkan `role_id`.
- **Organization Management:** Mengelola informasi organisasi penyelenggara event.
- **Event Management:** Menyimpan informasi event, kategori, penyelenggara, dan proses verifikasi.
- **Event Registration:** Menghubungkan mahasiswa (`user_id`) dengan event (`event_id`) yang diikuti.
- **Data Integrity:** Menerapkan Primary Key (auto-increment `counters`), referensi Foreign Key, proteksi penghapusan/cascade, serta Unique Constraint pada lapisan service.

### 5. JSON Storage Implementation

Penyimpanan data diimplementasikan menggunakan modul bawaan Python (`json`) dengan konsep utama:

- Penyimpanan terstruktur dalam satu file JSON (`data/itp_data.json`) tanpa file `.env`.
- Auto-increment Primary Key (`counters`) per koleksi.
- Validasi integritas referensi antar koleksi (One-to-Many & Many-to-Many melalui `event_registrations`).
- Validasi Unique Constraint (`email`, `student_id`, `category.name`, kombinasi `user_id + event_id`).
- Penulisan atomik (`tmp` -> `os.replace`) dan rollback otomatis dalam konteks transaksi `json_transaction()`.
