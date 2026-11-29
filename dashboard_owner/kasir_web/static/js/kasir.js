let products = [];
let cart = [];
let lastReceipt = "";

const rupiah = n => "Rp " + Number(n).toLocaleString("id-ID");

async function loadProducts() {
  const res = await fetch("/api/products");
  products = await res.json();
  renderProducts();
}

function renderProducts() {
  const q = document.getElementById("search").value.toLowerCase();
  const list = document.getElementById("product-list");
  list.innerHTML = "";
  products
    .filter(p => !q || p.nama.toLowerCase().includes(q) || p.kode.toLowerCase().includes(q) || (p.barcode||"").includes(q))
    .forEach(p => {
      const div = document.createElement("div");
      div.className = "col-6 col-lg-4";
      div.innerHTML = `
        <div class="card product-card h-100 ${p.stok_akhir <= 0 ? "opacity-50" : ""}" onclick="addToCart('${p.kode}')">
          <div class="card-body p-2">
            <div class="fw-bold small">${p.nama}</div>
            <div class="text-primary small">${rupiah(p.harga_jual)}</div>
            <div class="text-muted small">Stok: ${p.stok_akhir}</div>
          </div>
        </div>`;
      list.appendChild(div);
    });
}

function addToCart(kode) {
  const p = products.find(x => x.kode === kode);
  if (!p || p.stok_akhir <= 0) return alert("Stok habis");
  const existing = cart.find(i => i.kode === kode);
  if (existing) {
    if (existing.qty >= p.stok_akhir) return alert("Stok tidak cukup");
    existing.qty++;
  } else {
    cart.push({ kode, nama: p.nama, harga: p.harga_jual, qty: 1 });
  }
  renderCart();
}

function renderCart() {
  const list = document.getElementById("cart-list");
  list.innerHTML = cart.length ? "" : "<p class='text-muted text-center my-3'>Keranjang kosong</p>";
  cart.forEach((i, idx) => {
    const row = document.createElement("div");
    row.className = "d-flex justify-content-between align-items-center border-bottom py-2";
    row.innerHTML = `
      <div class="small">
        <div class="fw-bold">${i.nama}</div>
        <div class="text-muted">${rupiah(i.harga)} x ${i.qty}</div>
      </div>
      <div class="d-flex align-items-center gap-1">
        <button class="btn btn-sm btn-outline-secondary" onclick="changeQty(${idx},-1)">−</button>
        <span>${i.qty}</span>
        <button class="btn btn-sm btn-outline-secondary" onclick="changeQty(${idx},1)">+</button>
        <button class="btn btn-sm btn-outline-danger" onclick="removeItem(${idx})">✕</button>
      </div>`;
    list.appendChild(row);
  });
  updateTotals();
}

function changeQty(idx, d) {
  cart[idx].qty += d;
  if (cart[idx].qty <= 0) cart.splice(idx, 1);
  renderCart();
}

function removeItem(idx) {
  cart.splice(idx, 1);
  renderCart();
}

function updateTotals() {
  const sub = cart.reduce((s, i) => s + i.harga * i.qty, 0);
  const d = parseFloat(document.getElementById("diskon").value) || 0;
  const p = parseFloat(document.getElementById("ppn").value) || 0;
  const afterD = sub - sub * d / 100;
  const total = afterD + afterD * p / 100;
  const bayar = parseFloat(document.getElementById("bayar").value) || 0;
  document.getElementById("subtotal").textContent = rupiah(sub);
  document.getElementById("total").textContent = rupiah(total);
  document.getElementById("kembali").textContent = rupiah(Math.max(0, bayar - total));
}

document.getElementById("search").addEventListener("input", renderProducts);
document.getElementById("diskon").addEventListener("input", updateTotals);
document.getElementById("ppn").addEventListener("input", updateTotals);
document.getElementById("bayar").addEventListener("input", updateTotals);

document.getElementById("btn-checkout").addEventListener("click", async () => {
  if (!cart.length) return alert("Keranjang kosong");
  const bayar = parseFloat(document.getElementById("bayar").value) || 0;
  const res = await fetch("/api/checkout", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      items: cart,
      diskon: parseFloat(document.getElementById("diskon").value) || 0,
      ppn: parseFloat(document.getElementById("ppn").value) || 0,
      bayar
    })
  });
  const data = await res.json();
  if (!data.ok) return alert("Gagal: " + data.error);

  lastReceipt = buildReceiptText(data.data);
  document.getElementById("receipt-text").textContent = lastReceipt;
  new bootstrap.Modal(document.getElementById("receiptModal")).show();

  cart = [];
  document.getElementById("bayar").value = "";
  renderCart();
  loadProducts();
});

function buildReceiptText(t) {
  const line = "=".repeat(32);
  const dash = "-".repeat(32);
  let s = `${line}\n     TOKO ALVIANDA\nJl. Raya Majalaya Bengle\n   Telp: 0821-1453-3184\n${line}\n`;
  s += `ID: ${t.id}\nTgl: ${t.tanggal}\nKasir: ${t.kasir_nama}\n${dash}\n`;
  t.items.forEach(i => {
    s += `${i.nama.substring(0,20)}\n  ${i.qty} x ${i.harga} = ${i.qty * i.harga}\n`;
  });
  s += `${dash}\nSubtotal: ${t.subtotal}\nDiskon: ${t.diskon}%\nPPN: ${t.ppn}%\nTotal: ${t.total}\nBayar: ${t.bayar}\nKembali: ${t.kembali}\n${line}\n  TERIMA KASIH\n${line}\n\n\n`;
  return s;
}

loadProducts();