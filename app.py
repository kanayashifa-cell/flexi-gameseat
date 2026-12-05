"""
Flexi GameSeat - toko game seat modular.
Jalankan: streamlit run app.py

Penempatan gambar (opsional, otomatis dibuat saat app jalan):
  assets/modules/<modul>.png   PNG transparan per modul, ukuran kanvas sama (mis. 1200x800)
                               nama: kursi, monitor, keyboard, racing_wheel, flight_sim
  assets/combo/<kombinasi>.png gambar utuh per kombinasi (prioritas lebih tinggi dari layer)
                               nama = modul digabung "_" urutan: kursi, monitor, keyboard, racing_wheel, flight_sim
                               contoh: kursi_monitor_keyboard.png  (png/jpg/jpeg/webp)
Prioritas tampilan: gambar combo -> layer PNG -> ilustrasi bawaan.
Akun owner awal: owner / flexi2025
"""
import os
import base64
import hashlib
import random
from copy import deepcopy
from datetime import datetime

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Flexi GameSeat", page_icon="🏁", layout="wide", initial_sidebar_state="collapsed")

_v = tuple(int(x) for x in st.__version__.split(".")[:2])
FW = {"width": "stretch"} if _v >= (1, 50) else {"use_container_width": True}

# ══════════════════════════════════════════════
# DATA & ATURAN
# ══════════════════════════════════════════════
ORDER = ["kursi", "monitor", "keyboard", "racing_wheel", "flight_sim"]
CONTROLLERS = ["keyboard", "racing_wheel", "flight_sim"]
Z_INDEX = {"kursi": 1, "keyboard": 2, "racing_wheel": 2, "flight_sim": 2, "monitor": 3}
ASSET_LAYER, ASSET_COMBO = "assets/modules", "assets/combo"
os.makedirs(ASSET_LAYER, exist_ok=True)
os.makedirs(ASSET_COMBO, exist_ok=True)

MODULES_DEFAULT = {
    "kursi": {"name": "Kursi Simulator", "price": 2500000, "stock": 10, "emoji": "💺", "active": True,
              "desc": "Rangka baja dan jok bucket. Modul dasar yang wajib ada di setiap rakitan.",
              "cocok": "Semua pemain. Ini fondasi seluruh rakitan.",
              "specs": [("Rangka", "Baja karbon, powder coat"), ("Jok", "Bucket semi-kulit, jahitan kontras"),
                        ("Penyetelan", "Sandaran dan jarak jok"), ("Roda", "4 caster dengan pengunci"),
                        ("Beban maks.", "120 kg")]},
    "monitor": {"name": "Monitor Lengkung 32\"", "price": 3000000, "stock": 8, "emoji": "🖥️", "active": True,
                "desc": "Layar lengkung untuk pandangan luas, terpasang di lengan penyangga rangka.",
                "cocok": "Balap dan penerbangan yang menuntut imersi.",
                "specs": [("Ukuran", "32 inci lengkung 1000R"), ("Resolusi", "QHD 2560 x 1440"),
                          ("Refresh rate", "165 Hz"), ("Dudukan", "Lengan penyangga di rangka")]},
    "keyboard": {"name": "Keyboard Gaming", "price": 800000, "stock": 20, "emoji": "⌨️", "active": True,
                 "desc": "Kontroler paling ringkas dengan tray lipat di sisi kursi.",
                 "cocok": "Game strategi, FPS, dan penggunaan harian.",
                 "specs": [("Tipe", "Mekanikal 75%"), ("Koneksi", "USB-C"), ("Dudukan", "Tray lipat di sisi kursi")]},
    "racing_wheel": {"name": "Racing Wheel", "price": 3500000, "stock": 6, "emoji": "🏎️", "active": True,
                     "desc": "Setir force feedback lengkap dengan set pedal untuk sensasi balap.",
                     "cocok": "Penggemar balap dan simulasi berkendara.",
                     "specs": [("Putaran", "900 derajat"), ("Umpan balik", "Force feedback"),
                               ("Pedal", "Gas, rem, kopling"), ("Dudukan", "Rangka depan kursi")]},
    "flight_sim": {"name": "Flight Simulator", "price": 4500000, "stock": 4, "emoji": "✈️", "active": True,
                   "desc": "Joystick dan throttle dua tangan ala kokpit pesawat.",
                   "cocok": "Penggemar simulasi penerbangan dan game luar angkasa.",
                   "specs": [("Kontrol", "Joystick + throttle (HOTAS)"), ("Tombol", "28 tombol terprogram"),
                             ("Dudukan", "Lengan di sisi kiri dan kanan kursi")]},
}
PRESETS = [("Starter", "Kursi saja", ["kursi"]),
           ("Desktop", "Kursi, monitor, keyboard", ["kursi", "monitor", "keyboard"]),
           ("Racing", "Kursi, monitor, racing wheel", ["kursi", "monitor", "racing_wheel"]),
           ("Pilot", "Kursi, monitor, flight simulator", ["kursi", "monitor", "flight_sim"])]
STATUSES = ["Menunggu Pembayaran", "Dikemas", "Dikirim", "Selesai", "Dibatalkan"]
ONGKIR = {"Surabaya": 100000, "Malang": 150000, "Semarang": 200000, "Jakarta": 250000, "Bandung": 250000, "Lainnya": 350000}

PRESS = [
    {"outlet": "CNN Indonesia", "judul": "Game seat modular yang bisa tumbuh mengikuti setup pemain",
     "kutipan": "Pendekatan modularnya membuat pemain tidak perlu membeli ulang saat ingin berganti genre."},
    {"outlet": "detikInet", "judul": "Flexi GameSeat, kursi simulasi yang bisa dirakit sesuai selera",
     "kutipan": "Kursi kokoh dengan dudukan yang rapi untuk monitor dan kontroler."},
    {"outlet": "Kompas Tekno", "judul": "Rakit sendiri rig balap dan pesawat dalam satu platform",
     "kutipan": "Aturan kombinasi yang jelas memudahkan pembeli baru menentukan pilihan."},
]
REVIEWS_SEED = [
    {"nama": "Rizky Pratama", "kota": "Surabaya", "rating": 5, "kombinasi": "Kursi, Monitor, Racing Wheel",
     "teks": "Awalnya cuma beli kursinya, dua bulan kemudian tinggal tambah racing wheel tanpa bongkar apa-apa. Kokoh dan pas."},
    {"nama": "Hana Safitri", "kota": "Semarang", "rating": 5, "kombinasi": "Kursi, Monitor, Keyboard",
     "teks": "Posisi duduknya nyaman untuk main berjam-jam. Penjelasan kombinasinya di web sangat membantu waktu memilih."},
    {"nama": "Andi Wijaya", "kota": "Bandung", "rating": 4, "kombinasi": "Kursi, Monitor, Flight Simulator",
     "teks": "Throttle dan joystick-nya terpasang mantap di sisi kursi. Perakitan sendiri gampang, panduannya jelas."},
    {"nama": "Dewi Lestari", "kota": "Jakarta", "rating": 5, "kombinasi": "Kursi, Keyboard",
     "teks": "Mulai dari paket paling hemat dulu, nanti upgrade bertahap. Pengirimannya cepat dan packing aman."},
    {"nama": "Budi Santoso", "kota": "Malang", "rating": 5, "kombinasi": "Kursi, Racing Wheel",
     "teks": "Setirnya tidak goyang sama sekali, rasanya seperti kokpit sungguhan. Layanan adminnya ramah."},
    {"nama": "Sari Indah", "kota": "Surabaya", "rating": 4, "kombinasi": "Kursi",
     "teks": "Joknya empuk dan sandarannya bisa disetel. Beli kursi dulu, modul lain menyusul."},
]
FAQ = [
    ("Apa saja kombinasi yang bisa dipilih?",
     "Kursi adalah modul dasar. Di atasnya kamu bisa menambah monitor (opsional) dan satu kontroler: keyboard, racing wheel, atau flight simulator. Total ada 8 kombinasi."),
    ("Kenapa keyboard, racing wheel, dan flight simulator tidak bisa dipasang bersamaan?",
     "Ketiganya memakai titik dudukan yang sama pada rangka dan posisi tangan yang berbeda. Dengan satu kontroler, posisi duduk dan jangkauan tetap ergonomis dan rangka tetap stabil."),
    ("Bisakah saya membeli kursi dulu lalu menambah modul nanti?",
     "Bisa. Semua modul dirancang saling cocok, jadi kamu bisa upgrade kapan saja tanpa membongkar rangka."),
    ("Apakah produk dikirim sudah terpasang?",
     "Produk dikirim dalam kondisi terurai dengan panduan perakitan bergambar. Perakitan rata-rata selesai dalam 30 sampai 45 menit dengan alat yang disertakan."),
    ("Berapa lama garansinya?",
     "Rangka dan modul bergaransi 12 bulan untuk kerusakan produksi. Klaim bisa diajukan lewat WhatsApp dengan menyertakan nomor pesanan."),
    ("Metode pembayaran apa yang tersedia?",
     "Transfer BCA, Transfer Mandiri, QRIS, dan COD untuk wilayah tertentu."),
    ("Berapa ruang yang dibutuhkan?",
     "Rakitan paling lengkap membutuhkan area sekitar 1,5 x 1,2 meter. Rakitan kursi saja cukup di area 1 x 1 meter."),
]


