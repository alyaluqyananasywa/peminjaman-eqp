# Deployment

Dokumen ini mencatat langkah deployment yang benar-benar dikerjakan di AWS Learner Lab
(region us-east-1). Hasil akhir: EC2 + RDS MySQL, dengan aplikasi berjalan sebagai dua container Docker
(web dan api). Tahap awal (Track A) menjalankan Flask langsung di EC2, lalu dipindah ke Docker.

Catatan lingkungan: IAM bersifat read-only, jadi EC2 memakai role bawaan **LabRole** lewat
**LabInstanceProfile**. Sesi berlangsung 3 jam dan semua resource dihapus saat sesi berakhir.

## 1. Jaringan
- VPC: default VPC (`vpc-03b90be9fec2cb24f`).
- Security group `peminjaman-ec2-sg`: inbound HTTP 80 dari 0.0.0.0/0. Port 22 tidak dibuka karena
  akses ke server lewat Session Manager.
- Security group `peminjaman-rds-sg`: inbound MySQL/Aurora 3306 dengan source `peminjaman-ec2-sg`.

## 2. Database (RDS MySQL)
- MySQL 8.4.11, template Dev/Test, Single-AZ, instance `db.t3.micro`, gp2 20 GiB.
- Identifier `peminjaman-db`, master user `admin`, initial database `peminjaman_buku`.
- Public access: No. Security group: `peminjaman-rds-sg`. Enhanced Monitoring dimatikan
  (tidak didukung sandbox), Database Insights mode Standard.
- Status Available ditunjukkan di halaman Summary, endpoint ada di tab Connectivity & security.

## 3. Server aplikasi (EC2)
- Amazon Linux 2023, `t3.micro`, security group `peminjaman-ec2-sg`, public IP otomatis.
- IAM instance profile: `LabInstanceProfile`. Masuk lewat Connect > Session Manager.

## 4. Tes koneksi EC2 ke RDS
```bash
sudo dnf install -y mariadb105
mysql -h <endpoint-rds> -u admin -p -e "CREATE DATABASE IF NOT EXISTS peminjaman_buku; USE peminjaman_buku; CREATE TABLE IF NOT EXISTS loans (...); SHOW TABLES;"
```
Perintah `CREATE TABLE` berisi isi `schema.sql`. Hasilnya menampilkan tabel `loans`, jadi koneksi
dari EC2 ke RDS berhasil.

## 5. Tahap awal: menjalankan Flask langsung di EC2 (Track A)
```bash
sudo dnf install -y python3-pip
python3 -m venv venv && . venv/bin/activate
pip install -r requirements.txt
export DB_HOST=<endpoint-rds> DB_USER=admin DB_NAME=peminjaman_buku PORT=80
read -s -p "DB password: " DB_PASSWORD; export DB_PASSWORD
nohup sudo -E venv/bin/python app.py > app.log 2>&1 &
```
Kode dipindahkan ke server lewat terminal Session Manager (tanpa clone), lalu diverifikasi dengan
`sha256sum` dan `python3 -m py_compile app.py`. Server bawaan Flask cukup untuk demo; produksi perlu gunicorn.

## 6. Tes endpoint (tahap awal)
```bash
curl localhost/health
curl -X POST localhost/loans -H "Content-Type: application/json" -d '{"judul_buku":"Laskar Pelangi","peminjam":"Dina","tanggal_pinjam":"2026-11-26"}'
curl localhost/loans
curl -X PUT localhost/loans/1 -H "Content-Type: application/json" -d '{"status":"dikembalikan"}'
curl -X DELETE localhost/loans/1
```

## 7. Deployment akhir: dua container Docker
Aplikasi dipisah menjadi `api` (Flask, folder root repo) dan `web` (folder `web/`). Keduanya berada di satu
Docker network sehingga `web` memanggil `api` lewat nama service. Hanya `web` yang dibuka ke host.

```bash
sudo pkill -f "app.py"                      # hentikan Flask tahap awal
sudo dnf install -y docker && sudo systemctl enable --now docker

# set variabel koneksi database (password dibaca tanpa ditampilkan)
export DB_HOST=<endpoint-rds> DB_USER=admin DB_NAME=peminjaman_buku
read -s -p "DB password: " DB_PASSWORD; export DB_PASSWORD

# build image
sudo docker build -t peminjaman-api:v1 .
sudo docker build -t peminjaman-web:v1 ./web

# network dan container
sudo docker network create peminjaman-net
sudo -E docker run -d --name api --network peminjaman-net \
  -e DB_HOST -e DB_USER -e DB_PASSWORD -e DB_NAME peminjaman-api:v1
sudo docker run -d --name web --network peminjaman-net -p 80:80 \
  -e API_URL=http://api:80 peminjaman-web:v1

sudo docker ps          # web: 0.0.0.0:80->80, api: 80/tcp saja (tidak dibuka ke host)
curl localhost/health
```
Akses dari browser: `http://<ip-publik-ec2>/`. Hasil uji ada di [TESTING.md](TESTING.md).

### Catatan ECR
Push ke ECR tidak berhasil: `aws ecr create-repository` dari EC2 ditolak (`AccessDeniedException`,
LabRole tidak memiliki izin `ecr:CreateRepository`). Karena itu image di-build langsung di EC2
(`evidences/track-b/ecr-error.png`).

## 8. Cleanup
Setelah bukti pengujian dan video selesai, semua resource berbayar dihapus. Urutannya:
1. Hentikan dan hapus container: `sudo docker rm -f web api`.
2. EC2: Instance state -> **Terminate**.
3. RDS: `peminjaman-db` -> Actions -> **Delete** (hapus tanpa final snapshot, centang pengakuan).
4. Security group: hapus `peminjaman-rds-sg` lebih dulu, lalu `peminjaman-ec2-sg`.
5. Pastikan di konsol (EC2, RDS, Volumes) tidak ada resource tersisa, lalu akhiri sesi Learner Lab.

Tidak ada Access Key, Secret Key, atau password di repo; kredensial hanya diberikan lewat environment
variable saat container dijalankan.
