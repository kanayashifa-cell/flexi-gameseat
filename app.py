"""
Flexi GameSeat - Platform sim-rig modular (login customer & owner + konfigurator modul)
Terinspirasi struktur Kwacis Cookies Platform.

JALANKAN:  streamlit run app.py

═══════════════════════════════════════════════════════════════
 CATATAN PENEMPATAN GAMBAR (semua dummy dulu, ganti manual nanti)
═══════════════════════════════════════════════════════════════
 Folder dibuat otomatis saat app jalan:

 assets/modules/   -> gambar PER MODUL (PNG transparan, ukuran kanvas SAMA semua, mis. 1200x800)
     kursi.png
     monitor.png
     keyboard.png
     racing_wheel.png
     flight_sim.png
   Kalau semua modul yang dipilih punya PNG di sini, app menumpuk (layer) otomatis.

 assets/combo/     -> gambar PER KOMBINASI (prioritas LEBIH TINGGI dari layer)
   Nama file = nama modul digabung "_" dengan urutan baku
   (kursi, monitor, keyboard, racing_wheel, flight_sim). Total 8 kombinasi valid:
     kursi.png
     kursi_monitor.png
     kursi_keyboard.png
     kursi_monitor_keyboard.png
     kursi_racing_wheel.png
     kursi_monitor_racing_wheel.png
     kursi_flight_sim.png
     kursi_monitor_flight_sim.png
 Format boleh .png / .jpg / .jpeg / .webp.
   Contoh: kursi+keyboard+monitor -> kursi_monitor_keyboard.png

 Urutan prioritas tampilan: gambar combo -> layer PNG -> ilustrasi dummy (SVG).
 Owner juga bisa upload gambar layer lewat menu "Kelola Modul".
═══════════════════════════════════════════════════════════════
"""
import os
import base64
import hashlib
import random
from copy import deepcopy
from datetime import datetime

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Flexi GameSeat", page_icon="🏁", layout="wide", initial_sidebar_state="expanded")

# Kompatibilitas parameter lebar antar versi Streamlit
_v = tuple(int(x) for x in st.__version__.split(".")[:2])
FW = {"width": "stretch"} if _v >= (1, 50) else {"use_container_width": True}

# ══════════════════════════════════════════════
# DATA & ATURAN
# ══════════════════════════════════════════════
ORDER = ["kursi", "monitor", "keyboard", "racing_wheel", "flight_sim"]   # urutan baku
CONTROLLERS = ["keyboard", "racing_wheel", "flight_sim"]                  # saling eksklusif
Z_INDEX = {"kursi": 1, "keyboard": 2, "racing_wheel": 2, "flight_sim": 2, "monitor": 3}

MODULES_DEFAULT = {
    "kursi":        {"name": "Kursi Simulator", "price": 2500000, "stock": 10, "emoji": "💺", "active": True,
                     "desc": "Rangka dan jok bucket. Modul dasar, wajib ada di setiap rakitan."},
    "monitor":      {"name": "Monitor Lengkung", "price": 3000000, "stock": 8, "emoji": "🖥️", "active": True,
                     "desc": "Layar lengkung untuk pandangan luas. Bisa dipasang dengan kontroler apa pun."},
    "keyboard":     {"name": "Keyboard Gaming", "price": 800000, "stock": 20, "emoji": "⌨️", "active": True,
                     "desc": "Kontroler paling ringkas dengan dudukan di kursi. Tidak bisa digabung racing wheel atau flight simulator."},
    "racing_wheel": {"name": "Racing Wheel", "price": 3500000, "stock": 6, "emoji": "🏎️", "active": True,
                     "desc": "Setir force feedback dan pedal. Tidak bisa digabung keyboard atau flight simulator."},
    "flight_sim":   {"name": "Flight Simulator", "price": 4500000, "stock": 4, "emoji": "✈️", "active": True,
                     "desc": "Joystick dan throttle. Tidak bisa digabung keyboard atau racing wheel."},
}
STATUSES = ["Menunggu Pembayaran", "Dikemas", "Dikirim", "Selesai", "Dibatalkan"]
ASSET_LAYER, ASSET_COMBO = "assets/modules", "assets/combo"
os.makedirs(ASSET_LAYER, exist_ok=True)
os.makedirs(ASSET_COMBO, exist_ok=True)


def sort_sel(sel):
    return [k for k in ORDER if k in sel]


