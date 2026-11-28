from pathlib import Path
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

db_path = Path(__file__).resolve().parent / "expenses.db"

if not db_path.is_file():
    raise SystemExit("expenses.db not found. Check the script's folder.")

sample_accounts = {
    "jdoe": "password1",
    "rsmith": "letmein",
    "achen": "Summer2026",
    "admin": "admin",
}

with sqlite3.connect(db_path) as connection:
    for username, password in sample_accounts.items():
        new_hash = generate_password_hash(password, method="scrypt")

        if not check_password_hash(new_hash, password):
            raise RuntimeError("Password verification failed.")

        result = connection.execute(
            "UPDATE users SET password = ? WHERE username = ?",
            (new_hash, username)
        )

        if result.rowcount != 1:
            raise RuntimeError(
                f"Expected one account for {username}. Changes cancelled."
            )

print("Updated all four sample passwords. Claims were not changed.")