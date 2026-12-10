# Gambaran Umum Alur Sistem ITP Event Management System

## 1. Pendahuluan

ITP Event Management System merupakan aplikasi berbasis Command Line Interface (CLI) yang dikembangkan menggunakan Python dan penyimpanan lokal berbasis file JSON. Sistem ini bertujuan untuk memusatkan informasi kegiatan kampus serta mempermudah pengelolaan dan pendaftaran kegiatan oleh mahasiswa Institut Teknologi Palangka Raya.

## 2. Gambaran Alur Sistem

Secara umum, sistem dimulai ketika pengguna menjalankan aplikasi melalui terminal. Pengguna kemudian dapat mengakses menu utama untuk melihat daftar kegiatan, mencari kegiatan, melihat detail kegiatan, atau melakukan autentikasi untuk memperoleh akses sesuai dengan perannya.

Sistem memiliki dua jenis pengguna yang telah terautentikasi, yaitu Admin dan Student. Selain itu, terdapat Guest yang dapat mengakses informasi kegiatan tanpa harus masuk ke dalam sistem.

## 3. Alur Guest

Guest merupakan pengguna yang belum melakukan login. Guest dapat melihat daftar kegiatan yang tersedia, mencari kegiatan berdasarkan informasi tertentu, serta melihat detail kegiatan, termasuk informasi kuota dan jadwal.

Guest juga dapat melakukan registrasi akun apabila ingin memperoleh akses sebagai Student. Untuk melakukan pendaftaran kegiatan, pengguna harus memiliki akun dan melakukan login terlebih dahulu.

## 4. Alur Student

Student merupakan pengguna yang telah berhasil melakukan login sebagai mahasiswa.

Student dapat mengakses daftar kegiatan, mencari kegiatan, melihat detail kegiatan, serta melakukan pendaftaran kegiatan yang tersedia.

Sebelum pendaftaran diproses, sistem akan memeriksa ketersediaan kuota dan memastikan mahasiswa belum pernah terdaftar pada kegiatan yang sama. Apabila seluruh persyaratan terpenuhi, data pendaftaran akan disimpan ke dalam file JSON (`data/itp_data.json`).

Student juga dapat mengakses fitur logout untuk mengakhiri sesi penggunaan aplikasi.

## 5. Alur Admin

Admin merupakan pengguna yang memiliki hak akses untuk mengelola data dalam sistem.

Admin dapat melakukan pengelolaan pengguna, organisasi, kategori kegiatan, serta informasi kegiatan. Admin juga bertanggung jawab melakukan verifikasi terhadap kegiatan yang diajukan sebelum kegiatan tersebut dapat dipublikasikan kepada mahasiswa.

Selain itu, Admin dapat memantau data pendaftaran mahasiswa pada setiap kegiatan untuk membantu proses pengelolaan kegiatan kampus.

## 6. Proses Pengelolaan Data

Setiap aktivitas yang melibatkan perubahan atau pengambilan data akan dikelola melalui file penyimpanan JSON lokal (`data/itp_data.json`) menggunakan mekanisme penulisan atomik. Python berperan langsung sebagai pengelola logika bisnis dan penyimpanan data melalui CLI.

Data pengguna, organisasi, kategori, kegiatan, serta pendaftaran akan disimpan dan dikelola secara terstruktur agar informasi dapat diakses sesuai dengan hak akses masing-masing pengguna.