def validate(sel):
    """Kembalikan daftar pesan error. List kosong = rakitan valid."""
    errs = []
    if not sel:
        return ["Pilih minimal Kursi Simulator sebagai modul dasar."]
    if "kursi" not in sel:
        errs.append("Kursi Simulator wajib ada sebagai modul dasar.")
    ctrl = [c for c in sel if c in CONTROLLERS]
    if len(ctrl) > 1:
        errs.append("Keyboard, Racing Wheel, dan Flight Simulator tidak bisa dipasang bersamaan.")
    return errs


def valid_combos():
    out = []
    for ctrl in [None] + CONTROLLERS:
        for mon in (False, True):
            sel = ["kursi"] + (["monitor"] if mon else []) + ([ctrl] if ctrl else [])
            out.append(sort_sel(sel))
    return out


# ══════════════════════════════════════════════
# STORE (dibagi antar sesi, jadi owner bisa lihat pesanan customer)
# ══════════════════════════════════════════════
def h(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


@st.cache_resource
def get_store():
    return {"users": {}, "owners": {"owner": h("flexi2025")},
            "modules": deepcopy(MODULES_DEFAULT), "orders": []}


STORE = get_store()


def init_state():
    for k, v in {"logged_in": False, "role": None, "user": None, "cart": []}.items():
        st.session_state.setdefault(k, v)


init_state()


# ══════════════════════════════════════════════
# HELPER
# ══════════════════════════════════════════════
def fmt(v):
    return f"Rp {v:,.0f}".replace(",", ".")


def price_of(sel):
    return sum(STORE["modules"][k]["price"] for k in sel)


def name_of(sel):
    return " + ".join(STORE["modules"][k]["name"] for k in sel)


def find_file(base):
    for ext in ("png", "jpg", "jpeg", "webp"):
        p = f"{base}.{ext}"
        if os.path.exists(p):
            return p
    return None


def data_uri(path):
    ext = path.rsplit(".", 1)[-1].lower()
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}[ext]
    with open(path, "rb") as f:
        return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"


SVG_PARTS = {
    "kursi": '<ellipse cx="150" cy="352" rx="112" ry="8" fill="#000" opacity=".13"/>'
             '<path d="M70 118Q70 98 94 98H128Q154 98 156 124L168 266H74Z" fill="#1B1B1D"/>'
             '<path d="M98 130H134L142 248H94Z" fill="#E5322D"/>'
             '<rect x="68" y="262" width="176" height="30" rx="13" fill="#1B1B1D"/>'
             '<path d="M80 266H232" stroke="#E5322D" stroke-width="2.5" stroke-linecap="round"/>'
             '<rect x="118" y="292" width="96" height="40" rx="6" fill="#2A2C30"/>'
             '<circle cx="130" cy="342" r="7" fill="#4A4D54"/><circle cx="202" cy="342" r="7" fill="#4A4D54"/>',
    "monitor": '<rect x="290" y="66" width="236" height="124" rx="9" fill="#15171A"/>'
               '<rect x="298" y="74" width="220" height="108" rx="4" fill="#22405F"/>'
               '<path d="M298 74H430L380 182H298Z" fill="#fff" opacity=".08"/>'
               '<rect x="400" y="190" width="16" height="34" fill="#2A2C30"/>'
               '<rect x="362" y="224" width="92" height="8" rx="4" fill="#2A2C30"/>',
    "keyboard": '<rect x="286" y="268" width="196" height="36" rx="7" fill="#1B1B1D"/>'
                '<path d="M298 279H470M298 292H470" stroke="#6B7380" stroke-width="4" stroke-dasharray="9 5"/>'
                '<rect x="286" y="300" width="196" height="4" rx="2" fill="#E5322D"/>',
    "racing_wheel": '<rect x="368" y="300" width="34" height="34" rx="4" fill="#2A2C30"/>'
                    '<circle cx="385" cy="270" r="40" fill="none" stroke="#1B1B1D" stroke-width="9"/>'
                    '<path d="M385 227V238" stroke="#E5322D" stroke-width="5"/>'
                    '<path d="M385 270L355 290M385 270L415 290" stroke="#1B1B1D" stroke-width="6"/>'
                    '<circle cx="385" cy="270" r="10" fill="#2A2C30"/>'
                    '<rect x="300" y="332" width="30" height="16" rx="4" fill="#2A2C30"/>'
                    '<rect x="338" y="332" width="30" height="16" rx="4" fill="#2A2C30"/>',
    "flight_sim": '<rect x="340" y="316" width="84" height="16" rx="5" fill="#2A2C30"/>'
                  '<rect x="375" y="250" width="14" height="68" rx="6" fill="#1B1B1D"/>'
                  '<circle cx="382" cy="242" r="17" fill="#1B1B1D"/><circle cx="382" cy="238" r="5" fill="#E5322D"/>'
                  '<rect x="452" y="268" width="22" height="64" rx="6" fill="#2A2C30"/>'
                  '<rect x="448" y="258" width="30" height="16" rx="5" fill="#E5322D"/>',
}


