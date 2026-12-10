# System Design – ITP Event Management System

## 1. Design Overview

ITP Event Management System merupakan aplikasi berbasis Command Line Interface (CLI) yang dikembangkan menggunakan Python dan penyimpanan data lokal berbasis file JSON.

Desain sistem berfokus pada kemudahan interaksi pengguna melalui terminal dengan menyediakan menu navigasi yang sederhana, terstruktur, dan mudah dipahami.

Antarmuka CLI dirancang berdasarkan hak akses masing-masing pengguna (Role-Based Access Control).

## 2. Design Principles

Sistem menerapkan beberapa prinsip desain:

- **Simplicity:** Tampilan terminal dibuat sederhana dan tidak membingungkan.
- **Consistency:** Format menu, input, dan output dibuat konsisten.
- **User-Friendly:** Setiap menu menyediakan instruksi yang jelas.
- **Role-Based:** Menu yang ditampilkan disesuaikan dengan hak akses pengguna.
- **Error Handling:** Sistem memberikan pesan kesalahan yang informatif.

## 3. User Interface Design

Antarmuka sistem menggunakan teks dan menu interaktif melalui terminal.

### 3.1 Main Menu

```text
========================================
       ITP EVENT MANAGEMENT SYSTEM
========================================

1. Login
2. Register
3. Exit

========================================
Select Menu:
```

### 3.2 Login Interface

```text
========================================
                 LOGIN
========================================

Email    : 
Password :

----------------------------------------
[1] Login
[0] Back

Select Menu:
```

### 3.3 Dashboard Interface

Setelah berhasil login, sistem menampilkan dashboard berdasarkan role pengguna.

## 4. Menu Structure

### 4.1 Admin

- Dashboard
- Manage Users
- Manage Organizations
- Manage Event Categories
- Verify Events
- View All Events
- Logout

### 4.2 Organizer

- Dashboard
- Create Event
- Manage My Events
- View Registrations
- Update Event
- Delete Event
- Logout

### 4.3 Student

- Dashboard
- Browse Events
- Search Events
- View Event Details
- Register for Event
- My Registrations
- Logout

## 5. Interaction Flow

Sistem memiliki alur interaksi sebagai berikut:

1. Pengguna menjalankan aplikasi melalui terminal.
2. Sistem menampilkan halaman utama.
3. Pengguna melakukan login atau registrasi.
4. Sistem melakukan validasi kredensial.
5. Sistem mengidentifikasi role pengguna.
6. Dashboard ditampilkan sesuai role.
7. Pengguna memilih menu yang tersedia.
8. Sistem memproses permintaan dan menampilkan hasil.
9. Pengguna dapat kembali ke menu sebelumnya atau logout.

## 6. Input & Output Design

### Input

Input diberikan melalui keyboard menggunakan terminal.

Contoh:
- Email dan password.
- Nama event.
- Deskripsi event.
- Tanggal dan lokasi event.
- Pilihan menu.

### Output

Sistem menampilkan informasi dalam bentuk teks, seperti:

- Daftar event.
- Detail event.
- Status pendaftaran.
- Informasi pengguna.
- Pesan keberhasilan dan kegagalan proses.

## 7. Error Handling

Sistem menyediakan pesan kesalahan yang mudah dipahami.

Contoh:

```text
[ERROR] Invalid email or password.
[ERROR] Menu selection is not valid.
[ERROR] Event not found.
[ERROR] You have already registered for this event.
```

Pesan keberhasilan:

```text
[SUCCESS] Login successful.
[SUCCESS] Event created successfully.
[SUCCESS] Registration completed.
```

## 8. Navigation Design

Navigasi sistem menggunakan pilihan angka pada setiap menu.

Standar navigasi:

- `0` : Kembali ke menu sebelumnya.
- `1, 2, 3, ...` : Memilih fitur yang tersedia.
- `Logout` : Mengakhiri sesi pengguna.
- `Exit` : Keluar dari aplikasi.

Setiap proses harus memberikan opsi navigasi yang jelas agar pengguna tidak kesulitan berpindah antarmenu.