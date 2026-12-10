# Bukti Pengujian

Pengujian dilakukan di EC2 lewat Session Manager pada 9 Desember 2026. Screenshot ada di
`evidences/week14/` dan `evidences/track-a/`.

## 1. Fungsionalitas API
Bukti: `evidences/week14/terminal5.png`, `terminal6.png`, `demo/demo-2-3-web-ui.png`.

| Uji | Hasil |
|---|---|
| `GET /health` | `{"status":"ok"}` |
| `POST /loans` (Laskar Pelangi, Dina) | 201, `id: 1` |
| `POST /loans` (Bumi Manusia, Raka) | 201, `id: 2` |
| `GET /loans` | Daftar berisi dua data |
| `PUT /loans/1` `{"status":"dikembalikan"}` | Status berubah menjadi `dikembalikan` |
| `POST /loans` tanpa field `peminjam` | 400, "Field 'peminjam' wajib diisi" |
| `PUT /loans/1` `{"status":"hilang"}` | 400, "Status harus 'dipinjam' atau 'dikembalikan'" |
| `DELETE /loans/999` | 404, "Data peminjaman tidak ditemukan" |
| Web UI di browser | Form tambah, tabel daftar, dan aksi per baris tampil (`demo-2-3-web-ui.png`) |

## 2. Persistensi data
Bukti: `evidences/week14/terminal5.png`.
1. Dua data dibuat dan satu diubah.
2. Kedua container dihapus total: `docker rm -f api web`.
3. Container dibuat ulang dari image yang sama dengan koneksi ke RDS yang sama.
4. `GET /loans` setelahnya masih mengembalikan kedua data dengan status terakhir.

Kesimpulan: data disimpan di RDS, bukan di container, sehingga tidak hilang saat container diganti.

## 3. Keamanan
Bukti: `evidences/week14/sg-*.png`, `rds-conn-sec-*.png`, `ec2-security.png`, `terminal5.png`.
- `peminjaman-ec2-sg`: satu aturan masuk, HTTP 80. Port 22 tidak dibuka (akses lewat Session Manager).
- `peminjaman-rds-sg`: satu aturan masuk, MySQL 3306 dengan sumber `peminjaman-ec2-sg`.
- RDS: Public access = No, berada di VPC yang sama dengan EC2.
- Container `api` tidak dipublikasikan ke host (`docker ps` hanya menampilkan `80/tcp` tanpa pemetaan);
  satu-satunya pintu masuk pengguna adalah container `web`.
- Kredensial tidak ada di source: `grep -rn -i password` pada `app.py`, `web/app.py`, dan kedua `Dockerfile`
  hanya menemukan `os.environ["DB_PASSWORD"]` (membaca dari environment variable). `.env` dan `*.pem`
  ada di `.gitignore`.
- Validasi input menolak payload tidak lengkap atau status di luar nilai yang diizinkan (bagian 1).
- Query memakai parameter (`%s`), bukan penggabungan string dari input pengguna.

## 4. Failure dan recovery
Bukti: `evidences/week14/terminal5.png`, `terminal6.png`.
1. Kondisi normal: `GET /loans` melalui web mengembalikan data.
2. Kegagalan: `docker stop api`.
3. `GET /loans` -> **502** `{"error":"Service API tidak dapat dijangkau"}`. Web tetap hidup dan memberi
   pesan yang jelas, tidak crash.
4. Pemulihan: `docker start api`, tunggu beberapa detik.
5. `GET /loans` -> **200** dengan data lengkap seperti sebelumnya.

## 5. Pemantauan
`evidences/week14/ec2-monitoring.png` dan `rds-monitoring-1..4.png` menunjukkan grafik CloudWatch untuk EC2
dan RDS selama pengujian.

## Pengujian Track A (sebelumnya)
Koneksi EC2 ke RDS, health check, dan log aplikasi: `evidences/track-a/`.
Docker dan error ECR: `evidences/track-b/`.
