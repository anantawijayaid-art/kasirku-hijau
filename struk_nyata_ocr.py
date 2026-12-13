"""Uji KASIR-Pindai pada gambar struk nyata dari sumber publik.
Aturan versi 2, disesuaikan dengan format nyata:
- Token, format A (stroom dan PPJ/PBJT-TL tercetak): bayar = stroom + PPJ + PPN + materai + angsuran + admin,
  dan kWh = pembulatan ke atas (stroom / tarif) ke 0,1 kWh.
- Token, format B (hanya 'RP TOKEN' bruto): kWh = pembulatan ke atas (token / (1 + r) / tarif) ke 0,1
  untuk tepat SATU tarif PBJT r dari {0, 3, 5, 6, 8, 10} persen; bayar = token + admin bila tercetak.
- Tarif per kWh hanya dari tabel golongan yang diketahui; golongan lain -> jalur cadangan.
- SPBU: |volume x harga - total| <= setengah satuan terakhir volume x harga, volume 0 < v <= 200 L,
  harga Rp5.000-Rp25.000 per liter (rentang eceran BBM 2022-2026, pengganti daftar harga per tanggal).
Struk yang gagal tidak pernah ditebak."""
import re, sys, os, csv, math
import numpy as np, cv2, pytesseract
from PIL import Image
TARIF = {'R1M/900': 1352.00, 'R1/900': 1352.00, 'R1/1300': 1444.70, 'R1/2200': 1444.70,
         'R1/3500': 1699.53, 'R1/5500': 1699.53}
PBJT = [0, 0.03, 0.05, 0.06, 0.08, 0.10]

