import streamlit as st
import firebase_admin
from firebase_admin import credentials, firestore
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px

# ========== INIT FIREBASE ==========
@st.cache_resource
def init_firebase():
    if not firebase_admin._apps:
        cred_dict = dict(st.secrets["firebase"])
        cred_dict["private_key"] = cred_dict["private_key"].replace("\\n", "\n")
        cred = credentials.Certificate(cred_dict)
        firebase_admin.initialize_app(cred)
    return firestore.client()

db = init_firebase()

# ========== AUTH OWNER SEDERHANA ==========
def check_password():
    if "owner_logged_in" in st.session_state and st.session_state.owner_logged_in:
        return True

    st.markdown("## 🔐 Login Owner")
    with st.form("login_form"):
        pwd = st.text_input("Password Owner", type="password")
        submit = st.form_submit_button("Masuk")
        if submit:
            if pwd == st.secrets["auth"]["owner_password"]:
                st.session_state.owner_logged_in = True
                st.rerun()
            else:
                st.error("Password salah")
    return False

if not check_password():
    st.stop()

# ========== LOAD DATA ==========
@st.cache_data(ttl=30)  # cache 30 detik
def load_data():
    products = [doc.to_dict() for doc in db.collection("products").stream()]
    transactions = [doc.to_dict() for doc in db.collection("transactions").stream()]
    purchases = [doc.to_dict() for doc in db.collection("purchases").stream()]
    return products, transactions, purchases

products, transactions, purchases = load_data()

# ========== HEADER ==========
st.title("📊 Dashboard Toko Alvinda")
st.caption(f"Update terakhir: {datetime.now().strftime('%d %b %Y, %H:%M:%S')}")

if st.button("🔄 Refresh Data"):
    load_data.clear()
    st.rerun()

st.divider()

# ========== METRICS HARI INI ==========
today_str = datetime.now().strftime("%Y-%m-%d")
today_trx = [t for t in transactions if t.get("tanggal", "").startswith(today_str)]
today_revenue = sum(t.get("total", 0) for t in today_trx)
today_items = sum(
    sum(item.get("qty", 0) for item in t.get("items", []))
    for t in today_trx
)

low_stock = [p for p in products if p.get("stok_akhir", 0) < 5]
total_stock_value = sum(
    p.get("harga_beli", 0) * p.get("stok_akhir", 0) for p in products
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("💰 Penjualan Hari Ini", f"Rp {today_revenue:,.0f}".replace(",", "."))
c2.metric("🧾 Transaksi Hari Ini", len(today_trx))
c3.metric("📦 Item Terjual", today_items)
c4.metric("⚠️ Stok Menipis", len(low_stock))

st.divider()

# ========== GRAFIK PENJUALAN 7 HARI ==========
st.subheader("📈 Penjualan 7 Hari Terakhir")

daily = []
for i in range(6, -1, -1):
    day = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
    day_trx = [t for t in transactions if t.get("tanggal", "").startswith(day)]
    daily.append({
        "Tanggal": datetime.strptime(day, "%Y-%m-%d").strftime("%d %b"),
        "Total (Rp)": sum(t.get("total", 0) for t in day_trx),
        "Transaksi": len(day_trx),
    })

df_daily = pd.DataFrame(daily)
fig = px.bar(df_daily, x="Tanggal", y="Total (Rp)", text="Transaksi",
             color="Total (Rp)", color_continuous_scale="Blues")
fig.update_layout(height=300, margin=dict(l=0, r=0, t=0, b=0))
st.plotly_chart(fig, use_container_width=True)

st.divider()

# ========== TABEL TRANSAKSI TERBARU ==========
st.subheader("🧾 20 Transaksi Terbaru")
recent = sorted(transactions, key=lambda x: x.get("tanggal", ""), reverse=True)[:20]
if recent:
    df_trx = pd.DataFrame([{
        "ID": t.get("id", "-"),
        "Tanggal": t.get("tanggal", "-"),
        "Item": sum(i.get("qty", 0) for i in t.get("items", [])),
        "Total": f"Rp {t.get('total', 0):,.0f}".replace(",", "."),
        "Bayar": f"Rp {t.get('bayar', 0):,.0f}".replace(",", "."),
    } for t in recent])
    st.dataframe(df_trx, use_container_width=True, hide_index=True)
else:
    st.info("Belum ada transaksi")

st.divider()

# ========== STOK MENIPIS ==========
st.subheader("⚠️ Produk Stok Menipis (< 5)")
if low_stock:
    df_low = pd.DataFrame([{
        "Kode": p.get("kode", "-"),
        "Nama": p.get("nama", "-"),
        "Stok": p.get("stok_akhir", 0),
        "Harga Beli": f"Rp {p.get('harga_beli', 0):,.0f}".replace(",", "."),
    } for p in sorted(low_stock, key=lambda x: x.get("stok_akhir", 0))])
    st.dataframe(df_low, use_container_width=True, hide_index=True)
else:
    st.success("Semua stok aman ✅")

# ========== SIDEBAR ==========
with st.sidebar:
    st.header("📊 Info Toko")
    st.metric("Total Produk", len(products))
    st.metric("Total Transaksi", len(transactions))
    st.metric("Total Pembelian", len(purchases))
    st.metric("Nilai Stok", f"Rp {total_stock_value:,.0f}".replace(",", "."))
    st.divider()
    if st.button("🚪 Logout"):
        st.session_state.owner_logged_in = False
        st.rerun()