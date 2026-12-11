"""Flask route tests for Part C using Flask's built-in test client."""

import tempfile
from datetime import datetime
from pathlib import Path

from app import create_app

FIXED_REF_DATE = datetime(2026, 12, 1, 12, 0, 0)


def run_all_tests() -> None:
    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "test_flask.db"
        flask_app = create_app(db_path=db_path, reference_date=FIXED_REF_DATE)
        flask_app.config["TESTING"] = True
        client = flask_app.test_client()

        # 1. Dashboard rendering (/)
        resp = client.get("/")
        assert resp.status_code == 200
        html = resp.get_data(as_text=True)
        assert "Support Dashboard" in html
        assert "1000" in html
        assert "T501" in html and "Asha R" in html
        assert "Delayed Shipment" in html
        assert "2 Open Tickets" in html
        assert "<textarea" in html
        assert "built-in method items" not in html
        assert "Instant Coffee x3" in html

        # 2. Search by phone (9876500011) -> newest first (DB10233 before DB10231)
        resp_phone = client.get("/search?q=9876500011")
        assert resp_phone.status_code == 200
        html_phone = resp_phone.get_data(as_text=True)
        assert "Asha R" in html_phone
        assert "built-in method items" not in html_phone
        assert "Cold Brew 6-pack x1" in html_phone
        tbody = html_phone.split("<tbody>", 1)[1]
        assert tbody.index("DB10233") < tbody.index("DB10231")
        assert "Delayed (&gt;7d)" in html_phone
        assert "2 Open Tickets" in html_phone

        # 3. Search by order ID (DB10232) and AWB (DL883355)
        resp_id = client.get("/search?q=DB10232")
        assert resp_id.status_code == 200
        assert "Rohit K" in resp_id.get_data(as_text=True)

        resp_awb = client.get("/search?q=DL883355")
        assert resp_awb.status_code == 200
        assert "Meera S" in resp_awb.get_data(as_text=True)

        # 4. Missing & invalid search input
        resp_empty = client.get("/search")
        assert resp_empty.status_code == 200
        assert "Enter a customer phone number" in resp_empty.get_data(as_text=True)

        resp_missing = client.get("/search?q=NO_SUCH_ORDER")
        assert resp_missing.status_code == 200
        assert "No orders found matching" in resp_missing.get_data(as_text=True)

        # 5. Open tickets page (/tickets) & editable suggested replies for statuses
        resp_tickets = client.get("/tickets")
        assert resp_tickets.status_code == 200
        html_tickets = resp_tickets.get_data(as_text=True)
        for tid in ("T501", "T502", "T503", "T504"):
            assert tid in html_tickets
        assert "T505" not in html_tickets  # closed ticket must not appear
        assert "currently packed" in html_tickets
        assert "marked delivered" in html_tickets
        assert "marked as returned" in html_tickets

    print("ALL PART C FLASK ROUTE TESTS PASSED")


if __name__ == "__main__":
    run_all_tests()
