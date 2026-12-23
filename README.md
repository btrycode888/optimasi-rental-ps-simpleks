# optimasi-rental-ps-simpleks
Aplikasi desktop Python (PySide6) untuk optimasi pendapatan rental PS menggunakan Metode Simpleks Primal - Dibuat oleh Kelompok 1 Kelas 2B 


# Optimasi Pendapatan Rental PS — Metode Simpleks Primal

Program desktop berbasis **Python (PySide6)** yang dibuat untuk proyek UAS mata kuliah **Riset Operasi**. Aplikasi ini mengimplementasikan algoritma **Metode Simpleks (*from scratch*)** untuk memaksimalkan pendapatan harian rental PS berdasarkan batasan sumber daya.

## Model Matematika
- **Variabel Keputusan:**
  - `x1`: Unit/jam sewa PS3 (Rp5.000/jam)
  - `x2`: Unit/jam sewa PS4 (Rp10.000/jam)
  - `x3`: Unit/jam sewa PS5 (Rp30.000/jam)
- **Fungsi Tujuan:** `Max Z = 5000x1 + 10000x2 + 30000x3`
- **Kendala:**
  1. Daya Listrik: `120x1 + 180x2 + 250x3 <= 1800` Watt
  2. Kapasitas PS3: `x1 <= 8` unit
  3. Kapasitas PS4: `x2 <= 4` unit
  4. Kapasitas PS5: `x3 <= 2` unit
  5. Batas Jam Buka: `x1 + x2 + x3 <= 12` jam

## Cara Menjalankan Program
1. Pastikan Python 3.x sudah terinstal.
2. Instal library yang dibutuhkan:
   ```bash
   pip install -r requirements.txt
3. Jalankan RO_RentalPS_Simpleks.py
