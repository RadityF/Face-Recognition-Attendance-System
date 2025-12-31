# Face Recognition Attendance System

Sistem absensi berbasis pengenalan wajah menggunakan Flask, PostgreSQL, dan library `face_recognition`.

## Fitur Utama

- **Registrasi Wajah**: Daftarkan karyawan baru dengan webcam atau upload foto
- **Scan Absensi Real-time**: Deteksi wajah otomatis setiap 2 detik
- **Cooldown System**: Mencegah duplikasi absensi (1 menit interval)
- **Multi-foto Registrasi**: Dukung multiple foto per user untuk akurasi lebih tinggi
- **Role/Position Tracking**: Catat jabatan/posisi setiap karyawan

## Tech Stack

| Komponen | Teknologi |
|----------|-----------|
| Backend | Flask 2.x |
| Database | PostgreSQL |
| Face Recognition | `face_recognition` (dlib) |
| Frontend | Bootstrap 5, Vanilla JS |
| Image Processing | OpenCV, NumPy |

## Struktur Database

### Tabel `users`
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    role VARCHAR(50) NOT NULL,
    face_encoding BYTEA NOT NULL  -- Serialized face encoding (pickle)
);
```

### Tabel `logs_absen`
```sql
CREATE TABLE logs_absen (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    role VARCHAR(50) NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## Instalasi

### Prerequisites
- Python 3.8+
- PostgreSQL 12+
- CMake dan Visual Studio Build Tools (untuk compile `dlib`)

### 1. Clone & Setup Environment
```bash
cd absen
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

pip install flask psycopg2-binary face_recognition opencv-python numpy
```

### 2. Konfigurasi Database

Set environment variables (opsional, default: `postgres/postgres@localhost:5432`):
```bash
set DB_USER=postgres
set DB_PASSWORD=your_password
set DB_HOST=localhost
set DB_PORT=5432
```

### 3. Inisialisasi Database
```bash
python db_setup.py
```
Script ini akan membuat database `MCD_absen` dan tabel yang diperlukan.

### 4. Jalankan Aplikasi
```bash
python app.py
```
Akses aplikasi di: `http://localhost:5000`

## Penggunaan

### Halaman Scan (Home)
- Buka `http://localhost:5000`
- Kamera akan aktif otomatis
- Sistem scan wajah setiap 2 detik
- Jika wajah dikenali, notifikasi muncul dengan nama dan timestamp
- Cooldown 1 menit mencegah duplikasi log

### Halaman Registrasi
- Klik "Register New User" di halaman scan
- Isi nama dan role/jabatan
- Pilih metode:
  - **Webcam**: Klik "Start Camera" lalu "Capture Photo"
  - **Upload**: Pilih file foto (multiple allowed)
- Klik thumbnail untuk hapus foto yang salah
- Submit untuk registrasi

## API Endpoints

| Method | Endpoint | Deskripsi |
|--------|----------|-----------|
| GET | `/` | Halaman scan absensi |
| GET | `/register` | Form registrasi user baru |
| POST | `/register` | Submit data registrasi (JSON) |
| POST | `/video_feed` | Proses frame untuk face recognition |

### POST `/register` Request Body
```json
{
    "name": "John Doe",
    "role": "Staff",
    "images": ["data:image/jpeg;base64,...", "..."]
}
```

### POST `/video_feed` Response
```json
// Success
{"status": "success", "name": "John Doe", "role": "Staff", "timestamp": "2025-12-30 18:30:00"}

// Cooldown aktif
{"status": "cooldown", "name": "John Doe"}

// Wajah tidak dikenal
{"status": "unknown"}
```

## Struktur Project

```
absen/
├── app.py              # Flask application (main entry point)
├── db_setup.py         # Database initialization script
├── templates/
│   ├── scan.html       # Halaman scan absensi
│   └── register.html   # Halaman registrasi user
└── venv/               # Virtual environment
```

## Konfigurasi

Environment variables yang didukung:

| Variable | Default | Deskripsi |
|----------|---------|-----------|
| `DB_USER` | postgres | PostgreSQL username |
| `DB_PASSWORD` | postgres | PostgreSQL password |
| `DB_HOST` | localhost | Database host |
| `DB_PORT` | 5432 | Database port |

## Troubleshooting

### Error: `face_recognition` gagal install
Install CMake dan Visual Studio Build Tools terlebih dahulu:
```bash
pip install cmake
pip install dlib
pip install face_recognition
```

### Error: Database connection refused
1. Pastikan PostgreSQL service berjalan
2. Verifikasi kredensial database
3. Cek firewall tidak memblok port 5432

### Error: Webcam tidak terdeteksi
- Izinkan akses kamera di browser
- Pastikan tidak ada aplikasi lain yang menggunakan kamera