def sort_sel(sel):
    return [k for k in ORDER if k in sel]


def validate(sel):
    errs = []
    if sel and "kursi" not in sel:
        errs.append("Kursi simulator wajib dipasang sebagai dasar.")
    if len([c for c in sel if c in CONTROLLERS]) > 1:
        errs.append("Keyboard, racing wheel, dan flight simulator tidak bisa dipasang bersamaan.")
    return errs


def valid_combos():
    out = []
    for ctrl in [None] + CONTROLLERS:
        for mon in (False, True):
            out.append(sort_sel(["kursi"] + (["monitor"] if mon else []) + ([ctrl] if ctrl else [])))
    return out


# ══════════════════════════════════════════════
# STORE (dibagi antar sesi)
# ══════════════════════════════════════════════
def h(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


@st.cache_resource
def get_store():
    mods = deepcopy(MODULES_DEFAULT)
    seed = [("Rizky Pratama", "Surabaya", ["kursi", "monitor", "racing_wheel"], "Selesai", "2026-10-03 10:12"),
            ("Dewi Lestari", "Jakarta", ["kursi", "keyboard"], "Selesai", "2026-10-21 14:40"),
            ("Hana Safitri", "Semarang", ["kursi", "monitor", "keyboard"], "Selesai", "2026-11-05 09:05"),
            ("Andi Wijaya", "Bandung", ["kursi", "monitor", "flight_sim"], "Dikirim", "2026-11-28 16:22"),
            ("Sari Indah", "Surabaya", ["kursi"], "Dikemas", "2026-12-02 11:30"),
            ("Budi Santoso", "Malang", ["kursi", "racing_wheel"], "Menunggu Pembayaran", "2026-12-04 19:48")]
    orders = []
    for i, (nm, city, sel, stt, tgl) in enumerate(seed):
        pr = sum(mods[k]["price"] for k in sel)
        orders.append({"id": f"FGS{20001 + i}", "user": "-", "nama": nm, "hp": "-", "alamat": city, "kota": city,
                       "bayar": "Transfer BCA", "items": [{"modules": sel, "price": pr}], "ongkir": ONGKIR[city],
                       "total": pr + ONGKIR[city], "status": stt, "tanggal": tgl, "reviewed": True})
    return {"users": {"owner": {"password": h("flexi2025"), "name": "Admin Flexi", "email": "admin@flexigameseat.id",
                                "kota": "Surabaya", "role": "owner", "registered_at": "2026-01-01 00:00"}},
            "modules": mods, "orders": orders, "reviews": deepcopy(REVIEWS_SEED)}


STORE = get_store()

for k, v in {"user": None, "role": None, "nav": "Beranda", "cart": [], "cfg": []}.items():
    st.session_state.setdefault(k, v)


# ══════════════════════════════════════════════
# HELPER
# ══════════════════════════════════════════════
def html(s):
    st.markdown(s, unsafe_allow_html=True)


def fmt(v):
    return f"Rp {v:,.0f}".replace(",", ".")


def price_of(sel):
    return sum(STORE["modules"][k]["price"] for k in sel)


def name_of(sel, sep=" + "):
    return sep.join(STORE["modules"][k]["name"] for k in sel)


def stars(n):
    return "★" * n + "☆" * (5 - n)


def kbox(key):
    try:
        return st.container(key=key)
    except TypeError:
        return st.container()


def find_file(base):
    for ext in ("png", "jpg", "jpeg", "webp"):
        if os.path.exists(f"{base}.{ext}"):
            return f"{base}.{ext}"
    return None


def data_uri(path):
    ext = path.rsplit(".", 1)[-1].lower()
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}[ext]
    with open(path, "rb") as f:
        return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"


def go(page):
    st.session_state.nav = page


def brand(size=1.6):
    return f'<div class="brand" style="font-size:{size}rem"><span class="f">FLEXI</span><span class="g">GameSeat</span></div>'


SVG_PARTS = {
    "kursi": '<ellipse cx="150" cy="352" rx="112" ry="8" fill="#000" opacity=".12"/>'
             '<path d="M70 118Q70 98 94 98H128Q154 98 156 124L168 266H74Z" fill="#1F2328"/>'
             '<path d="M98 130H134L142 248H94Z" fill="#FF6A00"/>'
             '<rect x="68" y="262" width="176" height="30" rx="13" fill="#1F2328"/>'
             '<path d="M80 266H232" stroke="#FF6A00" stroke-width="2.5" stroke-linecap="round"/>'
             '<rect x="118" y="292" width="96" height="40" rx="6" fill="#343A40"/>'
             '<circle cx="130" cy="342" r="7" fill="#6B7280"/><circle cx="202" cy="342" r="7" fill="#6B7280"/>',
    "monitor": '<rect x="290" y="66" width="236" height="124" rx="9" fill="#1F2328"/>'
               '<rect x="298" y="74" width="220" height="108" rx="4" fill="#27425F"/>'
               '<path d="M298 74H430L380 182H298Z" fill="#fff" opacity=".1"/>'
               '<rect x="400" y="190" width="16" height="34" fill="#343A40"/>'
               '<rect x="362" y="224" width="92" height="8" rx="4" fill="#343A40"/>',
    "keyboard": '<rect x="286" y="268" width="196" height="36" rx="7" fill="#1F2328"/>'
                '<path d="M298 279H470M298 292H470" stroke="#9CA3AF" stroke-width="4" stroke-dasharray="9 5"/>'
                '<rect x="286" y="300" width="196" height="4" rx="2" fill="#FF6A00"/>',
    "racing_wheel": '<rect x="368" y="300" width="34" height="34" rx="4" fill="#343A40"/>'
                    '<circle cx="385" cy="270" r="40" fill="none" stroke="#1F2328" stroke-width="9"/>'
                    '<path d="M385 227V238" stroke="#FF6A00" stroke-width="5"/>'
                    '<path d="M385 270L355 290M385 270L415 290" stroke="#1F2328" stroke-width="6"/>'
                    '<circle cx="385" cy="270" r="10" fill="#343A40"/>'
                    '<rect x="300" y="332" width="30" height="16" rx="4" fill="#343A40"/>'
                    '<rect x="338" y="332" width="30" height="16" rx="4" fill="#343A40"/>',
    "flight_sim": '<rect x="340" y="316" width="84" height="16" rx="5" fill="#343A40"/>'
                  '<rect x="375" y="250" width="14" height="68" rx="6" fill="#1F2328"/>'
                  '<circle cx="382" cy="242" r="17" fill="#1F2328"/><circle cx="382" cy="238" r="5" fill="#FF6A00"/>'
                  '<rect x="452" y="268" width="22" height="64" rx="6" fill="#343A40"/>'
                  '<rect x="448" y="258" width="30" height="16" rx="5" fill="#FF6A00"/>',
}


