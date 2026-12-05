# Use Case Diagram
## ITP Event Management System

### 1. Overview

Use Case Diagram ini menggambarkan interaksi antara pengguna dengan sistem ITP Event Management. Sistem dirancang untuk memusatkan pengelolaan informasi dan pendaftaran event yang diselenggarakan oleh UKM, organisasi, dan himpunan mahasiswa.

Terdapat tiga aktor utama yang berinteraksi langsung dengan sistem, yaitu Guest, Student, dan Admin.

### 2. Actors Description

| Actor | Description |
|---|---|
| Guest | Pengguna yang belum memiliki akun atau belum melakukan login dan dapat melihat informasi event serta melakukan registrasi akun. |
| Student | Mahasiswa yang telah memiliki akun dan dapat mencari event, melihat detail event, serta melakukan pendaftaran sebagai peserta. |
| Admin | Pengelola sistem yang bertanggung jawab mengelola pengguna, organisasi, kategori, event, serta memantau pendaftaran peserta. |

### 3. Use Case Description

#### A. Guest

Guest merupakan pengguna yang belum melakukan autentikasi ke dalam sistem.

| No. | Use Case | Description |
|---|---|---|
| 1 | View Event List | Melihat daftar event yang tersedia di dalam sistem. |
| 2 | Search Event | Mencari event berdasarkan informasi atau kata kunci tertentu. |
| 3 | Detail Event | Melihat informasi lengkap mengenai event yang dipilih. |
| 4 | Quota | Melihat informasi kuota atau kapasitas peserta event. |
| 5 | Authentication | Mengakses proses autentikasi untuk masuk atau membuat akun. |
| 6 | Register | Membuat akun baru agar dapat menggunakan fitur mahasiswa. |
| 7 | Login | Masuk ke dalam sistem menggunakan akun yang telah terdaftar. |

#### B. Student

Student merupakan mahasiswa yang telah melakukan login dan memiliki akses untuk mengikuti kegiatan yang tersedia.

| No. | Use Case | Description |
|---|---|---|
| 1 | View Event List | Melihat seluruh daftar event yang tersedia. |
| 2 | Search Event | Mencari event berdasarkan kata kunci. |
| 3 | Detail Event | Melihat informasi lengkap mengenai event. |
| 4 | Quota | Melihat ketersediaan kuota peserta event. |
| 5 | Register Event | Melakukan pendaftaran sebagai peserta event. |
| 6 | Authentication | Mengakses proses autentikasi akun. |
| 7 | Logout | Mengakhiri sesi dan keluar dari sistem. |

#### C. Admin

Admin merupakan aktor yang memiliki tanggung jawab dalam mengelola dan mengawasi keseluruhan data pada sistem.

| No. | Use Case | Description |
|---|---|---|
| 1 | Management User | Mengelola data pengguna yang terdaftar di dalam sistem. |
| 2 | Management Organization | Mengelola informasi dan data organisasi kemahasiswaan. |
| 3 | Management Category | Mengelola kategori event yang tersedia. |
| 4 | Management Event | Mengelola data event yang telah dimasukkan ke dalam sistem. |
| 5 | Verify Event | Melakukan verifikasi terhadap event sebelum dimasukkan atau dipublikasikan ke dalam sistem. |
| 6 | Monitoring Registrations | Memantau data pendaftaran mahasiswa pada event yang tersedia. |

### 4. Use Case Relationships

#### A. Include Relationship

Relasi `<<include>>` menunjukkan bahwa suatu use case membutuhkan proses lain sebagai bagian dari aktivitasnya.

| Main Use Case | Included Use Case | Description |
|---|---|---|
| Detail Event (Guest) | Quota | Informasi kuota menjadi bagian dari detail event yang ditampilkan. |
| Detail Event (Student) | Quota | Mahasiswa dapat melihat informasi kuota ketika membuka detail event. |
| Register Event | Quota | Sistem memeriksa ketersediaan kuota sebelum pendaftaran diproses. |
| Verify Event | Management Event | Proses verifikasi berkaitan dengan pengelolaan data event oleh admin. |

### 5. Business Process Description

Sistem ITP Event Management memiliki alur pengelolaan event yang melibatkan organisasi kemahasiswaan dan administrator.

UKM, organisasi, maupun himpunan mahasiswa bertindak sebagai pihak penyelenggara event. Mereka menyampaikan informasi atau pengajuan event kepada Admin untuk dilakukan pemeriksaan dan verifikasi.

Setelah event diverifikasi dan dimasukkan ke dalam sistem, mahasiswa dapat mengakses informasi event melalui fitur View Event List, Search Event, dan Detail Event.

Mahasiswa yang tertarik mengikuti suatu kegiatan dapat melakukan pendaftaran melalui fitur Register Event. Sistem juga memperhatikan ketersediaan kuota agar jumlah peserta tidak melebihi kapasitas yang ditentukan.

Sementara itu, Admin bertanggung jawab menjaga keteraturan informasi dengan mengelola data pengguna, organisasi, kategori, event, serta memantau pendaftaran peserta.

### 6. System Boundary

Seluruh use case yang terdapat di dalam diagram merupakan bagian dari ITP Event Management System.

Interaksi pengguna dibatasi berdasarkan hak akses masing-masing aktor:

- Guest memiliki akses untuk melihat informasi event dan melakukan registrasi akun.
- Student memiliki akses untuk mencari event dan melakukan pendaftaran.
- Admin memiliki akses untuk mengelola serta memantau data sistem.

### 7. Additional Notes

Penyelenggara event berasal dari UKM, organisasi, atau himpunan kemahasiswaan. Dalam rancangan saat ini, pengelolaan dan proses memasukkan event ke aplikasi diwakilkan melalui Admin.

Dengan demikian, Admin menjadi pihak yang bertanggung jawab melakukan verifikasi dan memasukkan informasi event ke dalam sistem agar dapat diakses oleh mahasiswa.

