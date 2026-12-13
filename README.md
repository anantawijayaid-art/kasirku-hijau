# KASIRKU-HIJAU · kode uji

Purwarupa: `index.html` (GitHub Pages). Semua data contoh adalah SIMULASI.

| Berkas | Isi | Lampiran naskah |
|---|---|---|
| `hitungan.py` | Hitung ulang semua angka olahan (KUR, emisi Bu Rina, Prioritas 2, uji kepekaan) | Lampiran 2 |
| `struk_umum.py` | Pembangkit struk simulasi, tujuh gangguan foto, OCR Tesseract tiga varian, uji konsistensi | Lampiran 3 |
| `uji_struk.py` | 120 struk simulasi × 7 skenario (benih acak 2027) | Tabel 2, Lampiran 3 |
| `uji_manipulasi.py` | 120 struk bersih dengan kWh/volume dinaikkan 10% | Subbab 2.4 |
| `uji_struk_nyata.py` | Uji yang sama pada foto struk nyata + kunci jawaban manusia | Fase I |
| `struk_nyata_ocr.py` | Uji 19 struk nyata publik dengan aturan baca versi 2 | Lampiran 10 |

Kebutuhan: Python 3.10+, Tesseract 5.3, `pip install opencv-python pillow pytesseract numpy`, huruf DejaVu Sans Mono.

```
python3 hitungan.py
python3 uji_struk.py          # sekitar 3 menit pada 2 inti
python3 uji_manipulasi.py
python3 uji_struk_nyata.py foto kunci_jawaban.csv
python3 struk_nyata_ocr.py foto kunci_jawaban_struk_nyata.csv
```

Uji konsistensi: kWh = stroom ÷ tarif golongan (toleransi 0,05 kWh); bayar = stroom + PPJ + admin; stroom + PPJ harus pecahan token yang dijual; volume × harga = total (dibulatkan ke ratusan); harga harus ada di daftar harga BBM; angka harus tercetak dengan format desimal struk. Struk yang gagal tidak pernah ditebak.

## Uji pada 19 struk nyata publik (Lampiran 10)
`struk_nyata_ocr.py` memakai aturan versi 2 yang disesuaikan dengan format nyata: kWh dibulatkan ke atas ke 0,1; pajak PPJ/PBJT-TL; format token bruto dengan tepat satu tarif PBJT; toleransi SPBU setengah satuan terakhir volume. Hasil: 11/19 diterima, 0 angka salah lolos (`hasil_struk_nyata.csv`). Kunci jawaban berisi angka uji saja (`kunci_jawaban_struk_nyata.csv`); gambar dan alamat sumber tidak diunggah karena memuat data pribadi pihak lain. Aturan baca disusun pada sampel yang sama, sehingga tingkat penerimaan bersifat optimistis.
