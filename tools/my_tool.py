"""Cari dua menu yang sering dibeli bersama oleh member Warung Nirmala."""

import json
from itertools import combinations
from pathlib import Path

from strands import tool

from agent import rag

MEMBERS_FILE = Path(__file__).resolve().parent.parent / "data" / "members.json"


def baca_menu():
    """Siapkan harga dan kategori agar bisa dicari berdasarkan nama menu."""
    daftar_menu = rag.list_items(rag.ensure_index())
    harga = {}
    kategori = {}

    for menu in daftar_menu:
        nama = menu["name"]
        kategori[nama] = menu["category"]

        # Ubah teks "Rp 28.000" menjadi angka 28000 agar bisa dijumlahkan.
        angka = menu["price"].replace("Rp", "").replace(".", "")
        harga[nama] = int(angka)

    return harga, kategori


def hitung_pasangan(data, harga):
    """Hitung jumlah struk dan simpan ID pembeli untuk setiap pasangan menu."""
    periode = data["program"]["period"]
    total_struk = 0
    jumlah_struk = {}
    pembeli = {}

    for member in data["members"]:
        for struk in member["transactions"]:
            tanggal = struk["date"]
            if tanggal < periode["from"] or tanggal > periode["to"]:
                continue

            # Semua struk dalam periode ini masuk perhitungan persentase,
            # termasuk struk yang hanya berisi satu menu.
            total_struk += 1

            # Set menyimpan tiap nama sekali, meskipun pembeli memesan banyak porsi.
            menu_unik = set()
            for item in struk["items"]:
                nama = item["name"]
                if nama in harga:
                    menu_unik.add(nama)

            # A, B, C menghasilkan tiga pasangan: AB, AC, BC.
            # Urutkan dahulu supaya AB dan BA selalu dihitung sebagai pasangan yang sama.
            for pasangan in combinations(sorted(menu_unik), 2):
                if pasangan not in jumlah_struk:
                    jumlah_struk[pasangan] = 0
                    pembeli[pasangan] = set()

                jumlah_struk[pasangan] += 1
                # Member yang membeli berulang kali tetap dihitung satu orang.
                pembeli[pasangan].add(member["member_id"])

    return total_struk, jumlah_struk, pembeli


@tool
def suggest_bundles(
    menu_name: str = "",
    max_price: int = 0,
    limit: int = 3,
    food_and_drink: bool = False,
) -> dict:
    """Cari ide paket dua menu yang sering dibeli bersama oleh member.

    Gunakan saat pengguna meminta ide paket atau pasangan menu berdasarkan
    riwayat pembelian. Harga yang ditampilkan adalah harga normal.
    Jangan gunakan untuk pertanyaan tentang promo aktif, poin, daftar menu,
    atau rekomendasi satu hidangan berdasarkan selera.

    Args:
        menu_name: Nama menu yang wajib ada dalam paket, misalnya "Soto Ayam".
        max_price: Batas harga paket dalam rupiah. Angka 0 berarti tanpa batas.
        limit: Jumlah paket yang diminta, antara 1 dan 10. Nilai awalnya 3.
        food_and_drink: Isi True jika paket harus berisi satu makanan dan satu minuman.
    """
    # 1. Periksa batas harga dan jumlah paket yang diminta.
    if max_price < 0 or limit < 1 or limit > 10:
        return {"message": "Batas harga minimal Rp0 dan jumlah paket harus 1–10."}

    # 2. Cari nama lengkap menu. Jika "ayam" cocok dengan beberapa menu,
    #    minta pengguna memilih salah satunya.
    harga, kategori = baca_menu()
    kata_kunci = menu_name.strip().casefold()
    menu_pilihan = ""

    if kata_kunci:
        pilihan = []
        for nama in harga:
            if kata_kunci in nama.casefold():
                pilihan.append(nama)

        if not pilihan:
            return {"message": f"Menu {menu_name} tidak ditemukan."}
        if len(pilihan) > 1:
            return {"message": "Pilih satu menu yang dimaksud.", "choices": pilihan}
        menu_pilihan = pilihan[0]

    # 3. Baca riwayat pembelian dan hitung pasangan di semua struk.
    data = json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
    total_struk, jumlah_struk, pembeli = hitung_pasangan(data, harga)

    # 4. Dahulukan pasangan dengan struk terbanyak, lalu pembeli terbanyak.
    #    Tanda minus membuat angka terbesar muncul dulu. Jika seri, gunakan abjad.
    def urutan(pasangan):
        frekuensi = jumlah_struk[pasangan]
        jumlah_pembeli = len(pembeli[pasangan])
        return -frekuensi, -jumlah_pembeli, pasangan

    peringkat = sorted(jumlah_struk, key=urutan)

    # 5. Ambil paket sesuai permintaan, mulai dari peringkat teratas.
    daftar_paket = []
    for pasangan in peringkat:
        menu_a, menu_b = pasangan
        if menu_pilihan and menu_pilihan not in pasangan:
            continue

        if food_and_drink:
            jenis_paket = {kategori[menu_a], kategori[menu_b]}
            if jenis_paket != {"Makanan", "Minuman"}:
                continue

        harga_paket = harga[menu_a] + harga[menu_b]
        if max_price > 0 and harga_paket > max_price:
            continue

        # Contoh: pasangan yang muncul di 14 dari 78 struk mendapat 17,95%.
        frekuensi = jumlah_struk[pasangan]
        persentase = round(100 * frekuensi / total_struk, 2)
        daftar_paket.append({
            "prices_rp": {menu_a: harga[menu_a], menu_b: harga[menu_b]},
            "regular_total_rp": harga_paket,
            "orders_together": frekuensi,
            "distinct_members": len(pembeli[pasangan]),
            "percent_of_all_orders": persentase,
        })

        if len(daftar_paket) == limit:
            break

    # 6. Kirim ringkasan ke agent tanpa menyertakan identitas pembeli.
    hasil = {
        "period": data["program"]["period"],
        "total_member_orders": total_struk,
        "bundles": daftar_paket,
    }
    if not daftar_paket:
        hasil["message"] = "Tidak ada pasangan menu yang sesuai dalam transaksi periode ini."
    return hasil
