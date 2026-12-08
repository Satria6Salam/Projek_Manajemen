"""Mengganti password akun demo di database lokal. Password diketik sendiri dan tidak ditampilkan.

Pakai (dari folder backend):  .venv\\Scripts\\python ganti_password_demo.py
"""
import getpass
import sqlite3

from app.core.password_policy import validate_password
from app.core.security import hash_password

EMAIL = "demo@gmail.com"

baru = getpass.getpass("Password baru (tidak tampil saat diketik): ")
if baru != getpass.getpass("Ulangi password baru: "):
    raise SystemExit("Tidak sama. Tidak ada yang diubah.")
try:
    validate_password(baru)
except ValueError as e:
    raise SystemExit(f"Password ditolak: {e}")
with sqlite3.connect("strukku.db") as db:
    n = db.execute("update users set password_hash = ? where email = ?", (hash_password(baru), EMAIL)).rowcount
print("Password akun demo sudah diganti." if n == 1 else "Akun tidak ditemukan.")
