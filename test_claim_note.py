from pathlib import Path

from flask import Flask, render_template


def test_claim_note_is_rendered_as_text():
    project = Path(__file__).resolve().parent
    app = Flask(__name__, template_folder=str(project / "templates"))
    claim = {
        "id": 1,
        "merchant": "Taxi",
        "amount": 12.50,
        "status": "pending",
        "note": "<em>Taxi home</em>",
    }

    with app.test_request_context("/claim/1"):
        html = render_template("claim.html", c=claim)

    assert "&lt;em&gt;Taxi home&lt;/em&gt;" in html
    assert "<em>Taxi home</em>" not in html