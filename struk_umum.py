"""Fungsi bersama: pembangkit struk simulasi, gangguan foto, OCR, dan uji konsistensi.
Semua data SIMULASI, tanpa data pribadi."""
import re, random, io
import numpy as np, cv2, pytesseract
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
# Tarif tenaga listrik rumah tangga nonsubsidi (Rp/kWh), dipakai sebagai nilai simulasi
TARIF = {'R1/900 VA': 1352.00, 'R1/1300 VA': 1444.70, 'R1/2200 VA': 1444.70, 'R1/3500 VA': 1699.53}
BBM = {'PERTALITE': 10000, 'PERTAMAX': 12500}   # harga simulasi Rp/liter
PPJ = 0.06; ADMIN = [2500, 3000]
NOMINAL = [20000, 50000, 100000, 200000, 300000, 500000, 1000000]   # pecahan token yang dijual

def rp(x): return 'Rp ' + f'{int(round(x)):,}'.replace(',', '.')
def koma(x, n): return f'{x:.{n}f}'.replace('.', ',')

def data_token(rng):
    gol = rng.choice(list(TARIF)); nominal = rng.choice([50000,100000,200000,300000,500000])
    admin = rng.choice(ADMIN); bayar = nominal + admin
    stroom = round(nominal / (1 + PPJ)); ppj = nominal - stroom
    kwh = round(stroom / TARIF[gol], 1)
    return dict(jenis='token', gol=gol, bayar=bayar, admin=admin, ppj=ppj, stroom=stroom, kwh=kwh,
                meter=''.join(rng.choice('0123456789') for _ in range(11)),
                token=' '.join(''.join(rng.choice('0123456789') for _ in range(4)) for _ in range(5)),
                nama=f'USAHA SIMULASI {rng.randint(100,999)}')

def data_spbu(rng):
    prod = rng.choice(list(BBM)); vol = round(rng.uniform(3, 40), 2); harga = BBM[prod]
    total = int(round(vol * harga, -2))
    return dict(jenis='spbu', produk=prod, harga=harga, vol=vol, total=total,
                spbu=f'{rng.randint(41,44)}.{rng.randint(500,599)}.{rng.randint(10,99)}',
                pompa=rng.randint(1,8), nota=rng.randint(100000,999999))

def baris(d):
    if d['jenis'] == 'token':
        return ['  STRUK PEMBELIAN LISTRIK PRABAYAR', '', f"NO METER    : {d['meter']}", f"NAMA        : {d['nama']}",
                f"TARIF/DAYA  : {d['gol']}", f"RP BAYAR    : {rp(d['bayar'])}", f"ADMIN BANK  : {rp(d['admin'])}",
                f"PPJ         : {rp(d['ppj'])}", f"RP STROOM   : {rp(d['stroom'])}", f"JML KWH     : {koma(d['kwh'],1)}",
                'STROOM/TOKEN:', f"  {d['token']}", '', '  INFORMASI HUBUNGI CALL CENTER 123']
    return ['       STRUK SPBU SIMULASI', f"     SPBU {d['spbu']}", '', f"NO NOTA     : {d['nota']}", f"POMPA       : {d['pompa']}",
            f"PRODUK      : {d['produk']}", f"HARGA/LITER : {rp(d['harga'])}", f"VOLUME      : {koma(d['vol'],2)} L",
            f"TOTAL       : {rp(d['total'])}", '', '     TERIMA KASIH']

def render(d, lebar=760, ukuran=26):
    L = baris(d); f = ImageFont.truetype(FONT, ukuran)
    img = Image.new('L', (lebar, 60 + 38 * len(L)), 255); g = ImageDraw.Draw(img)
    for i, t in enumerate(L): g.text((30, 30 + 38 * i), t, font=f, fill=20)
    return img

# ---------- gangguan foto ----------
def jpeg(img, q):
    b = io.BytesIO(); img.save(b, 'JPEG', quality=q); b.seek(0); return Image.open(b).convert('L')
def pudar(img):
    a = np.asarray(img).astype(np.float32); a = 255 - (255 - a) * 0.38; return Image.fromarray(np.clip(a + 18, 0, 255).astype(np.uint8))
def miring(img, rng): return img.rotate(rng.uniform(4, 5) * rng.choice([-1, 1]), expand=True, fillcolor=255, resample=Image.BICUBIC)
def derau(img, rng):
    a = np.asarray(img).astype(np.int16); n = np.random.default_rng(rng.randint(0, 10**6)).normal(0, 10, a.shape)
    return Image.fromarray(np.clip(a + n, 0, 255).astype(np.uint8))