def varian(a, k):
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    if k == 0: return g
    g = cv2.resize(g, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    if k == 1: return cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    return cv2.adaptiveThreshold(cv2.medianBlur(g, 3), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 41, 15)

def rupiah(s):
    """'RP. 200.000,00' 'IDR 203,000.00' 'Rp 4.546,00' 'Rp. 215,100' '18181' -> int rupiah."""
    s = s.upper().replace('O', '0')
    m = re.search(r'\d[\d\.,]*(?:[\.,]\s\d{3}(?!\d))*(?:,\s?\d{2}(?!\d))?', s)
    if not m: return None
    t = m.group(0).replace(' ', '').rstrip('.,')
    t = re.sub(r'[\.,]\d{2}$', '', t) if re.search(r'[\.,]\d{2}$', t) and not re.search(r'[\.,]\d{3}$', t) else t
    t = re.sub(r'[\.,]', '', t)
    return int(t) if t else None

def desimal(s, maks):
    s = s.upper().replace('O', '0')
    m = re.search(r'\d{1,4}(?:[\.,]\s?\d{1,3})?', s)
    if not m: return None, 0
    t = m.group(0).replace(' ', ''); d = len(re.split(r'[\.,]', t)[1]) if re.search(r'[\.,]', t) else 0
    v = float(t.replace(',', '.'))
    return (v, d) if 0 < v <= maks else (None, 0)

def nilai(baris, pola):
    for b in baris:
        m = re.search(pola + r'\s*[:;]?\s*(.*)$', b, re.I)
        if m and m.group(1).strip(): return m.group(1)
    return None

def ceil1(x): return math.ceil(round(x * 10, 6)) / 10

def cek_token(t):
    L = [x for x in t.splitlines() if x.strip()]
    tt = re.sub(r'R[I1l]{1,2}M', 'R1M', t.upper().replace('O', '0'))
    tt = re.sub(r'R[Il]/', 'R1/', tt)
    g = re.search(r'(R1M?|R2|R3)\s*/\s*([0-9\.]{3,7})', tt)
    gol = None
    if g:
        daya = re.sub(r'\D', '', g.group(2).split('.')[0]); gol = f"{g.group(1)}/{int(daya)}" if daya else None
    tarif = TARIF.get(gol)
    if not tarif: return None
    f = lambda p: (lambda v: rupiah(v) if v else None)(nilai(L, p))
    kw = nilai(L, r'(?:J\w{1,3}\s*KWH|JUMLAH\s*KWH)')
    kwh, _ = desimal(kw, 5000) if kw else (None, 0)
    if kwh is None: return None
    bayar = f(r'(?:RP\s*BAYAR|TOTAL\s*BAYAR|TOTAL\s*TAGIHAN)')
    admin = f(r'(?:ADMIN\s*BANK|BIAYA\s*ADM\w*|^\s*ADMIN)') or 0
    stroom = f(r'RP\s*STR[0O]{2}M(?:/TOKEN)?')
    ppj = f(r'(?:PPJ|PBJT-?TL)')
    lain = sum(x or 0 for x in (f(r'^\s*PPN'), f(r'METERAI'), f(r'ANGSURAN')))
    if stroom is not None and ppj is not None:                         # format A
        if bayar == stroom + ppj + lain + admin and kwh == ceil1(stroom / tarif):
            return dict(gol=gol, bayar=bayar, admin=admin, ppj=ppj, stroom=stroom, kwh=kwh)
        return None
    tok = f(r'RP\s*T[0O]KEN')                                          # format B
    if tok is None: return None
    cocok = [r for r in PBJT if kwh == ceil1(tok / (1 + r) / tarif)]
    if len(cocok) != 1: return None
    if bayar is not None and bayar != tok + admin + lain: return None
    if bayar is None: return None
    return dict(gol=gol, bayar=bayar, admin=admin, token_bruto=tok, kwh=kwh, pbjt=cocok[0])

def cek_spbu(t):
    L = [x for x in t.splitlines() if x.strip()]
    h = nilai(L, r'(?:HARGA\s*/\s*LI\w*|UNIT\s*PRICE[^:\d]*)'); harga = rupiah(h) if h else None
    v = nilai([x for x in L if not re.search(r'HARGA|PRICE', x, re.I)], r'(?:^\s*V[0Oo]L\w*[^:\d]*|^\s*LITER)')
    vol, d = desimal(re.sub(r'\(L\)', '', v), 200) if v else (None, 0)
    tt = nilai(L, r'(?:TOTAL\s*HARGA|SUB\s*TOTAL|AMOUNT[^:\d]*|^\s*TOTAL(?!\s*BAYAR))'); total = rupiah(tt) if tt else None
    if None in (harga, vol, total) or not (5000 <= harga <= 25000) or total <= 0 or d == 0: return None
    if abs(vol * harga - total) <= harga * 0.5 * 10 ** -d:
        return dict(harga=harga, vol=vol, total=total)
    return None

def baca(path, jenis):
    a = np.asarray(Image.open(path).convert('RGB'))
    for k in range(3):
        t = pytesseract.image_to_string(varian(a, k), config='--psm 6')
        r = cek_token(t) if jenis == 'token' else cek_spbu(t)
        if r: return r, k + 1
    return None, 3

def benar(r, k):
    if k['jenis'] == 'spbu':
        return r['harga'] == int(k['harga']) and abs(r['vol'] - float(k['vol'])) < 1e-9 and r['total'] == int(k['total'])
    if 'stroom' in r:
        return r['stroom'] == int(k['stroom']) and r['ppj'] == int(k['ppj']) and r['bayar'] == int(k['bayar']) and abs(r['kwh'] - float(k['kwh'])) < 1e-9
    return r['token_bruto'] == int(k['token_bruto']) and r['bayar'] == int(k['bayar']) and abs(r['kwh'] - float(k['kwh'])) < 1e-9

if __name__ == '__main__':
    folder, kunci = sys.argv[1], sys.argv[2]
    hasil = []
    for k in csv.DictReader(open(kunci, encoding='utf-8')):
        r, var = baca(os.path.join(folder, k['berkas'] + '.png'), k['jenis'])
        hasil.append(dict(berkas=k['berkas'], jenis=k['jenis'], sumber=k['sumber_jenis'], diterima=bool(r),
                          salah_lolos=bool(r and not benar(r, k)), varian=var, catatan=k['catatan']))
        print(k['berkas'], 'DITERIMA' if r else 'cadangan', 'SALAH' if hasil[-1]['salah_lolos'] else '', r or '')
    with open('hasil_struk_nyata.csv', 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=hasil[0].keys()); w.writeheader(); w.writerows(hasil)
    for j in ('token', 'spbu'):
        r = [h for h in hasil if h['jenis'] == j]
        print(f"{j}: diterima {sum(h['diterima'] for h in r)}/{len(r)}, salah lolos {sum(h['salah_lolos'] for h in r)}")
    n = len(hasil); a = sum(h['diterima'] for h in hasil)
    print(f"TOTAL diterima {a}/{n}, salah lolos {sum(h['salah_lolos'] for h in hasil)}, jalur cadangan {n-a}")
