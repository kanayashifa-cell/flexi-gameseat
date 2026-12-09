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


LOGO_URI = "data:image/png;base64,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"

def brand(size=1.6):
    return f'<div class="brand" style="font-size:{size}rem"><img src="{LOGO_URI}" alt="Flexi GameSeat" style="width:4.4em;max-width:100%;height:auto;vertical-align:middle"></div>'


SVG_PARTS = {
    "kursi": '<ellipse cx="150" cy="352" rx="112" ry="8" fill="#000" opacity=".12"/>'
             '<path d="M70 118Q70 98 94 98H128Q154 98 156 124L168 266H74Z" fill="#1F2328"/>'
             '<path d="M98 130H134L142 248H94Z" fill="#D71920"/>'
             '<rect x="68" y="262" width="176" height="30" rx="13" fill="#1F2328"/>'
             '<path d="M80 266H232" stroke="#D71920" stroke-width="2.5" stroke-linecap="round"/>'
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

/* Kontras teks tombol pada light/dark theme; layout dan warna dasar tetap. */
.stButton>button,.stFormSubmitButton>button,.stLinkButton>a{color:#B54700!important;}
.stButton>button:hover,.stFormSubmitButton>button:hover,.stLinkButton>a:hover{color:#B54700!important;}
.stButton>button:is([kind="primary"],[data-testid="stBaseButton-primary"]),
.stFormSubmitButton>button:is([kind="primaryFormSubmit"],[data-testid="stBaseButton-primaryFormSubmit"]){color:#1F2328!important;}
.st-key-nav .stButton>button{color:var(--tx)!important;}
.st-key-nav .stButton>button:hover,.st-key-nav .stButton>button:is([kind="primary"],[data-testid="stBaseButton-primary"]){color:#B54700!important;}
.stButton>button:disabled,.stFormSubmitButton>button:disabled{color:#4B5563!important;}
.stButton>button [data-testid="stMarkdownContainer"],.stFormSubmitButton>button [data-testid="stMarkdownContainer"],.stLinkButton>a [data-testid="stMarkdownContainer"],
.stButton>button p,.stFormSubmitButton>button p,.stLinkButton>a p{color:inherit!important;}
/* Permukaan putih custom tetap memakai teks gelap pada kedua tema. */
.stApp [data-testid="stMarkdownContainer"],.stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stMetric"],.stApp [data-testid="stMetric"] label,
.stApp [data-testid="stMetricValue"],.stApp [data-testid="stExpander"] summary{color:var(--tx);}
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
