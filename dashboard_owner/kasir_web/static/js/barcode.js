let qrScanner = null;

document.getElementById("scanModal").addEventListener("shown.bs.modal", () => {
  if (!qrScanner) qrScanner = new Html5Qrcode("qr-reader");
  qrScanner.start(
    { facingMode: "environment" },
    { fps: 10, qrbox: { width: 250, height: 150 } },
    (text) => {
      // cari produk by barcode
      const p = products.find(x => x.barcode === text);
      if (p) addToCart(p.kode);
      else alert("Barcode tidak dikenal: " + text);
      qrScanner.stop();
      bootstrap.Modal.getInstance(document.getElementById("scanModal")).hide();
    },
    () => {}
  ).catch(err => console.error(err));
});

document.getElementById("scanModal").addEventListener("hidden.bs.modal", () => {
  if (qrScanner) qrScanner.stop().catch(() => {});
});