SKENARIO = ['Bersih', 'Buram (Gaussian 1,6)', 'JPEG kualitas 30', 'Kertas termal pudar', 'Miring 4 sampai 5 derajat', 'Resolusi separuh', 'Gabungan lima gangguan']
def ganggu(img, s, rng):
    if s == 0: return img
    if s == 1: return img.filter(ImageFilter.GaussianBlur(1.6))
    if s == 2: return jpeg(img, 30)
    if s == 3: return pudar(img)
    if s == 4: return miring(img, rng)
    if s == 5: return img.resize((img.width // 2, img.height // 2), Image.BILINEAR)
    x = miring(pudar(img), rng).filter(ImageFilter.GaussianBlur(1.2)); return jpeg(derau(x, rng), 40)

# ---------- OCR dengan tiga varian prapemrosesan ----------
def varian(img, k):
    a = np.asarray(img)
    if k == 0: return a
    f = 3 if a.shape[1] < 500 else 2
    a = cv2.resize(a, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)
    if k == 1: return cv2.threshold(a, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    a = cv2.medianBlur(a, 3)
    # luruskan kemiringan dari sebaran piksel tinta
    b = cv2.threshold(a, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    b = cv2.dilate(b, np.ones((3, 25), np.uint8))   # satukan huruf jadi baris agar sudut terbaca
    pts = np.column_stack(np.where(b > 0))[:, ::-1].astype(np.float32)
    if len(pts) > 50:
        ang = cv2.minAreaRect(pts)[-1]; ang = ang - 90 if ang > 45 else ang
        M = cv2.getRotationMatrix2D((a.shape[1] / 2, a.shape[0] / 2), ang, 1)
        a = cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), borderValue=255)
    return cv2.threshold(a, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

def angka(s):
    s = s.replace('O', '0').replace('o', '0').replace('l', '1').replace('I', '1')
    return re.sub(r'[^0-9,]', '', s)
def rupiah(t, label):
    m = re.search('(?:' + label + r')[^:\n]*[:;]?\s*(?:R\s?P)?\s*([0-9OolI\.\,]+)', t)
    return int(angka(m.group(1)).replace(',', '')) if m and angka(m.group(1)).replace(',', '') else None
def desimal(t, label, n):
    # format ketat: angka bulat, koma, tepat n desimal (sesuai cetakan struk)
    m = re.search('(?:' + label + r')[^:\n]*[:;]?\s*([0-9OolI]{1,4}[,\.][0-9OolI]{%d})(?![0-9])' % n, t)
    if not m: return None
    return float(angka(m.group(1).replace('.', ',')).replace(',', '.'))

def baca(img, jenis):
    """Kembalikan (diterima, nilai, jumlah_varian_dipakai). Tidak pernah menebak."""
    for k in range(3):
        t = pytesseract.image_to_string(varian(img, k), config='--psm 6').upper()
        if jenis == 'token':
            g = re.search(r'R1\s*/\s*(\d{3,4})', t); gol = f'R1/{g.group(1)} VA' if g else None
            v = dict(gol=gol, bayar=rupiah(t, 'BAYAR'), admin=rupiah(t, 'ADMIN'), ppj=rupiah(t, r'PP[J\)D1I\]]'),
                     stroom=rupiah(t, 'STR00M|STROOM'), kwh=desimal(t, 'KWH', 1))
            if None not in v.values() and gol in TARIF and v['kwh'] > 0 and v['stroom'] > 0 and abs(v['stroom'] / TARIF[gol] - v['kwh']) <= 0.05 \
               and v['bayar'] == v['stroom'] + v['ppj'] + v['admin'] and v['stroom'] + v['ppj'] in NOMINAL:
                return True, v, k + 1
        else:
            v = dict(harga=rupiah(t, 'HARGA'), vol=desimal(t, 'V0LUME|VOLUME', 2), total=rupiah(t, 'T0TAL|TOTAL'))
            if None not in v.values() and v['harga'] in BBM.values() and v['vol'] > 0 and int(round(v['vol'] * v['harga'], -2)) == v['total']:
                return True, v, k + 1
    return False, None, 3

def benar(v, d):
    if d['jenis'] == 'token': return all(v[x] == d[x] for x in ('bayar', 'admin', 'ppj', 'stroom')) and abs(v['kwh'] - d['kwh']) < 1e-6
    return v['harga'] == d['harga'] and abs(v['vol'] - d['vol']) < 1e-6 and v['total'] == d['total']
