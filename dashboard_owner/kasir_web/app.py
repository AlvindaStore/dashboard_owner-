import os
import json
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import firebase_admin
from firebase_admin import credentials, firestore

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "ganti-ini-di-production")

# ========== FIREBASE INIT ==========
if not firebase_admin._apps:
    cred_json = os.environ.get("FIREBASE_CREDENTIALS")
    if cred_json:
        cred = credentials.Certificate(json.loads(cred_json))
    else:
        cred = credentials.Certificate("firebase_config/service_account.json")
    firebase_admin.initialize_app(cred)

db = firestore.client()

# ========== KASIR ACCOUNTS (sederhana, disimpan di Firestore) ==========
def get_kasir_by_username(username):
    docs = db.collection("kasir_users").where("username", "==", username).limit(1).stream()
    for d in docs:
        return {"id": d.id, **d.to_dict()}
    return None

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "kasir_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

# ========== ROUTES ==========
@app.route("/")
def index():
    return redirect(url_for("kasir") if "kasir_id" in session else url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        user = get_kasir_by_username(username)
        if user and user.get("password") == password:  # ⚠️ plain text, lihat catatan
            session["kasir_id"] = user["id"]
            session["kasir_nama"] = user.get("nama", username)
            return redirect(url_for("kasir"))
        return render_template("login.html", error="Username/password salah")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/kasir")
@login_required
def kasir():
    return render_template("kasir.html", kasir_nama=session.get("kasir_nama"))

# ========== API ==========
@app.route("/api/products")
@login_required
def api_products():
    products = []
    for doc in db.collection("products").stream():
        p = doc.to_dict()
        products.append({
            "kode": p.get("kode"),
            "nama": p.get("nama"),
            "harga_jual": p.get("harga_jual", 0),
            "stok_akhir": p.get("stok_akhir", 0),
            "barcode": p.get("barcode", ""),
        })
    return jsonify(products)

@app.route("/api/checkout", methods=["POST"])
@login_required
def api_checkout():
    data = request.get_json()
    items = data.get("items", [])
    diskon = float(data.get("diskon", 0))
    ppn = float(data.get("ppn", 0))
    bayar = float(data.get("bayar", 0))

    if not items:
        return jsonify({"ok": False, "error": "Keranjang kosong"}), 400

    # Hitung total
    subtotal = sum(i["qty"] * i["harga"] for i in items)
    total = subtotal - (subtotal * diskon / 100) + ((subtotal - subtotal * diskon / 100) * ppn / 100)
    if bayar < total:
        return jsonify({"ok": False, "error": "Pembayaran kurang"}), 400

    trx_id = f"TRX{datetime.now().strftime('%Y%m%d%H%M%S')}"
    trx_data = {
        "id": trx_id,
        "tanggal": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "kasir_id": session["kasir_id"],
        "kasir_nama": session["kasir_nama"],
        "items": items,
        "subtotal": subtotal,
        "diskon": diskon,
        "ppn": ppn,
        "total": total,
        "bayar": bayar,
        "kembali": bayar - total,
        "source": "kasir_web",
    }

    # Simpan transaksi
    db.collection("transactions").document(trx_id).set(trx_data)

    # Kurangi stok
    batch = db.batch()
    for item in items:
        prod_ref = db.collection("products").document(item["kode"])
        snap = prod_ref.get()
        if snap.exists:
            current = snap.to_dict().get("stok_akhir", 0)
            new_stok = max(0, current - item["qty"])
            batch.update(prod_ref, {"stok_akhir": new_stok})
    batch.commit()

    return jsonify({"ok": True, "trx_id": trx_id, "data": trx_data})

@app.route("/api/test_firebase")
@login_required
def test_firebase():
    try:
        db.collection("test").document("ping").set({"t": datetime.now().isoformat()})
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)