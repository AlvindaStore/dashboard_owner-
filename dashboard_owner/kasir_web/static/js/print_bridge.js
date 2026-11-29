// Bridge ke aplikasi Android (Thermer / Bluetooth Printer+ / RawBT)
// Data struk dikirim via intent URL. Aplikasi bridge akan handle Bluetooth Classic.

function printViaBridge() {
  if (!lastReceipt) return alert("Belum ada struk");

  // Opsi 1: RawBT (paling populer, support iWare)
  // Format: rawbt:<escpos_encoded_text>
  const encoded = encodeURIComponent(lastReceipt);
  const rawbtUrl = `rawbt:${encoded}`;

  // Opsi 2: Thermer / Bluetooth Printer+
  // Format: intent://print?text=...#Intent;package=com.thermer;end
  const thermErUrl = `intent://print?text=${encoded}#Intent;scheme=myapp;package=com.thermer.print;end`;

  // Coba RawBT dulu
  const iframe = document.createElement("iframe");
  iframe.style.display = "none";
  iframe.src = rawbtUrl;
  document.body.appendChild(iframe);

  setTimeout(() => document.body.removeChild(iframe), 2000);

  // Kalau RawBT tidak terinstall, user bisa manual buka aplikasi bridge
  setTimeout(() => {
    alert(
      "Jika struk tidak tercetak otomatis:\n" +
      "1. Install 'RawBT' dari Play Store (gratis)\n" +
      "2. Pair printer iWare via Bluetooth di HP\n" +
      "3. Buka RawBT → setting → pilih printer iWare\n" +
      "4. Coba print lagi"
    );
  }, 1500);
}