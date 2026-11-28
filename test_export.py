import csv
import io
import secrets
import sqlite3


def test_export_contains_only_signed_in_users_claims(tmp_path, monkeypatch):
    # app.py reads this variable when it is imported.
    monkeypatch.setenv("MERIDIAN_SECRET_KEY", secrets.token_hex(32))
    import app as meridian

    test_db = tmp_path / "expenses.db"
    monkeypatch.setattr(meridian, "DB", str(test_db))

    connection = sqlite3.connect(test_db)
    try:
        with connection:
            connection.execute("""
                CREATE TABLE claims (
                    id INTEGER PRIMARY KEY, user_id INTEGER, merchant TEXT,
                    amount REAL, note TEXT, status TEXT
                )
            """)
            connection.executemany(
                "INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (1, 10, "Jane Taxi", 12.50, "Airport", "pending"),
                    (2, 20, "Rob Hotel", 80.00, "Overnight", "pending"),
                ],
            )
    finally:
        connection.close()

    client = meridian.app.test_client()
    with client.session_transaction() as session:
        session["uid"] = 10  # Jane's test user ID

    response = client.get("/export?month=2026-09")

    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    csv_text = response.data.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert [(row["id"], row["merchant"]) for row in rows] == [
        ("1", "Jane Taxi")
    ]