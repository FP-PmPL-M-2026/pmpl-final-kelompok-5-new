# System Testing

| No. | Test ID | Feature / Module | Test Scenario | Input | Expected Result | Actual Result | Status | Tanggal |
|---:|---|---|---|---|---|---|---|---|
| 1 | FEA-001 | Test Koneksi Mysql | Melakukan Pengecekan Koneksi Ke Database Mysql | - | Database Berhasil Terhubung | Database Tidak Terhubung (Lupa Install Package) | Failed | Senin, 7 Desember 2026 |
| 2 | FEA-002 | Test Koneksi Mysql | Melakukan Pengecekan Koneksi Ke Database Mysql | - | Database Berhasil Terhubung | Database Berhasil Terhubung | Passed | Senin, 7 Desember 2026 |
| 3 | AUTH-001 | Authentication | Melakukan login menggunakan akun dengan role Admin | Memasukan Email Dan Password Admin | Pengguna berhasil login dan diarahkan ke halaman Dashboard Admin. | Pengguna berhasil login dan masuk ke Dashboard Admin. | Passed | Senin, 7 Desember 2026 |
| 4 | FEA-003 | Fitur Admin | Melakukan Pengecekan Setiap Navigasi Di Halaman Admin Seperti Apakah Data Nya Berhasil Muncul Dari Mysql | - | Data Berhasil Muncul Dan Terhubung Ke Mysql | Data Berhasil Muncul Dan Terhubung Ke Mysql | Passed | Senin, 7 Desember 202 6 |
| 5 | FEA-004 | Mencoba Fitur Student |  | - | Memastikan Fitur Berhasil Di Coba Di Role Student | Berhasil Login Dan Di Arahkan Ke Dashboard Student Serta Fitur Berfungsi Semua | Passed | Selasa, 8 Desember 2026 |
| 6 | FEA-005 | Fitur Admin  | Mencoba Error Handling Jika Mencoba Input Data ID yang tidak ada | - | Muncul Error Handling | Malah Terus Berlanjut | Failed | Selasa, 8 Desember 2026 |
| 7 | FEA-006 | Fitur Admin  | Mencoba Error Handling Jika Mencoba Input Data ID yang tidak ada | - | Muncul Error Handling | Muncul Error Handling | Passed | Selasa, 8 Desember 2026 |
| 8 | FEA-007 | Fiur Admin & Student  | Memastikan Fitur Semua Berjalan Lancar | - | Berhasil Tanpa Kendala | Berhasil Tanpa Kendala Dan Mungkin Siap Dipakai | Passed | Selasa, 8 Desember 2026 |
| 9 | FEA-008 | Fitur Migrasi Mysql Ke JSON  | Memastikan Fitur Dengan Data Penyimpanan JSON Berhasil| - | Berhasil Tanpa Kendala | Berhasil Tanpa Kendala Dan Mungkin Siap Dipakai | Passed | Kamis, 10 Desember 2026 |

