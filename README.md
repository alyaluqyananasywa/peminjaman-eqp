# Sistem Peminjaman Buku (Komunitas Baca)

Aplikasi web untuk pengurus komunitas baca: mencatat peminjaman buku, melihat daftar, mengubah data
(misalnya menandai buku sudah dikembalikan), dan menghapus catatan. Dikerjakan secara individu untuk tugas
Cloud Computing (AWS Learner Lab, region us-east-1).

**Hasil akhir:** EC2 (Docker host) menjalankan dua container, **web** (antarmuka) dan **api** (Flask), yang
terhubung ke **RDS MySQL**. Dikembangkan dari Track A (EC2 + RDS) dengan perluasan Docker. Push ke ECR tidak
berhasil (lihat bagian Keterbatasan).

## Arsitektur akhir (as-built)
![Arsitektur akhir](documents/arsitektur-akhir-as-built.png)

Alur: browser -> container `web` (port 80 dibuka ke host) -> container `api` (hanya bisa dijangkau di dalam
Docker network `peminjaman-net`, tidak dipublikasikan ke host) -> RDS MySQL lewat port 3306.

Diagram bawaan tahap sebelumnya masih disimpan: [Track A](documents/arsitektur-track-a.png),
[Track B](documents/arsitektur-track-b.png), [PDF draw.io](documents/architecture_peminjaman_buku_drawio.pdf).

## Layanan AWS yang digunakan
| Layanan | Konfigurasi | Alasan |
|---|---|---|
| EC2 | t3.micro, Amazon Linux 2023, Docker, akses admin lewat Session Manager | Kendali penuh atas OS dan Docker; port 22 tidak perlu dibuka |
| RDS MySQL | 8.4, db.t3.micro, Single-AZ, 20 GiB gp2, Public access: No | Data terstruktur (entitas `loans`), backup dan patching ditangani AWS, data terpisah dari server aplikasi |
| VPC (default) | Satu VPC untuk EC2 dan RDS | Komunikasi privat EC2 ke RDS |
| Security Group | `peminjaman-ec2-sg` (inbound HTTP 80), `peminjaman-rds-sg` (inbound 3306 hanya dari SG EC2) | Firewall per resource dengan prinsip akses minimum |
| IAM (LabRole / LabInstanceProfile) | Role bawaan Learner Lab | IAM read-only di Learner Lab, jadi tidak membuat role baru |
| CloudWatch (bawaan konsol EC2/RDS) | Grafik pemantauan | Bukti kondisi instance dan database |

## Trade-off desain
- **RDS vs MySQL di dalam EC2:** RDS lebih mahal dan kurang fleksibel, tetapi data tetap aman saat EC2 atau
  container diganti. Ini terbukti di uji persistensi.
- **Dua container vs satu aplikasi:** UI dan API dipisah supaya API tidak terbuka ke internet dan bisa
  dihentikan atau diganti tanpa mengubah UI. Konsekuensinya konfigurasi lebih banyak dan perlu Docker network.
- **Docker di satu EC2 vs ECS/Fargate:** lebih sederhana dan cocok dengan batasan Learner Lab, tetapi tidak
  ada auto-restart antar-host, load balancing, atau multi-AZ.
- **Flask development server:** cukup untuk demo; untuk produksi perlu gunicorn dan HTTPS.

## Endpoint
Semua akses pengguna lewat container `web` di `http://<ip-publik-ec2>/`.

| Method | Endpoint | Fungsi |
|---|---|---|
| GET | `/` | Antarmuka web peminjaman buku |
| POST | `/loans` | Catat peminjaman baru (`judul_buku`, `peminjam`, `tanggal_pinjam`, `status` opsional) |
| GET | `/loans` | Lihat semua peminjaman |
| PUT | `/loans/{id}` | Ubah data (boleh sebagian field) |
| DELETE | `/loans/{id}` | Hapus catatan |
| GET | `/health` | Cek aplikasi dan koneksi database |

Kode respons: `200`/`201` sukses, `400` input tidak valid, `404` data tidak ditemukan,
`502` bila service API tidak dapat dijangkau dari web.

## Entitas
Tabel `loans`: `id` (INT, auto increment, PK), `judul_buku` (VARCHAR 150), `peminjam` (VARCHAR 100),
`tanggal_pinjam` (DATE, `YYYY-MM-DD`), `status` (VARCHAR 20: `dipinjam` / `dikembalikan`). Lihat `schema.sql`.

## Struktur repo
- `app.py`, `requirements.txt`, `Dockerfile`: service API (Flask)
- `web/`: service Web UI beserta `Dockerfile`-nya
- `schema.sql`: pembuatan database dan tabel
- `.env.example`: contoh konfigurasi (tanpa kredensial asli)
- `DEPLOYMENT.md`: langkah deployment dan cleanup
- `TESTING.md`: hasil uji fungsi, persistensi, keamanan, dan failure/recovery
- `documents/`: diagram arsitektur dan design brief
- `evidences/`: screenshot bukti (`track-a/`, `track-b/`, `week14/`)

## Deployment dan cleanup
Langkah lengkap ada di [DEPLOYMENT.md](DEPLOYMENT.md), termasuk bagian cleanup resource.

## Pengujian
Ringkasan dan tautan bukti ada di [TESTING.md](TESTING.md).

## Keterbatasan
- Push image ke **ECR gagal**: `ecr:CreateRepository` ditolak untuk LabRole di Learner Lab (screenshot di
  `evidences/track-b/ecr-error.png`). Image di-build langsung di EC2.
- Belum ada autentikasi pada aplikasi, dan belum ada HTTPS.
- RDS Single-AZ, jadi tidak tahan kegagalan AZ.
- Server Flask bawaan, belum gunicorn.
