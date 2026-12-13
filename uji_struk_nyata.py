"""Uji KASIR-Pindai pada FOTO STRUK NYATA.
Cara pakai:
  1. Taruh foto struk di folder foto/ (jpg/png), satu struk per foto, difoto dengan ponsel biasa.
  2. Isi kunci_jawaban.csv dengan angka yang dibaca MANUSIA dari struk (bukan dari OCR):
       berkas,jenis,gol,bayar,admin,ppj,stroom,kwh,harga,vol,total
       token_01.jpg,token,R1/1300 VA,102500,2500,5660,94340,65.3,,,
       spbu_01.jpg,spbu,,,,,,,10000,13.88,138800
  3. Jalankan: python3 uji_struk_nyata.py foto kunci_jawaban.csv
Keluaran: tingkat penerimaan, angka salah lolos, dan berkas hasil_struk_nyata.csv.
Samarkan nomor meter, IDPEL, nama, dan nomor token SEBELUM foto dibagikan atau diunggah.
Catatan: struk SPBU dan token di lapangan bisa berbeda tata letak dari struk simulasi;
bila penerimaan rendah karena label berbeda, sesuaikan pola label di struk_umum.py, lalu uji ulang
SELURUH foto, bukan hanya yang gagal."""
import csv, sys, os
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from struk_umum import baca, TARIF, BBM

def cocok(v, k):
    if k['jenis'] == 'token':
        return all(int(v[x]) == int(k[x]) for x in ('bayar', 'admin', 'ppj', 'stroom')) and abs(v['kwh'] - float(k['kwh'])) < 1e-6
    return int(v['harga']) == int(k['harga']) and abs(v['vol'] - float(k['vol'])) < 1e-6 and int(v['total']) == int(k['total'])

if __name__ == '__main__':
    folder, kunci = sys.argv[1], sys.argv[2]
    rows = list(csv.DictReader(open(kunci, encoding='utf-8')))
    out, n, terima, salah = [], 0, 0, 0
    for k in rows:
        img = Image.open(os.path.join(folder, k['berkas'])).convert('L')
        ok, v, var = baca(img, k['jenis'])
        s = bool(ok and not cocok(v, k)); n += 1; terima += ok; salah += s
        out.append(dict(berkas=k['berkas'], jenis=k['jenis'], diterima=ok, salah_lolos=s, varian=var))
    with open('hasil_struk_nyata.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=out[0].keys()); w.writeheader(); w.writerows(out)
    for j in ('token', 'spbu'):
        r = [o for o in out if o['jenis'] == j]
        if r: print(f"{j:6} diterima {sum(o['diterima'] for o in r)}/{len(r)}, salah lolos {sum(o['salah_lolos'] for o in r)}")
    print(f"TOTAL diterima {terima}/{n} = {terima/n*100:.1f}%, salah lolos {salah}, ke jalur cadangan {n-terima}")