def preview_html(sel):
    box = '<div class="stage">{}</div>'
    if not sel:
        return box.format('<div class="stage-empty">Tambahkan Kursi Simulator untuk mulai merakit</div>')
    combo = find_file(f"{ASSET_COMBO}/{'_'.join(sort_sel(sel))}")
    if combo:
        return box.format(f'<img src="{data_uri(combo)}" class="stage-img">')
    layers = {k: find_file(f"{ASSET_LAYER}/{k}") for k in sel}
    if all(layers.values()):
        return box.format("".join(f'<img src="{data_uri(layers[k])}" class="stage-img" style="z-index:{Z_INDEX[k]}">'
                                  for k in sort_sel(sel)))
    svg = "".join(SVG_PARTS[k] for k in sort_sel(sel))
    return box.format(f'<svg viewBox="0 0 600 400" class="stage-img">{svg}</svg>')


# ══════════════════════════════════════════════
# STYLE
# ══════════════════════════════════════════════
html("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:ital,wght@0,400;0,500;0,600;0,700;0,800;1,800&display=swap');
:root{--o:#FF6A00;--o2:#E85D00;--ot:#FFF3EA;--tx:#1F2328;--mut:#6B7280;--line:#F0E2D6;}
html,body,.stApp{background:#fff;color:var(--tx);}
.stApp,.stApp p,.stApp li,.stApp label,.stApp button,.stApp input,.stApp textarea,.stApp h1,.stApp h2,.stApp h3,.stApp h4,
.stApp td,.stApp th,.stApp [data-baseweb] div{font-family:'Montserrat',sans-serif!important;}
[data-testid="stSidebar"],[data-testid="collapsedControl"],[data-testid="stSidebarCollapsedControl"],[data-testid="stHeader"],
[data-testid="stToolbar"],[data-testid="stStatusWidget"],#MainMenu,footer{display:none!important;}
.stApp [data-stale="true"]{opacity:1!important;transition:none!important;}
.block-container{max-width:1180px;padding:0 1.4rem 2rem;}
h1,h2,h3,h4{color:var(--tx)!important;font-weight:800!important;letter-spacing:-.01em;}
h2{margin-top:.6rem;}

/* Tombol */
.stButton>button,.stFormSubmitButton>button,.stLinkButton>a{border-radius:999px;font-weight:600;font-size:.92rem;padding:.55rem 1.4rem;
  border:1.5px solid var(--o);background:#fff;color:var(--o)!important;transition:all .25s cubic-bezier(.4,0,.2,1);}
.stButton>button p,.stFormSubmitButton>button p{color:inherit!important;font-weight:600;}
.stButton>button:hover,.stFormSubmitButton>button:hover,.stLinkButton>a:hover{background:var(--ot);border-color:var(--o);
  transform:translateY(-1px);box-shadow:0 8px 18px rgba(255,106,0,.16);color:var(--o)!important;}
.stButton>button:is([kind="primary"],[data-testid="stBaseButton-primary"]),
.stFormSubmitButton>button:is([kind="primaryFormSubmit"],[data-testid="stBaseButton-primaryFormSubmit"]){
  background:linear-gradient(135deg,#FF8A3D,#FF6A00);color:#fff!important;border-color:transparent;box-shadow:0 10px 22px rgba(255,106,0,.28);}
.stButton>button:is([kind="primary"],[data-testid="stBaseButton-primary"]):hover,
.stFormSubmitButton>button:is([kind="primaryFormSubmit"],[data-testid="stBaseButton-primaryFormSubmit"]):hover{
  background:linear-gradient(135deg,#FF7A24,#E85D00);color:#fff!important;box-shadow:0 14px 28px rgba(255,106,0,.38);}
.stButton>button:active,.stFormSubmitButton>button:active{transform:scale(.97);}
.stButton>button:disabled{opacity:.45;box-shadow:none;transform:none;}
.stButton>button:focus-visible{outline:2px solid var(--o);outline-offset:2px;}

/* Navbar */
.st-key-topbar{position:sticky;top:0;z-index:100;background:rgba(255,255,255,.94);backdrop-filter:blur(10px);
  border-bottom:1px solid var(--line);padding:.65rem 0;margin-bottom:1.2rem;}
.st-key-topbar [data-testid="stHorizontalBlock"]{align-items:center;}
.st-key-nav .stButton>button{border-color:transparent;background:transparent;color:var(--tx)!important;box-shadow:none;padding:.45rem .6rem;font-size:.86rem;}
.st-key-nav .stButton>button:hover{background:var(--ot);color:var(--o)!important;transform:none;box-shadow:none;}
.st-key-nav .stButton>button:is([kind="primary"],[data-testid="stBaseButton-primary"]){background:var(--ot);color:var(--o)!important;box-shadow:none;}

/* Komponen */
.brand{font-family:'Montserrat',sans-serif;font-style:italic;font-weight:800;line-height:1;display:inline-block;}
.brand .f{display:block;color:var(--o);letter-spacing:.01em;}
.brand .g{display:block;font-size:.5em;font-weight:800;color:var(--tx);margin-top:.14em;}
.brand .g::after{content:"";display:block;height:.18em;margin-top:.14em;border-radius:4px;background:linear-gradient(90deg,#FFC21A,#FF6A00);transform:skewX(-20deg);}
.pill{display:inline-block;background:var(--ot);color:var(--o);font-weight:700;font-size:.78rem;padding:.35rem .9rem;border-radius:999px;margin-bottom:1rem;}
.h1{font-size:3rem;font-weight:800;line-height:1.08;letter-spacing:-.02em;margin:0 0 1rem;}
.h1 .o,.o{color:var(--o);}
.lead{font-size:1.05rem;line-height:1.7;color:var(--mut);max-width:34rem;}
.sec{margin:3.2rem 0 1.2rem;}
.sec .k{color:var(--o);font-weight:700;font-size:.82rem;}
.sec .t{font-size:1.9rem;font-weight:800;letter-spacing:-.015em;margin-top:.2rem;}
.sec .s{color:var(--mut);max-width:40rem;margin-top:.3rem;line-height:1.6;}
.grid{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));}
.grid3{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));}
.card{background:#fff;border:1px solid var(--line);border-radius:18px;padding:1.3rem;box-shadow:0 6px 22px rgba(31,35,40,.04);
  transition:transform .25s,box-shadow .25s,border-color .25s;height:100%;}
.card:hover{transform:translateY(-3px);box-shadow:0 14px 30px rgba(255,106,0,.12);border-color:#FFD2B3;}
.ico{width:46px;height:46px;border-radius:14px;background:var(--ot);display:flex;align-items:center;justify-content:center;font-size:1.4rem;margin-bottom:.8rem;}
.card .ct{font-weight:700;font-size:1.02rem;margin-bottom:.3rem;}
.card .cd{color:var(--mut);font-size:.9rem;line-height:1.6;}
.price{color:var(--o);font-weight:800;}
.num{width:36px;height:36px;border-radius:50%;background:var(--o);color:#fff;font-weight:800;display:flex;align-items:center;justify-content:center;margin-bottom:.8rem;}
.stat{display:flex;gap:2rem;margin-top:1.6rem;flex-wrap:wrap;}
.stat b{display:block;font-size:1.6rem;font-weight:800;color:var(--tx);}
.stat span{color:var(--mut);font-size:.82rem;}
.pressbar{display:flex;gap:2.2rem;align-items:center;flex-wrap:wrap;padding:1.1rem 1.4rem;background:#FFFAF6;border:1px solid var(--line);border-radius:16px;margin-top:2.4rem;}
.pressbar .l{color:var(--mut);font-size:.8rem;font-weight:600;}
.pressbar .n{font-weight:800;font-size:1.05rem;color:#9AA0A8;letter-spacing:-.01em;}
.quote{font-size:.95rem;line-height:1.65;}
.who{margin-top:.9rem;font-size:.82rem;color:var(--mut);}
.who b{color:var(--tx);}
.st{color:var(--o);letter-spacing:2px;}
.stage{position:relative;width:100%;aspect-ratio:3/2;border-radius:24px;overflow:hidden;
  background:radial-gradient(ellipse at 50% 0%,#FFFFFF 0%,#FFF1E6 60%,#FFE0CC 100%);border:1px solid var(--line);box-shadow:0 24px 50px rgba(255,106,0,.14);}
.stage-img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;}
.stage-empty{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:var(--mut);font-weight:500;text-align:center;padding:1rem;}
.band{background:linear-gradient(135deg,#FF8A3D,#FF6A00);border-radius:26px;padding:2.6rem 2rem;text-align:center;color:#fff;margin:3.2rem 0 1rem;}
.band .bt{font-size:1.9rem;font-weight:800;letter-spacing:-.015em;}
.band .bs{opacity:.92;margin-top:.4rem;}
.foot{border-top:1px solid var(--line);margin-top:2.4rem;padding:1.6rem 0 .4rem;display:flex;justify-content:space-between;flex-wrap:wrap;gap:1rem;color:var(--mut);font-size:.85rem;}
.tag{display:inline-block;border:1px solid var(--line);color:var(--mut);border-radius:999px;padding:2px 10px;font-size:.76rem;font-weight:600;margin-right:4px;}
.tag.o{background:var(--ot);border-color:#FFD2B3;color:var(--o);}
.chip{display:inline-block;background:var(--ot);color:var(--tx);border-radius:8px;padding:3px 10px;font-size:.8rem;font-weight:500;margin:2px 4px 2px 0;}
.hint{background:var(--ot);border-radius:12px;padding:.8rem 1rem;color:var(--tx);font-size:.9rem;}
.warn{background:#FFF8E6;border-left:4px solid #FFB020;border-radius:8px;padding:.8rem 1rem;font-size:.9rem;margin:.5rem 0;}
.spec{width:100%;border-collapse:collapse;font-size:.88rem;}
.spec td{padding:.45rem 0;border-bottom:1px dashed var(--line);} .spec td:first-child{color:var(--mut);width:38%;}
.track{display:flex;margin:.9rem 0 .4rem;}
.track .s{flex:1;text-align:center;font-size:.74rem;color:var(--mut);position:relative;}
.track .s i{display:block;width:14px;height:14px;border-radius:50%;background:#E5E7EB;margin:0 auto .4rem;position:relative;z-index:1;}
.track .s::before{content:"";position:absolute;top:6px;left:-50%;width:100%;height:2px;background:#E5E7EB;}
.track .s:first-child::before{display:none;}
.track .s.on i,.track .s.on::before{background:var(--o);} .track .s.on{color:var(--tx);font-weight:600;}

/* Container bergaya kartu */
[class*="st-key-card"]{background:#fff;border:1px solid var(--line);border-radius:18px;padding:1.1rem 1.3rem;margin-bottom:.8rem;
  box-shadow:0 6px 22px rgba(31,35,40,.04);transition:border-color .25s,box-shadow .25s;}
[class*="st-key-card"]:hover{border-color:#FFD2B3;box-shadow:0 12px 28px rgba(255,106,0,.1);}

/* Widget */
[data-testid="stMetric"]{background:#fff;border:1px solid var(--line);border-left:4px solid var(--o);border-radius:14px;padding:14px 18px;}
[data-testid="stMetricValue"]{font-weight:800;}
[data-testid="stExpander"]{border:1px solid var(--line);border-radius:14px;background:#fff;}
.stTabs [data-baseweb="tab-list"]{gap:.4rem;border-bottom:1px solid var(--line);}
.stTabs [data-baseweb="tab"]{font-weight:600;color:var(--mut);}
.stTabs [aria-selected="true"]{color:var(--o)!important;}
.stTabs [data-baseweb="tab-highlight"]{background:var(--o)!important;height:3px;}
[data-baseweb="input"],[data-baseweb="base-input"],[data-baseweb="textarea"],[data-baseweb="select"]>div{border-radius:12px!important;}
[data-baseweb="input"]:focus-within,[data-baseweb="textarea"]:focus-within,[data-baseweb="select"]>div:focus-within{border-color:var(--o)!important;box-shadow:0 0 0 1px var(--o)!important;}
@media (max-width:800px){.h1{font-size:2.2rem;}}
</style>
""")


# ══════════════════════════════════════════════
# NAVBAR
# ══════════════════════════════════════════════
CUSTOMER_PAGES = [("Beranda", "Beranda"), ("Rakit Seat", "Rakit Seat"), ("Pelajari", "Pelajari"), ("Keranjang", "Keranjang"), ("Pesanan", "Pesanan")]
OWNER_PAGES = [("Dashboard", "Dashboard"), ("Pesanan", "Pesanan"), ("Modul", "Modul"), ("Pelanggan", "Pelanggan"), ("Ulasan", "Ulasan")]


def logout():
    st.session_state.update(user=None, role=None, nav="Beranda")


def topbar():
    owner = st.session_state.role == "owner"
    pages = OWNER_PAGES if owner else CUSTOMER_PAGES
    if not owner and not st.session_state.user:
        pages = [p for p in pages if p[0] not in ("Pesanan", "Keranjang")]
    with kbox("topbar"):
        c1, c2, c3 = st.columns([1.3, 5.2, 2.1])
        with c1:
            html(brand(1.5))
        with c2:
            with kbox("nav"):
                cols = st.columns(len(pages))
                for col, (page, label) in zip(cols, pages):
                    if page == "Keranjang" and st.session_state.cart:
                        label = f"Keranjang ({len(st.session_state.cart)})"
                    col.button(label, key=f"nav_{page}", on_click=go, args=(page,), **FW,
                               type="primary" if st.session_state.nav == page else "secondary")
        with c3:
            if st.session_state.user:
                a, b = st.columns([1.2, 1])
                nm = STORE["users"][st.session_state.user]["name"].split()[0]
                a.markdown(f'<div style="text-align:right;font-weight:600;font-size:.88rem;padding-top:.45rem;">{nm}</div>', unsafe_allow_html=True)
                b.button("Keluar", key="logout", on_click=logout, **FW)
            else:
                st.button("Masuk", key="goto_login", on_click=go, args=("Masuk",), type="primary", **FW)


def footer():
    html(f'<div class="foot"><div>{brand(1.1)}</div><div>Jl. Raya Darmo No. 45, Surabaya<br>halo@flexigameseat.id | 0812-3456-7890</div>'
         f'<div>Senin sampai Sabtu, 09.00 sampai 18.00 WIB<br>© 2026 Flexi GameSeat</div></div>')


def section(k, t, s=""):
    html(f'<div class="sec"><div class="k">{k}</div><div class="t">{t}</div>' + (f'<div class="s">{s}</div>' if s else "") + "</div>")


# ══════════════════════════════════════════════
# HALAMAN CUSTOMER
# ══════════════════════════════════════════════
def page_home():
    L, R = st.columns([1.05, 1], gap="large")
    with L:
        html('<div style="height:1.6rem"></div><span class="pill">Modular Game Seat</span>'
             '<div class="h1">Satu kursi,<br><span class="o">gaya main tanpa batas.</span></div>'
             '<p class="lead">Mulai dari kursi simulator yang kokoh, lalu tambahkan monitor, keyboard, racing wheel, '
             'atau flight simulator kapan pun kamu siap.</p>')
        b1, b2, _ = st.columns([1, 1, 0.6])
        b1.button("Mulai Rakit", key="hero_build", on_click=go, args=("Rakit Seat",), type="primary", **FW)
        b2.button("Pelajari Modul", key="hero_learn", on_click=go, args=("Pelajari",), **FW)
        avg = sum(r["rating"] for r in STORE["reviews"]) / max(len(STORE["reviews"]), 1)
        html(f'<div class="stat"><div><b>5</b><span>Modul</span></div><div><b>8</b><span>Kombinasi</span></div>'
             f'<div><b>12 bln</b><span>Garansi</span></div><div><b>{avg:.1f}/5</b><span>Rating pembeli</span></div></div>')
    with R:
        html('<div style="height:.8rem"></div>' + preview_html(["kursi", "monitor", "racing_wheel"]))

    html('<div class="pressbar"><span class="l">Diliput oleh</span>' + "".join(f'<span class="n">{p["outlet"]}</span>' for p in PRESS) + "</div>")

    section("Keunggulan", "Dibuat untuk tumbuh bersama setup kamu", "Satu rangka, banyak kemungkinan. Beli seperlunya hari ini, tambah kapan saja.")
    feats = [("🧩", "Benar-benar modular", "Semua modul dirancang saling cocok. Tambah atau ganti tanpa membongkar rangka."),
             ("🛡️", "Rangka baja kokoh", "Powder coat tahan gores, stabil untuk setir force feedback dan joystick."),
             ("🪑", "Ergonomis", "Jok bucket dengan sandaran dan jarak yang bisa disetel untuk sesi panjang."),
             ("📦", "Perakitan mudah", "Panduan bergambar dan alat lengkap. Rata-rata selesai dalam 30 sampai 45 menit.")]
    html('<div class="grid">' + "".join(f'<div class="card"><div class="ico">{i}</div><div class="ct">{t}</div><div class="cd">{d}</div></div>' for i, t, d in feats) + "</div>")

    section("Cara kerja", "Tiga langkah menuju seat impianmu")
    steps = [("1", "Pilih kursi", "Kursi simulator adalah modul dasar untuk semua rakitan."),
             ("2", "Tambah modul", "Pasang monitor dan pilih satu kontroler sesuai genre favoritmu."),
             ("3", "Checkout dan rakit", "Pesananmu dikirim ke seluruh Indonesia lengkap dengan panduan perakitan.")]
    html('<div class="grid3">' + "".join(f'<div class="card"><div class="num">{n}</div><div class="ct">{t}</div><div class="cd">{d}</div></div>' for n, t, d in steps) + "</div>")

    section("Modul", "Lima modul, delapan kombinasi", "Kursi wajib sebagai dasar. Monitor opsional, dan pilih satu dari keyboard, racing wheel, atau flight simulator.")
    html('<div class="grid">' + "".join(
        f'<div class="card"><div class="ico">{m["emoji"]}</div><div class="ct">{m["name"]}</div><div class="cd">{m["desc"]}</div>'
        f'<div class="price" style="margin-top:.8rem">{fmt(m["price"])}</div></div>' for m in (STORE["modules"][k] for k in ORDER)) + "</div>")
    st.write("")
    c1, _ = st.columns([1, 2])
    c1.button("Rakit Sekarang", key="mods_build", on_click=go, args=("Rakit Seat",), type="primary", **FW)

    section("Media", "Kata mereka tentang Flexi GameSeat")
    html('<div class="grid3">' + "".join(
        f'<div class="card"><span class="tag o">{p["outlet"]}</span><div class="ct" style="margin-top:.8rem">{p["judul"]}</div>'
        f'<div class="cd quote">"{p["kutipan"]}"</div></div>' for p in PRESS) + "</div>")

    section("Testimoni", "Dipercaya para pemain", "Ulasan dari pembeli yang sudah merakit seat mereka.")
    html('<div class="grid3">' + "".join(
        f'<div class="card"><div class="st">{stars(r["rating"])}</div><div class="quote" style="margin-top:.6rem">"{r["teks"]}"</div>'
        f'<div class="who"><b>{r["nama"]}</b>, {r["kota"]}<br>{r["kombinasi"]}</div></div>' for r in STORE["reviews"][-6:][::-1]) + "</div>")

    html('<div class="band"><div class="bt">Siap merakit seat impianmu?</div><div class="bs">Mulai dari Rp '
         f'{STORE["modules"]["kursi"]["price"]:,.0f}'.replace(",", ".") + ' dan tambah modul kapan saja.</div></div>')
    _, c, _ = st.columns([1, 1, 1])
    c.button("Mulai Rakit Sekarang", key="cta_build", on_click=go, args=("Rakit Seat",), type="primary", **FW)


def toggle_mod(k):
    cfg = st.session_state.cfg
    if k in cfg:
        cfg.clear() if k == "kursi" else cfg.remove(k)
    else:
        cfg.append(k)


def set_cfg(lst):
    st.session_state.cfg = list(lst)


def need_login(after):
    st.session_state.after_login = after
    st.session_state.nav = "Masuk"


def add_build(sel):
    if not st.session_state.user:
        need_login("Rakit Seat")
        return
    st.session_state.cart.append({"modules": sel, "price": price_of(sel)})
    st.toast("Rakitan ditambahkan ke keranjang")


def page_build():
    section("Rakit Seat", "Susun rakitanmu sendiri", "Pilih modul di kiri dan lihat hasilnya langsung di kanan.")
    mods = STORE["modules"]
    pc = st.columns(len(PRESETS))
    for col, (nm, desc, lst) in zip(pc, PRESETS):
        ok = all(mods[k]["active"] and mods[k]["stock"] > 0 for k in lst)
        col.button(nm, key=f"pre_{nm}", on_click=set_cfg, args=(lst,), disabled=not ok, help=desc, **FW)
    st.write("")
    left, right = st.columns([1, 1.25], gap="large")
    cfg = st.session_state.cfg
    ctrl_sel = [c for c in CONTROLLERS if c in cfg]
    with left:
        for k in ORDER:
            m = mods[k]
            reason = None
            if not m["active"] or m["stock"] <= 0:
                reason = "Stok sedang habis"
            elif k != "kursi" and "kursi" not in cfg:
                reason = "Pasang kursi terlebih dulu"
            elif k in CONTROLLERS and ctrl_sel and k not in ctrl_sel:
                reason = "Tidak bisa dipasang bersama kontroler lain"
            on = k in cfg
            with kbox(f"card_{k}"):
                a, b = st.columns([2.3, 1])
                a.markdown(f"**{m['emoji']} {m['name']}**<br><span class='price'>{fmt(m['price'])}</span>", unsafe_allow_html=True)
                b.button("Lepas" if on else "Tambahkan", key=f"tg_{k}", on_click=toggle_mod, args=(k,), disabled=reason is not None,
                         type="primary" if on else "secondary", **FW)
                st.caption(reason if reason else m["desc"])
    sel = sort_sel(cfg)
    errs = validate(sel)
    with right:
        html(preview_html(sel))
        if not sel:
            html('<div class="hint" style="margin-top:1rem">Mulai dengan menambahkan Kursi Simulator.</div>')
        else:
            rows = "".join(f'<tr><td>{mods[k]["name"]}</td><td style="text-align:right">{fmt(mods[k]["price"])}</td></tr>' for k in sel)
            html(f'<div class="card" style="margin-top:1rem"><table class="spec">{rows}</table>'
                 f'<div style="display:flex;justify-content:space-between;margin-top:.9rem"><b>Total</b><span class="price" style="font-size:1.35rem">{fmt(price_of(sel))}</span></div></div>')
        for e in errs:
            html(f'<div class="warn">{e}</div>')
        c1, c2 = st.columns([2, 1])
        if st.session_state.user:
            c1.button("Tambah ke Keranjang", key="add_cart", on_click=add_build, args=(sel,), disabled=not sel or bool(errs), type="primary", **FW)
        else:
            c1.button("Masuk untuk Memesan", key="login_to_order", on_click=need_login, args=("Rakit Seat",), disabled=not sel or bool(errs), type="primary", **FW)
        c2.button("Kosongkan", key="reset_cfg", on_click=set_cfg, args=([],), disabled=not sel, **FW)


def page_learn():
    section("Pelajari", "Kenali produk sebelum membeli", "Semua yang perlu kamu tahu tentang modul, kombinasi, pengiriman, dan garansi.")
    t1, t2, t3, t4, t5 = st.tabs(["Mengenal Modul", "Aturan Kombinasi", "FAQ", "Pengiriman dan Garansi", "Hubungi Kami"])
    with t1:
        for k in ORDER:
            m = STORE["modules"][k]
            rows = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in m["specs"])
            html(f'<div class="card" style="margin-bottom:1rem"><div style="display:grid;grid-template-columns:auto 1fr 1.1fr;gap:1.4rem;align-items:start">'
                 f'<div class="ico" style="width:64px;height:64px;font-size:2rem">{m["emoji"]}</div>'
                 f'<div><div class="ct" style="font-size:1.2rem">{m["name"]}</div><div class="cd">{m["desc"]}</div>'
                 f'<p style="margin:.8rem 0 .2rem"><span class="tag o">Cocok untuk</span> {m["cocok"]}</p><div class="price" style="margin-top:.6rem">{fmt(m["price"])}</div></div>'
                 f'<table class="spec">{rows}</table></div></div>')
    with t2:
        html('<div class="card" style="margin-bottom:1rem"><div class="ct">Tiga aturan sederhana</div><div class="cd">'
             '1. Kursi simulator adalah modul dasar dan wajib ada.<br>2. Monitor bersifat opsional dan cocok dengan kontroler apa pun.<br>'
             '3. Pilih satu kontroler saja: keyboard, racing wheel, atau flight simulator. Ketiganya memakai titik dudukan yang sama sehingga tidak bisa dipasang bersamaan.</div></div>')
        rows = [{"Kombinasi": name_of(c), "Harga": fmt(price_of(c))} for c in valid_combos()]
        st.dataframe(pd.DataFrame(rows), hide_index=True, **FW)
    with t3:
        for q, a in FAQ:
            with st.expander(q):
                st.write(a)
    with t4:
        html('<div class="grid3">'
             '<div class="card"><div class="ico">🚚</div><div class="ct">Pengiriman</div><div class="cd">Dikirim ke seluruh Indonesia dengan kemasan kayu dan busa pelindung. '
             'Estimasi 2 sampai 5 hari kerja. Ongkir dihitung berdasarkan kota tujuan saat checkout.</div></div>'
             '<div class="card"><div class="ico">🛠️</div><div class="ct">Garansi 12 bulan</div><div class="cd">Berlaku untuk kerusakan produksi pada rangka dan semua modul. '
             'Ajukan klaim lewat WhatsApp dengan nomor pesanan.</div></div>'
             '<div class="card"><div class="ico">↩️</div><div class="ct">Penukaran</div><div class="cd">Barang cacat atau salah kirim dapat ditukar dalam 7 hari setelah diterima, '
             'selama kemasan dan kelengkapan masih utuh.</div></div></div>')
    with t5:
        html('<div class="card"><div class="ct">Tim kami siap membantu</div><div class="cd">Bingung memilih kombinasi atau butuh bantuan perakitan? Hubungi kami.<br><br>'
             'Email: halo@flexigameseat.id<br>Telepon: 0812-3456-7890<br>Jam layanan: Senin sampai Sabtu, 09.00 sampai 18.00 WIB</div></div>')
        st.write("")
        st.link_button("Chat via WhatsApp", "https://wa.me/6281234567890")


def page_login():
    _, c, _ = st.columns([1, 1.2, 1])
    with c:
        html(f'<div style="text-align:center;margin:2rem 0 1.4rem">{brand(2.2)}<p class="lead" style="margin:1rem auto 0">{"Masuk atau daftar dulu untuk memasukkan rakitan ke keranjang." if st.session_state.get("after_login") else "Masuk untuk berbelanja dan melacak pesananmu."}</p></div>')
        t1, t2 = st.tabs(["Masuk", "Daftar"])
        with t1:
            with st.form("login"):
                un = st.text_input("Username")
                pw = st.text_input("Password", type="password")
                if st.form_submit_button("Masuk", type="primary", **FW):
                    u = STORE["users"].get(un)
                    if u and u["password"] == h(pw):
                        st.session_state.user, st.session_state.role = un, u["role"]
                        st.session_state.nav = "Dashboard" if u["role"] == "owner" else st.session_state.pop("after_login", "Beranda")
                        st.rerun()
                    else:
                        st.error("Username atau password salah.")
        with t2:
            with st.form("register"):
                name = st.text_input("Nama lengkap")
                un = st.text_input("Username")
                email = st.text_input("Email")
                city = st.selectbox("Kota", list(ONGKIR.keys()))
                pw = st.text_input("Password", type="password")
                pw2 = st.text_input("Konfirmasi password", type="password")
                if st.form_submit_button("Buat Akun", type="primary", **FW):
                    if not all([name, un, pw]):
                        st.error("Nama, username, dan password wajib diisi.")
                    elif pw != pw2:
                        st.error("Konfirmasi password tidak cocok.")
                    elif un in STORE["users"]:
                        st.error("Username sudah dipakai.")
                    else:
                        STORE["users"][un] = {"password": h(pw), "name": name, "email": email, "kota": city, "role": "customer",
                                              "registered_at": datetime.now().strftime("%Y-%m-%d %H:%M")}
                        st.session_state.user, st.session_state.role = un, "customer"
                        st.session_state.nav = st.session_state.pop("after_login", "Beranda")
                        st.rerun()


def page_cart():
    section("Keranjang", "Keranjang belanja")
    cart = st.session_state.cart
    if not cart:
        html('<div class="card" style="text-align:center;padding:2.5rem"><div class="ico" style="margin:0 auto 1rem">🛒</div><div class="ct">Keranjangmu masih kosong</div>'
             '<div class="cd">Susun rakitan pertamamu dan tambahkan ke sini.</div></div>')
        st.write("")
        c, _ = st.columns([1, 2])
        c.button("Mulai Rakit", key="empty_build", on_click=go, args=("Rakit Seat",), type="primary", **FW)
        return
    left, right = st.columns([1.5, 1], gap="large")
    sub = sum(i["price"] for i in cart)
    with left:
        for i, item in enumerate(cart):
            with kbox(f"card_cart{i}"):
                a, b, c = st.columns([3, 1.4, 1])
                a.markdown(f"**Rakitan {i + 1}**", unsafe_allow_html=True)
                a.markdown("".join(f'<span class="chip">{STORE["modules"][k]["emoji"]} {STORE["modules"][k]["name"]}</span>' for k in item["modules"]), unsafe_allow_html=True)
                b.markdown(f'<div class="price" style="padding-top:.3rem">{fmt(item["price"])}</div>', unsafe_allow_html=True)
                if c.button("Hapus", key=f"rm_{i}", **FW):
                    cart.pop(i)
                    st.rerun()
    with right:
        user = st.session_state.user
        with kbox("card_checkout"):
            st.markdown("**Detail pengiriman**")
            ud = STORE["users"].get(user, {}) if user else {}
            nm = st.text_input("Nama penerima", value=ud.get("name", ""), key="co_nm")
            hp = st.text_input("Nomor WhatsApp", key="co_hp")
            cities = list(ONGKIR.keys())
            city = st.selectbox("Kota tujuan", cities, index=cities.index(ud.get("kota", "Surabaya")) if ud.get("kota") in cities else 0, key="co_city")
            addr = st.text_area("Alamat lengkap", key="co_addr")
            pay = st.selectbox("Pembayaran", ["Transfer BCA", "Transfer Mandiri", "QRIS", "COD"], key="co_pay")
            ong = ONGKIR[city]
            html(f'<table class="spec"><tr><td>Subtotal</td><td style="text-align:right">{fmt(sub)}</td></tr>'
                 f'<tr><td>Ongkos kirim</td><td style="text-align:right">{fmt(ong)}</td></tr></table>'
                 f'<div style="display:flex;justify-content:space-between;margin:.9rem 0"><b>Total</b><span class="price" style="font-size:1.35rem">{fmt(sub + ong)}</span></div>')
            if st.button("Buat Pesanan", key="co_go", type="primary", **FW):
                need = {}
                for it in cart:
                    for k in it["modules"]:
                        need[k] = need.get(k, 0) + 1
                short = [STORE["modules"][k]["name"] for k, n in need.items() if STORE["modules"][k]["stock"] < n]
                if not (nm and hp and addr):
                    st.error("Nama, WhatsApp, dan alamat wajib diisi.")
                elif short:
                    st.error("Stok tidak cukup untuk: " + ", ".join(short))
                else:
                    for k, n in need.items():
                        STORE["modules"][k]["stock"] -= n
                    oid = f"FGS{random.randint(30000, 99999)}"
                    STORE["orders"].append({"id": oid, "user": user, "nama": nm, "hp": hp, "alamat": addr, "kota": city, "bayar": pay,
                                            "items": deepcopy(cart), "ongkir": ong, "total": sub + ong, "status": STATUSES[0],
                                            "tanggal": datetime.now().strftime("%Y-%m-%d %H:%M"), "reviewed": False})
                    st.session_state.cart = []
                    st.session_state.nav = "Pesanan"
                    st.toast(f"Pesanan {oid} berhasil dibuat")
                    st.rerun()


def tracker(status):
    if status == "Dibatalkan":
        return '<span class="tag">Dibatalkan</span>'
    steps = STATUSES[:4]
    i = steps.index(status)
    return '<div class="track">' + "".join(f'<div class="s {"on" if j <= i else ""}"><i></i>{s}</div>' for j, s in enumerate(steps)) + "</div>"


def pay_order(oid):
    for o in STORE["orders"]:
        if o["id"] == oid:
            o["status"] = "Dikemas"
    st.toast("Pembayaran dikonfirmasi")


def page_orders():
    section("Pesanan", "Pesanan saya")
    mine = [o for o in STORE["orders"] if o["user"] == st.session_state.user]
    if not mine:
        html('<div class="card" style="text-align:center;padding:2.5rem"><div class="ct">Belum ada pesanan</div><div class="cd">Pesanan yang kamu buat akan muncul di sini.</div></div>')
        return
    for o in reversed(mine):
        with kbox(f"card_o{o['id']}"):
            lines = "".join(f'<div style="margin:.2rem 0">{name_of(it["modules"], ", ")}</div>' for it in o["items"])
            html(f'<div style="display:flex;justify-content:space-between;flex-wrap:wrap"><b>{o["id"]}</b><span class="tag o">{o["status"]}</span></div>'
                 f'<div class="cd">{o["tanggal"]} | {o["bayar"]} | {o["kota"]}</div>{tracker(o["status"])}{lines}'
                 f'<div style="margin-top:.7rem" class="cd">Ongkir {fmt(o["ongkir"])}</div><div class="price" style="font-size:1.2rem">Total {fmt(o["total"])}</div>')
            if o["status"] == "Menunggu Pembayaran":
                st.button("Konfirmasi Pembayaran", key=f"pay_{o['id']}", on_click=pay_order, args=(o["id"],), type="primary")
            if o["status"] == "Selesai" and not o["reviewed"]:
                with st.form(f"rv_{o['id']}"):
                    st.markdown("**Bagikan pengalamanmu**")
                    rt = st.selectbox("Rating", [5, 4, 3, 2, 1], format_func=lambda n: f"{stars(n)}  ({n})", key=f"rt_{o['id']}")
                    tx = st.text_area("Ulasan", key=f"tx_{o['id']}")
                    if st.form_submit_button("Kirim Ulasan", type="primary"):
                        if tx.strip():
                            STORE["reviews"].append({"nama": o["nama"], "kota": o["kota"], "rating": rt, "teks": tx.strip(),
                                                     "kombinasi": name_of(o["items"][0]["modules"], ", ")})
                            o["reviewed"] = True
                            st.toast("Terima kasih atas ulasanmu")
                            st.rerun()
                        else:
                            st.error("Tulis ulasanmu terlebih dulu.")


def customer_router():
    nav = st.session_state.nav
    if nav in ("Pesanan", "Keranjang") and not st.session_state.user:
        nav = "Masuk"
    {"Beranda": page_home, "Rakit Seat": page_build, "Pelajari": page_learn, "Keranjang": page_cart,
     "Pesanan": page_orders, "Masuk": page_login}.get(nav, page_home)()
    footer()


# ══════════════════════════════════════════════
# HALAMAN OWNER
# ══════════════════════════════════════════════
def owner_dashboard():
    section("Dashboard", "Ringkasan toko")
    orders = STORE["orders"]
    live = [o for o in orders if o["status"] != "Dibatalkan"]
    avg = sum(r["rating"] for r in STORE["reviews"]) / max(len(STORE["reviews"]), 1)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pendapatan", fmt(sum(o["total"] for o in live)))
    c2.metric("Pesanan", len(orders))
    c3.metric("Akun customer", sum(1 for u in STORE["users"].values() if u["role"] == "customer"))
    c4.metric("Rating rata-rata", f"{avg:.1f} / 5")
    low = [m["name"] for m in STORE["modules"].values() if m["stock"] <= 3]
    if low:
        html(f'<div class="warn">Stok menipis: {", ".join(low)}</div>')
    mod_count = {STORE["modules"][k]["name"]: 0 for k in ORDER}
    combo_count = {}
    for o in live:
        for it in o["items"]:
            for k in it["modules"]:
                mod_count[STORE["modules"][k]["name"]] += 1
            combo_count[name_of(it["modules"])] = combo_count.get(name_of(it["modules"]), 0) + 1
    a, b = st.columns(2)
    a.markdown("#### Modul paling banyak dipakai")
    a.bar_chart(pd.Series(mod_count), color="#FF6A00")
    b.markdown("#### Kombinasi terlaris")
    b.bar_chart(pd.Series(combo_count), color="#FFB26B")
    st.markdown("#### Pesanan terbaru")
    rows = [{"Pesanan": o["id"], "Tanggal": o["tanggal"], "Pelanggan": o["nama"], "Total": fmt(o["total"]), "Status": o["status"]} for o in reversed(orders[-8:])]
    st.dataframe(pd.DataFrame(rows), hide_index=True, **FW)


def owner_orders():
    section("Pesanan", "Pesanan masuk")
    orders = STORE["orders"]
    for idx in range(len(orders) - 1, -1, -1):
        o = orders[idx]
        with kbox(f"card_oo{o['id']}"):
            lines = "".join(f'<div class="chip">{name_of(it["modules"], ", ")}</div>' for it in o["items"])
            html(f'<div style="display:flex;justify-content:space-between;flex-wrap:wrap"><b>{o["id"]}</b><span class="tag o">{o["status"]}</span></div>'
                 f'<div class="cd">{o["tanggal"]} | {o["nama"]} | {o["hp"]} | {o["bayar"]}<br>{o["alamat"]}</div><div style="margin:.5rem 0">{lines}</div>'
                 f'<div class="price">{fmt(o["total"])}</div>')
            a, b = st.columns([2, 1])
            new = a.selectbox("Status", STATUSES, index=STATUSES.index(o["status"]), key=f"st_{o['id']}", label_visibility="collapsed")
            if b.button("Simpan Status", key=f"sv_{o['id']}", **FW):
                if new == "Dibatalkan" and o["status"] != "Dibatalkan":
                    for it in o["items"]:
                        for k in it["modules"]:
                            STORE["modules"][k]["stock"] += 1
                o["status"] = new
                st.toast("Status diperbarui")
                st.rerun()


def save_combo_image(base, up):
    for ext in ("png", "jpg", "jpeg", "webp"):
        if os.path.exists(f"{base}.{ext}"):
            os.remove(f"{base}.{ext}")
    with open(f"{base}.{up.name.rsplit('.', 1)[-1].lower()}", "wb") as f:
        f.write(up.getbuffer())


def owner_modules():
    section("Modul", "Kelola modul dan kombinasi")
    t1, t2 = st.tabs(["Harga dan Stok", "Kombinasi"])
    with t1:
        for k in ORDER:
            m = STORE["modules"][k]
            with st.expander(f"{m['emoji']} {m['name']}  |  {fmt(m['price'])}  |  stok {m['stock']}"):
                with st.form(f"mod_{k}"):
                    a, b = st.columns(2)
                    name = a.text_input("Nama", m["name"])
                    price = a.number_input("Harga (Rp)", 0, 100_000_000, m["price"], step=50_000)
                    stock = b.number_input("Stok", 0, 9999, m["stock"])
                    active = b.checkbox("Aktif dijual", m["active"])
                    desc = st.text_area("Deskripsi", m["desc"])
                    up = st.file_uploader("Gambar modul (PNG transparan)", type=["png"], key=f"up_{k}")
                    if st.form_submit_button("Simpan", type="primary"):
                        m.update(name=name, price=price, stock=stock, active=active, desc=desc)
                        if up is not None:
                            save_combo_image(f"{ASSET_LAYER}/{k}", up)
                        st.toast("Modul diperbarui")
                        st.rerun()
    with t2:
        combos = valid_combos()
        rows = [{"Kombinasi": name_of(c), "Harga": fmt(price_of(c)), "Gambar": "Ada" if find_file(f"{ASSET_COMBO}/{'_'.join(c)}") else "Belum"} for c in combos]
        st.dataframe(pd.DataFrame(rows), hide_index=True, **FW)
        st.markdown("#### Unggah gambar kombinasi")
        i = st.selectbox("Kombinasi", list(range(len(combos))), format_func=lambda x: name_of(combos[x]))
        up = st.file_uploader("Gambar", type=["png", "jpg", "jpeg", "webp"], key="combo_up")
        if st.button("Simpan Gambar", type="primary") and up is not None:
            save_combo_image(f"{ASSET_COMBO}/{'_'.join(combos[i])}", up)
            st.toast("Gambar tersimpan")
            st.rerun()


def owner_customers():
    section("Pelanggan", "Data pelanggan")
    custs = {u: d for u, d in STORE["users"].items() if d["role"] == "customer"}
    if not custs:
        st.info("Belum ada akun pelanggan.")
        return
    rows = [{"Username": u, "Nama": d["name"], "Email": d["email"], "Kota": d["kota"],
             "Pesanan": sum(1 for o in STORE["orders"] if o["user"] == u), "Daftar": d["registered_at"]} for u, d in custs.items()]
    st.dataframe(pd.DataFrame(rows), hide_index=True, **FW)
    a, b = st.columns([2, 1])
    du = a.selectbox("Akun", list(custs.keys()), label_visibility="collapsed")
    if b.button("Hapus Akun", **FW):
        del STORE["users"][du]
        st.rerun()


def owner_reviews():
    section("Ulasan", "Ulasan pelanggan")
    for i in range(len(STORE["reviews"]) - 1, -1, -1):
        r = STORE["reviews"][i]
        with kbox(f"card_rv{i}"):
            html(f'<div class="st">{stars(r["rating"])}</div><div class="quote">"{r["teks"]}"</div><div class="who"><b>{r["nama"]}</b>, {r["kota"]} | {r["kombinasi"]}</div>')
            if st.button("Hapus", key=f"delrv_{i}"):
                STORE["reviews"].pop(i)
                st.rerun()


def owner_router():
    {"Dashboard": owner_dashboard, "Pesanan": owner_orders, "Modul": owner_modules,
     "Pelanggan": owner_customers, "Ulasan": owner_reviews}.get(st.session_state.nav, owner_dashboard)()


# ══════════════════════════════════════════════
# ROUTER
# ══════════════════════════════════════════════
if st.session_state.user and st.session_state.user not in STORE["users"]:
    logout()
if st.session_state.role == "owner" and st.session_state.nav not in [p[0] for p in OWNER_PAGES]:
    st.session_state.nav = "Dashboard"
if st.session_state.role != "owner" and st.session_state.nav in ("Dashboard", "Modul", "Pelanggan", "Ulasan"):
    st.session_state.nav = "Beranda"

topbar()
if st.session_state.role == "owner":
    owner_router()
else:
    customer_router()