def preview_html(sel):
    """Return (html, mode). Prioritas: gambar combo -> layer PNG -> SVG dummy."""
    box = '<div class="stage">{}</div>'
    if not sel:
        return box.format('<div style="position:absolute;inset:0;display:flex;align-items:center;'
                          'justify-content:center;color:#5B6370;font-weight:500;">Centang Kursi Simulator untuk mulai merakit</div>'), "kosong"
    combo = find_file(f"{ASSET_COMBO}/{'_'.join(sort_sel(sel))}")
    if combo:
        img = f'<img src="{data_uri(combo)}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:contain;">'
        return box.format(img), "combo"
    layers = {k: find_file(f"{ASSET_LAYER}/{k}") for k in sel}
    if all(layers.values()):
        imgs = "".join(
            f'<img src="{data_uri(layers[k])}" style="position:absolute;inset:0;width:100%;height:100%;'
            f'object-fit:contain;z-index:{Z_INDEX[k]};">' for k in sort_sel(sel))
        return box.format(imgs), "layer"
    svg = "".join(SVG_PARTS[k] for k in sort_sel(sel))
    svg = (f'<svg viewBox="0 0 600 400" style="position:absolute;inset:0;width:100%;height:100%;">{svg}'
           f'<text x="300" y="386" fill="#6B7380" font-size="12" text-anchor="middle">'
           f'Ilustrasi dummy, ganti dengan gambar asli</text></svg>')
    return box.format(svg), "dummy"


MODE_LABEL = {"combo": "Gambar kombinasi", "layer": "Layer PNG per modul", "dummy": "Ilustrasi dummy", "kosong": "Belum ada modul"}

