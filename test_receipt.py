import secrets
import sqlite3


def test_only_owner_can_read_receipt(tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_SECRET_KEY", secrets.token_hex(32))
    import app as meridian

    # Use a temporary database and receipt directory for this test.
    test_db = tmp_path / "expenses.db"
    monkeypatch.setattr(meridian, "DB", str(test_db))
    monkeypatch.setattr(meridian.app, "root_path", str(tmp_path))

    connection = sqlite3.connect(test_db)
    try:
        with connection:
            connection.execute(
                "CREATE TABLE claims (id INTEGER PRIMARY KEY, user_id INTEGER)"
            )
            connection.execute(
                "INSERT INTO claims (id, user_id) VALUES (?, ?)", (1, 10)
            )
    finally:
        connection.close()

    receipts = tmp_path / "receipts"
    receipts.mkdir()
    receipt_text = "Jane's test receipt for the airport taxi"
    (receipts / "claim-1.txt").write_text(receipt_text, encoding="utf-8")

    jane = meridian.app.test_client()
    rob = meridian.app.test_client()
    with jane.session_transaction() as session:
        session["uid"] = 10
    with rob.session_transaction() as session:
        session["uid"] = 20

    receipt_url = "/receipt?f=claim-1.txt"

    with jane.get(receipt_url) as owner_response:
        assert owner_response.status_code == 200
        assert owner_response.get_data(as_text=True) == receipt_text

    with rob.get(receipt_url) as other_response:
        assert other_response.status_code == 403
        assert receipt_text not in other_response.get_data(as_text=True)