# SIMRS Sobri - Sistem Informasi Manajemen Rumah Sakit

## Tentang SIMRS Sobri
SIMRS Sobri adalah Sistem Informasi Manajemen Rumah Sakit yang dikembangkan oleh dr. Sobri. Sistem ini mencakup seluruh aspek manajemen rumah sakit dari front office hingga back office.

## Fitur Utama
1. Front Office
   - Antrean (Pendaftaran, Penunjang, Kasir, Apotek)
   - Pendaftaran (Rawat Jalan, Rawat Inap, Gawat Darurat)
   - Rawat Jalan & Inap
   - IGD
   - Laboratorium
   - Radiologi
   - Bedah Sentral
   - Apotek
   - Kasir
   - Gudang Farmasi
   - Rekam Medik
   - Inventory
   - Sistem Administrasi

2. Back Office
   - Asuransi Penjamin
   - Gudang Umum
   - Pengadaan/Pembelian
   - Akuntansi
   - Keuangan

3. Pelayanan 1 & 2
   - Ambulans
   - Pemulasaran Jenazah
   - Persalinan
   - Gizi
   - Sistem Informasi Eksekutif
   - Asuhan Keperawatan
   - Sterilisasi
   - Perawatan Intensif
   - Bank Darah
   - Rehabilitasi Medik
   - Anastesi

4. Informasi
   - Informasi Umum
   - SMS Gateway dan Email
   - Mobile Patients
   - Mobile Doctor

## Persyaratan Sistem
- Python 3.8 atau lebih tinggi
- MySQL 8.0 atau lebih tinggi
- Windows 10/11

## Instalasi
1. Clone repository ini
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Buat database MySQL sesuai dengan schema yang disediakan
4. Konfigurasi koneksi database di file config.py
5. Jalankan aplikasi:
   ```
   python main.py
   ```

## Pembuatan Executable
Untuk membuat file executable (.exe):
```
pyinstaller --onefile --windowed main.py
```

## Author
dr. Sobri

## Lisensi
Hak Cipta © 2024 dr. Sobri. All rights reserved. 