# ══════════════════════════════════════════════
# STYLE
# ══════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Exo+2:ital,wght@0,600;0,700;1,700;1,800&family=Barlow:wght@400;500;600&display=swap');
:root{--bg:#101113;--panel:#1A1C1F;--panel2:#222428;--line:#33363B;--acc:#F2552C;--red:#E5322D;--ok:#3FCB8F;--bad:#FFC247;--tx:#F2F3F5;--mut:#9AA0A8;}
.stApp{background:radial-gradient(1200px 500px at 85% -10%,#2A1412 0%,var(--bg) 60%);color:var(--tx);}
h1,h2,h3,h4{font-family:'Exo 2',sans-serif!important;color:var(--tx)!important;font-weight:700!important;}
p,li,label,.stMarkdown,.stCaption{font-family:'Barlow',sans-serif;}
.block-container{padding-top:2.2rem;max-width:1200px;}
[data-testid="stSidebar"]{background:#0B0C0D!important;border-right:1px solid var(--line);}
[data-testid="stSidebar"] .stRadio label{font-weight:500;}
.stTabs [data-baseweb="tab-list"]{gap:6px;border-bottom:1px solid var(--line);}
.stTabs [data-baseweb="tab"]{font-family:'Exo 2',sans-serif;font-weight:600;color:var(--mut);}
.stTabs [aria-selected="true"]{color:var(--tx)!important;}
.stTabs [data-baseweb="tab-highlight"]{background:var(--acc)!important;height:3px;}
.stButton>button,.stFormSubmitButton>button{font-family:'Exo 2',sans-serif;font-style:italic;font-weight:700;letter-spacing:.3px;
  background:linear-gradient(180deg,#F2552C,#CF2F1E);color:#fff!important;border:0;border-radius:8px;padding:.55rem 1.2rem;
  box-shadow:0 6px 16px rgba(229,50,45,.28);transition:transform .15s,box-shadow .15s;}
.stButton>button:hover,.stFormSubmitButton>button:hover{transform:translateY(-1px);box-shadow:0 10px 22px rgba(229,50,45,.4);color:#fff!important;}
.stButton>button:focus-visible,.stFormSubmitButton>button:focus-visible{outline:2px solid #fff;outline-offset:2px;}
.stButton>button:disabled{background:#2A2C30;color:#6B7077!important;box-shadow:none;transform:none;}
[data-testid="stMetric"]{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:10px;padding:14px 16px;}
[data-testid="stMetricValue"]{font-family:'Exo 2',sans-serif;font-weight:700;}
[data-testid="stVerticalBlockBorderWrapper"]{background:var(--panel);border-color:var(--line)!important;border-radius:12px;}
[data-testid="stExpander"]{background:var(--panel);border:1px solid var(--line);border-radius:12px;}
.stTextInput input,.stNumberInput input,.stTextArea textarea{background:var(--panel2)!important;border-radius:8px!important;}
.panel{background:var(--panel);border:1px solid var(--line);border-top:3px solid var(--red);border-radius:12px;padding:1rem 1.2rem;margin-bottom:.8rem;height:100%;}
.mod-title{font-family:'Exo 2',sans-serif;font-weight:700;font-size:1.05rem;}
.price{color:#FF7A4D;font-family:'Exo 2',sans-serif;font-weight:700;}
.tag{display:inline-block;border:1px solid var(--line);color:var(--mut);border-radius:6px;padding:1px 8px;font-size:.78rem;margin-right:4px;}
.tag.acc{border-color:var(--acc);color:#FF8A63;}
.note{border-left:3px solid var(--acc);background:rgba(242,85,44,.09);padding:.7rem 1rem;border-radius:6px;margin:.6rem 0;}
.err{border-left:3px solid var(--bad);background:rgba(255,194,71,.09);padding:.7rem 1rem;border-radius:6px;margin:.6rem 0;}
.good{border-left:3px solid var(--ok);background:rgba(63,203,143,.09);padding:.7rem 1rem;border-radius:6px;margin:.6rem 0;}
.stage{position:relative;width:100%;aspect-ratio:3/2;border-radius:18px;overflow:hidden;
  background:radial-gradient(ellipse at 50% 0%,#FFFFFF 0%,#E4E8ED 55%,#C5CBD3 100%);box-shadow:0 22px 44px rgba(0,0,0,.45);}
.brand{font-family:'Exo 2',sans-serif;font-style:italic;font-weight:800;line-height:1;display:inline-block;}
.brand .f{display:block;letter-spacing:.02em;background:linear-gradient(180deg,#FFFFFF 0%,#A9AFB8 55%,#E6E9EE 100%);-webkit-background-clip:text;background-clip:text;color:transparent;}
.brand .g{display:block;font-size:.46em;font-weight:700;color:#fff;margin-top:.12em;}
.brand .g::after{content:"";display:block;height:.16em;margin-top:.14em;border-radius:4px;background:linear-gradient(90deg,#FFC21A,#F2552C);transform:skewX(-20deg);}
.hero{font-family:'Exo 2',sans-serif;font-style:italic;font-weight:800;font-size:2.5rem;line-height:1.1;}
small,.muted{color:var(--mut);}
/* Fallback tema gelap tanpa config.toml */
[data-testid="stHeader"]{background:transparent;}
:where(.stApp) p,:where(.stApp) li,:where(.stApp) label{color:var(--tx);}
[data-testid="stWidgetLabel"] p,[data-testid="stCheckbox"] label p,[data-testid="stRadio"] label p{color:var(--tx)!important;}
[data-testid="stCaptionContainer"]{color:var(--mut)!important;}
.stApp input,.stApp textarea{color:var(--tx)!important;-webkit-text-fill-color:var(--tx);}
[data-baseweb="input"],[data-baseweb="base-input"],[data-baseweb="textarea"]{background:var(--panel2)!important;border-color:var(--line)!important;}
[data-baseweb="select"]>div{background:var(--panel2)!important;border-color:var(--line)!important;color:var(--tx)!important;}
[data-baseweb="select"] *{color:var(--tx);}
[data-baseweb="popover"] ul,[data-baseweb="popover"] [role="listbox"]{background:var(--panel2)!important;}
[data-baseweb="popover"] li{color:var(--tx)!important;}
[data-baseweb="popover"] li:hover{background:var(--line)!important;}
.stNumberInput button{background:var(--panel2)!important;color:var(--tx)!important;}
[data-testid="stFileUploaderDropzone"]{background:var(--panel2);}
[data-testid="stAlert"]{background:var(--panel2);color:var(--tx);}
</style>
""", unsafe_allow_html=True)


def brand(size=2.4):
    return f'<div class="brand" style="font-size:{size}rem"><span class="f">FLEXI</span><span class="g">GameSeat</span></div>'


# ══════════════════════════════════════════════
# AUTH
# ══════════════════════════════════════════════
def auth_page():
    left, c = st.columns([1.25, 1], gap="large")
    with left:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(brand(4), unsafe_allow_html=True)
        st.markdown('<p style="font-size:1.15rem;margin:1.2rem 0;max-width:30rem;">Rakit game seat sesuai kebutuhan. '
                    'Mulai dari kursi, tambah monitor, lalu pilih satu kontroler favoritmu.</p>', unsafe_allow_html=True)
        st.markdown(preview_html(["kursi", "monitor", "racing_wheel"])[0], unsafe_allow_html=True)
    with c:
        st.markdown("<br><br>", unsafe_allow_html=True)
        t_login, t_reg, t_own = st.tabs(["Login", "Daftar", "Owner"])

        with t_login:
            with st.form("login"):
                un = st.text_input("Username")
                pw = st.text_input("Password", type="password")
                if st.form_submit_button("Masuk", **FW):
                    u = STORE["users"].get(un)
                    if u and u["password"] == h(pw):
                        st.session_state.update(logged_in=True, role="customer", user=un, cart=[])
                        st.rerun()
                    else:
                        st.error("Username atau password salah.")

        with t_reg:
            with st.form("register"):
                name = st.text_input("Nama lengkap")
                un = st.text_input("Username (unik)")
                email = st.text_input("Email")
                city = st.selectbox("Kota", ["Surabaya", "Jakarta", "Bandung", "Malang", "Semarang", "Lainnya"])
                pw = st.text_input("Password", type="password")
                pw2 = st.text_input("Konfirmasi password", type="password")
                if st.form_submit_button("Buat akun", **FW):
                    if not all([name, un, pw]):
                        st.error("Nama, username, dan password wajib diisi.")
                    elif pw != pw2:
                        st.error("Konfirmasi password tidak cocok.")
                    elif un in STORE["users"]:
                        st.error("Username sudah dipakai. Coba yang lain.")
                    else:
                        STORE["users"][un] = {"password": h(pw), "name": name, "email": email, "kota": city,
                                              "registered_at": datetime.now().strftime("%Y-%m-%d %H:%M")}
                        st.success(f"Akun '{un}' dibuat. Silakan login.")

        with t_own:
            with st.form("owner"):
                un = st.text_input("Username owner")
                pw = st.text_input("Password owner", type="password")
                if st.form_submit_button("Masuk sebagai owner", **FW):
                    if STORE["owners"].get(un) == h(pw):
                        st.session_state.update(logged_in=True, role="owner", user=un)
                        st.rerun()
                    else:
                        st.error("Kredensial owner salah. Demo: owner / flexi2025")


# ══════════════════════════════════════════════
# CUSTOMER
# ══════════════════════════════════════════════
def clear_others():
    """Kursi dilepas -> semua modul lain ikut dilepas."""
    if not st.session_state.get("cfg_kursi"):
        for k in ORDER:
            if k != "kursi":
                st.session_state[f"cfg_{k}"] = False


def customer_module():
    u = st.session_state.user
    ud = STORE["users"][u]
    menu = st.sidebar.radio("Menu", ["Beranda", "Konfigurator", "Keranjang", "Pesanan Saya"])

    if menu == "Beranda":
        hl, hr = st.columns([1, 1.2], gap="large")
        with hl:
            st.markdown(f'<div class="hero">Halo, {ud["name"]}.</div>', unsafe_allow_html=True)
            st.markdown("<p class='muted' style='font-size:1.05rem;'>Mulai dari kursi, lalu tambah modul yang kamu butuhkan.</p>",
                        unsafe_allow_html=True)
            st.markdown(f'<div class="note">Ada <b>{len(valid_combos())} kombinasi valid</b>. Kursi wajib sebagai dasar, '
                        f'monitor opsional, dan hanya boleh satu kontroler: keyboard, racing wheel, atau flight simulator.</div>',
                        unsafe_allow_html=True)
            st.caption("Buka menu Konfigurator di sidebar untuk mulai merakit.")
        with hr:
            st.markdown(preview_html(["kursi", "monitor", "racing_wheel"])[0], unsafe_allow_html=True)
        st.markdown("<h3>Modul tersedia</h3>", unsafe_allow_html=True)
        cols = st.columns(len(ORDER))
        for col, k in zip(cols, ORDER):
            m = STORE["modules"][k]
            with col:
                st.markdown(f'<div class="panel"><div style="font-size:2rem">{m["emoji"]}</div>'
                            f'<div class="mod-title">{m["name"]}</div><div class="price">{fmt(m["price"])}</div>'
                            f'<small>{m["desc"]}</small></div>', unsafe_allow_html=True)

    elif menu == "Konfigurator":
        st.markdown("<h2>Konfigurator Rakitan</h2>", unsafe_allow_html=True)
        left, right = st.columns([1, 1.4], gap="large")

        chair = st.session_state.get("cfg_kursi", False)
        ctrl_sel = [c for c in CONTROLLERS if st.session_state.get(f"cfg_{c}")]

        with left:
            for k in ORDER:
                m = STORE["modules"][k]
                reason = None
                if not m["active"] or m["stock"] <= 0:
                    reason = "Stok habis"
                elif k != "kursi" and not chair:
                    reason = "Pasang kursi dulu"
                elif k in CONTROLLERS and ctrl_sel and k not in ctrl_sel:
                    reason = "Bentrok dengan kontroler yang dipilih"
                with st.container(border=True):
                    st.checkbox(f"{m['emoji']} {m['name']} ({fmt(m['price'])})", key=f"cfg_{k}",
                                disabled=reason is not None, on_change=clear_others if k == "kursi" else None)
                    st.caption(reason if reason else m["desc"])

        sel = sort_sel([k for k in ORDER if st.session_state.get(f"cfg_{k}")])
        errs = validate(sel)

        with right:
            html, mode = preview_html(sel)
            st.markdown(html, unsafe_allow_html=True)
            st.markdown(f'<span class="tag acc">{MODE_LABEL[mode]}</span>', unsafe_allow_html=True)
            if sel:
                st.markdown(f"**{name_of(sel)}**")
                st.markdown(f'<div class="price" style="font-size:1.5rem">{fmt(price_of(sel))}</div>', unsafe_allow_html=True)
            for e in errs if sel else []:
                st.markdown(f'<div class="err">{e}</div>', unsafe_allow_html=True)
            if st.button("Tambah ke keranjang", disabled=bool(errs), **FW):
                st.session_state.cart.append({"modules": sel, "price": price_of(sel)})
                st.success("Rakitan masuk keranjang.")

    elif menu == "Keranjang":
        st.markdown("<h2>Keranjang & Checkout</h2>", unsafe_allow_html=True)
        cart = st.session_state.cart
        if not cart:
            st.info("Keranjang kosong. Buat rakitan dulu di menu Konfigurator.")
            return
        total = 0
        for i, item in enumerate(cart):
            total += item["price"]
            c1, c2, c3 = st.columns([4, 1.5, 1])
            c1.markdown(f"**Rakitan {i + 1}**<br><small>{name_of(item['modules'])}</small>", unsafe_allow_html=True)
            c2.markdown(f'<span class="price">{fmt(item["price"])}</span>', unsafe_allow_html=True)
            if c3.button("Hapus", key=f"rm_{i}"):
                cart.pop(i)
                st.rerun()
        st.markdown(f'<h3>Total: <span class="price">{fmt(total)}</span></h3>', unsafe_allow_html=True)
        with st.form("checkout"):
            a, b = st.columns(2)
            nm = a.text_input("Nama penerima", value=ud["name"])
            hp = a.text_input("Nomor WhatsApp")
            addr = b.text_area("Alamat lengkap")
            pay = b.selectbox("Pembayaran", ["Transfer BCA", "Transfer Mandiri", "QRIS", "COD"])
            if st.form_submit_button("Konfirmasi pesanan", **FW):
                need = {}
                for item in cart:
                    for k in item["modules"]:
                        need[k] = need.get(k, 0) + 1
                short = [STORE["modules"][k]["name"] for k, n in need.items() if STORE["modules"][k]["stock"] < n]
                if not (nm and hp and addr):
                    st.error("Nama, WhatsApp, dan alamat wajib diisi.")
                elif short:
                    st.error("Stok tidak cukup untuk: " + ", ".join(short))
                else:
                    for k, n in need.items():
                        STORE["modules"][k]["stock"] -= n
                    oid = f"ORD{random.randint(10000, 99999)}"
                    STORE["orders"].append({"id": oid, "user": u, "nama": nm, "hp": hp, "alamat": addr, "bayar": pay,
                                            "items": deepcopy(cart), "total": total, "status": STATUSES[0],
                                            "tanggal": datetime.now().strftime("%Y-%m-%d %H:%M")})
                    st.session_state.cart = []
                    st.success(f"Pesanan {oid} dibuat. Stok modul sudah diperbarui.")

    elif menu == "Pesanan Saya":
        st.markdown("<h2>Pesanan Saya</h2>", unsafe_allow_html=True)
        mine = [o for o in STORE["orders"] if o["user"] == u]
        if not mine:
            st.info("Belum ada pesanan.")
        for o in reversed(mine):
            lines = "".join(f"<li>{name_of(it['modules'])}</li>" for it in o["items"])
            st.markdown(f'<div class="panel"><b>{o["id"]}</b> <span class="tag acc">{o["status"]}</span><br>'
                        f'<small>{o["tanggal"]} | {o["bayar"]}</small><ul>{lines}</ul>'
                        f'<span class="price">{fmt(o["total"])}</span></div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════
# OWNER
# ══════════════════════════════════════════════
def owner_module():
    menu = st.sidebar.radio("Panel Owner", ["Dashboard", "Kelola Modul", "Pesanan", "Customer", "Aturan Kompatibilitas"])
    orders = STORE["orders"]

    if menu == "Dashboard":
        st.markdown("<h2>Dashboard</h2>", unsafe_allow_html=True)
        live = [o for o in orders if o["status"] != "Dibatalkan"]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Pendapatan", fmt(sum(o["total"] for o in live)))
        c2.metric("Pesanan", len(orders))
        c3.metric("Akun customer", len(STORE["users"]))
        c4.metric("Rakitan terjual", sum(len(o["items"]) for o in live))
        low = [m["name"] for m in STORE["modules"].values() if m["stock"] <= 3]
        if low:
            st.markdown(f'<div class="err">Stok menipis: {", ".join(low)}</div>', unsafe_allow_html=True)
        if not live:
            st.info("Belum ada pesanan masuk. Grafik muncul setelah ada customer checkout.")
            return
        mod_count = {STORE["modules"][k]["name"]: 0 for k in ORDER}
        combo_count = {}
        for o in live:
            for it in o["items"]:
                for k in it["modules"]:
                    mod_count[STORE["modules"][k]["name"]] += 1
                key = name_of(it["modules"])
                combo_count[key] = combo_count.get(key, 0) + 1
        a, b = st.columns(2)
        a.markdown("<h4>Modul paling sering dipakai</h4>", unsafe_allow_html=True)
        a.bar_chart(pd.Series(mod_count), color="#F5A524")
        b.markdown("<h4>Kombinasi terlaris</h4>", unsafe_allow_html=True)
        b.bar_chart(pd.Series(combo_count), color="#4FD1A5")

    elif menu == "Kelola Modul":
        st.markdown("<h2>Kelola Modul</h2>", unsafe_allow_html=True)
        st.markdown(f'<div class="note">Gambar layer disimpan di <code>{ASSET_LAYER}/nama_modul.png</code>. '
                    f'Gambar kombinasi bisa ditaruh manual di <code>{ASSET_COMBO}/</code> (lihat catatan di bagian atas app.py).</div>',
                    unsafe_allow_html=True)
        for k in ORDER:
            m = STORE["modules"][k]
            has_img = find_file(f"{ASSET_LAYER}/{k}") is not None
            with st.expander(f"{m['emoji']} {m['name']}  |  {fmt(m['price'])}  |  stok {m['stock']}"):
                with st.form(f"mod_{k}"):
                    a, b = st.columns(2)
                    name = a.text_input("Nama", m["name"])
                    price = a.number_input("Harga (Rp)", 0, 100_000_000, m["price"], step=50_000)
                    stock = b.number_input("Stok", 0, 9999, m["stock"])
                    active = b.checkbox("Aktif dijual", m["active"])
                    desc = st.text_area("Deskripsi", m["desc"])
                    up = st.file_uploader(f"Gambar layer {k} (PNG transparan)", type=["png"], key=f"up_{k}")
                    st.caption("Gambar layer tersedia." if has_img else "Belum ada gambar layer, preview memakai ilustrasi dummy.")
                    if st.form_submit_button("Simpan", **FW):
                        m.update(name=name, price=price, stock=stock, active=active, desc=desc)
                        if up is not None:
                            with open(f"{ASSET_LAYER}/{k}.png", "wb") as f:
                                f.write(up.getbuffer())
                        st.success("Modul diperbarui.")
                        st.rerun()

    elif menu == "Pesanan":
        st.markdown("<h2>Pesanan Masuk</h2>", unsafe_allow_html=True)
        if not orders:
            st.info("Belum ada pesanan.")
        for i, o in enumerate(reversed(orders)):
            idx = len(orders) - 1 - i
            lines = "".join(f"<li>{name_of(it['modules'])}</li>" for it in o["items"])
            st.markdown(f'<div class="panel"><b>{o["id"]}</b> <span class="tag acc">{o["status"]}</span><br>'
                        f'<small>{o["tanggal"]} | {o["nama"]} ({o["user"]}) | {o["hp"]} | {o["bayar"]}<br>{o["alamat"]}</small>'
                        f'<ul>{lines}</ul><span class="price">{fmt(o["total"])}</span></div>', unsafe_allow_html=True)
            c1, c2 = st.columns([2, 1])
            new = c1.selectbox("Ubah status", STATUSES, index=STATUSES.index(o["status"]), key=f"st_{o['id']}")
            if c2.button("Simpan status", key=f"sv_{o['id']}"):
                if new == "Dibatalkan" and o["status"] != "Dibatalkan":
                    for it in o["items"]:           # kembalikan stok
                        for k in it["modules"]:
                            STORE["modules"][k]["stock"] += 1
                orders[idx]["status"] = new
                st.rerun()

    elif menu == "Customer":
        st.markdown("<h2>Data Customer</h2>", unsafe_allow_html=True)
        if not STORE["users"]:
            st.info("Belum ada akun terdaftar.")
        else:
            rows = [{"Username": un, "Nama": d["name"], "Email": d["email"], "Kota": d["kota"],
                     "Pesanan": sum(1 for o in orders if o["user"] == un), "Daftar": d["registered_at"]}
                    for un, d in STORE["users"].items()]
            st.dataframe(pd.DataFrame(rows), hide_index=True, **FW)
            du = st.selectbox("Hapus akun", list(STORE["users"].keys()))
            if st.button("Hapus akun terpilih"):
                del STORE["users"][du]
                st.rerun()

    elif menu == "Aturan Kompatibilitas":
        st.markdown("<h2>Aturan Kompatibilitas</h2>", unsafe_allow_html=True)
        st.markdown('<div class="note">1. Kursi wajib sebagai dasar.<br>2. Monitor opsional dan cocok dengan semua kontroler.<br>'
                    '3. Keyboard, Racing Wheel, dan Flight Simulator saling eksklusif (maksimal satu).<br>'
                    'Untuk mengubah aturan, edit <code>CONTROLLERS</code> dan fungsi <code>validate()</code> di app.py.</div>',
                    unsafe_allow_html=True)
        rows = []
        for sel in valid_combos():
            key = "_".join(sel)
            rows.append({"Kombinasi": name_of(sel), "Harga": fmt(price_of(sel)),
                         "Nama file gambar combo": f"{ASSET_COMBO}/{key}.png",
                         "Gambar": "Ada" if find_file(f"{ASSET_COMBO}/{key}") else "Belum"})
        st.dataframe(pd.DataFrame(rows), hide_index=True, **FW)


# ══════════════════════════════════════════════
# SIDEBAR & ROUTER
# ══════════════════════════════════════════════
def render_sidebar():
    with st.sidebar:
        st.markdown(brand(1.9), unsafe_allow_html=True)
        if st.session_state.logged_in:
            u = st.session_state.user
            if st.session_state.role == "customer":
                st.markdown(f"**{STORE['users'][u]['name']}**<br><small>@{u} (customer)</small>", unsafe_allow_html=True)
                if st.session_state.cart:
                    st.caption(f"Keranjang: {len(st.session_state.cart)} rakitan, "
                               f"{fmt(sum(i['price'] for i in st.session_state.cart))}")
            else:
                st.markdown(f"**Owner**<br><small>@{u}</small>", unsafe_allow_html=True)
            st.divider()
            if st.button("Keluar", **FW):
                for k in list(st.session_state.keys()):
                    del st.session_state[k]
                st.rerun()


if st.session_state.logged_in and st.session_state.role == "customer" and st.session_state.user not in STORE["users"]:
    st.session_state.logged_in = False   # akun dihapus owner

render_sidebar()
if not st.session_state.logged_in:
    auth_page()
elif st.session_state.role == "customer":
    customer_module()
else:
    owner_module()
