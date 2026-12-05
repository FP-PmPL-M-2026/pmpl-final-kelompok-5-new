# Database Schema
## ITP Event Management System

### 1. Overview

Database ITP Event Management System menggunakan MySQL sebagai sistem manajemen basis data untuk menyimpan dan mengelola informasi pengguna, organisasi, kategori event, event, serta pendaftaran peserta.

Database dirancang menggunakan enam tabel utama yang saling berhubungan untuk mendukung seluruh kebutuhan sistem.

### 2. Database Tables

| No. | Table Name | Description |
|---|---|---|
| 1 | Roles | Menyimpan jenis role dan hak akses pengguna. |
| 2 | Users | Menyimpan informasi akun mahasiswa dan admin. |
| 3 | Organizations | Menyimpan data UKM, organisasi, dan himpunan mahasiswa. |
| 4 | Categories | Menyimpan kategori event. |
| 5 | Events | Menyimpan informasi dan pengelolaan event. |
| 6 | Event Registrations | Menyimpan data pendaftaran mahasiswa pada event. |

### 3. Table Relationships

| No. | Relationship | Cardinality |
|---|---|---|
| 1 | Roles - Users | One-to-Many (1:N) |
| 2 | Organizations - Events | One-to-Many (1:N) |
| 3 | Categories - Events | One-to-Many (1:N) |
| 4 | Users - Events (Created By) | One-to-Many (1:N) |
| 5 | Users - Events (Verified By) | One-to-Many (1:N) |
| 6 | Users - Event Registrations | One-to-Many (1:N) |
| 7 | Events - Event Registrations | One-to-Many (1:N) |

### 4. Database Design Concept

- **User Management:** Mengelola akun pengguna berdasarkan role.
- **Organization Management:** Mengelola informasi organisasi penyelenggara event.
- **Event Management:** Menyimpan informasi event, kategori, penyelenggara, dan proses verifikasi.
- **Event Registration:** Menghubungkan mahasiswa dengan event yang diikuti.
- **Data Integrity:** Menggunakan Primary Key, Foreign Key, dan Unique Constraint untuk menjaga konsistensi data.

### 5. Database Implementation

Database diimplementasikan menggunakan MySQL dengan beberapa konsep utama:

- Relational Database Management System (RDBMS).
- Primary Key dan Foreign Key.
- One-to-Many Relationship.
- Many-to-Many Relationship melalui junction table.
- Database Constraints.
- Transaction Management.

