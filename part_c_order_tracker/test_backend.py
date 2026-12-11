"""Automated tests for Part C backend (CSV generation, SQLite, search, flags, replies)."""

import csv
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path

import database
import generate_data

FIXED_REF_DATE = datetime(2026, 12, 1, 12, 0, 0)


def run_all_tests() -> None:
    # 1. CSV generation & preservation of original 4 records
    with open(generate_data.ORDERS_CSV, newline="", encoding="utf-8") as f:
        csv_orders = list(csv.DictReader(f))
    assert len(csv_orders) == 1000, f"Expected 1000 rows, got {len(csv_orders)}"
    by_id = {r["order_id"]: r for r in csv_orders}
    assert by_id["DB10231"]["customer_phone"] == "9876500011"
    assert by_id["DB10231"]["awb"] == "DL883201"
    assert by_id["DB10232"]["status"] == "delivered"
    assert by_id["DB10233"]["status"] == "packed"
    assert by_id["DB10234"]["status"] == "returned"

    # Deterministic check: running generate_orders twice produces identical rows
    run1 = generate_data.generate_orders(target_total=1000, seed=42)
    run2 = generate_data.generate_orders(target_total=1000, seed=42)
    assert run1 == run2, "generate_orders must be deterministic"

    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "test_orders.db"

        # 2. SQLite initialization & CSV import
        counts = database.init_db(db_path=db_path)
        assert counts["orders"] == 1000
        assert counts["tickets"] >= 2

        # Repeated initialization must not duplicate records
        counts_repeat = database.init_db(db_path=db_path)
        assert counts_repeat["orders"] == 1000
        assert counts_repeat["tickets"] == counts["tickets"]

        # Verify indexes exist
        with database.get_connection(db_path) as conn:
            idx_names = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index'"
                ).fetchall()
            }
        for expected_idx in (
            "idx_orders_order_id",
            "idx_orders_phone",
            "idx_orders_awb",
            "idx_orders_created_at",
            "idx_tickets_phone_status",
        ):
            assert expected_idx in idx_names, f"Missing index: {expected_idx}"

        # 3. Search by phone, order ID, and AWB + newest-first ordering
        res_phone = database.search_orders("9876500011", db_path=db_path, reference_date=FIXED_REF_DATE)
        assert res_phone["customer_name"] == "Asha R"
        assert [o["order_id"] for o in res_phone["orders"]] == ["DB10233", "DB10231"]

        res_id = database.search_orders("db10231", db_path=db_path, reference_date=FIXED_REF_DATE)
        assert res_id["customer_phone"] == "9876500011"
        assert len(res_id["orders"]) == 2

        res_awb = database.search_orders("dl883201", db_path=db_path, reference_date=FIXED_REF_DATE)
        assert res_awb["customer_phone"] == "9876500011"
        assert res_awb["orders"][0]["order_id"] == "DB10233"

        # 4. Missing or invalid search inputs
        for bad_query in ("", "   ", "DB999999", "0000000000", "INVALID_AWB"):
            res_bad = database.search_orders(bad_query, db_path=db_path, reference_date=FIXED_REF_DATE)
            assert res_bad["orders"] == []
            assert res_bad["customer_phone"] is None

        # 5. Delayed-shipment detection (fixed reference date: 2026-12-01)
        # DB10231 created 2026-11-20 (11 days before 2026-12-01), status=shipped -> DELAYED
        delayed_map = {o["order_id"]: o["is_delayed"] for o in res_phone["orders"]}
        assert delayed_map["DB10231"] is True
        assert delayed_map["DB10233"] is False  # status=packed

        # Delivered/returned >7 days old must NOT be flagged as delayed
        assert not database.is_order_delayed(
            {"status": "delivered", "created_at": "2026-11-01T10:00:00"},
            reference_date=FIXED_REF_DATE,
        )
        assert not database.is_order_delayed(
            {"status": "shipped", "created_at": "2026-11-26T10:00:00"},
            reference_date=FIXED_REF_DATE,
        )

        # 6. Multiple-open-ticket detection
        # 9876500011 has T501 (open) and T503 (open) -> 2 open tickets -> True
        assert res_phone["open_ticket_count"] == 2
        assert res_phone["has_multiple_open_tickets"] is True

        # 9876500022 has T504 (open) and T505 (closed) -> 1 open ticket -> False
        res_rohit = database.search_orders("9876500022", db_path=db_path, reference_date=FIXED_REF_DATE)
        assert res_rohit["open_ticket_count"] == 1
        assert res_rohit["has_multiple_open_tickets"] is False

        # 7. All four suggested reply statuses
        reply_packed = database.generate_suggested_reply(
            {"order_id": "DB10233", "customer_name": "Asha R", "status": "packed"}
        )
        assert "packed" in reply_packed.lower() and "DB10233" in reply_packed

        reply_shipped = database.generate_suggested_reply(
            {"order_id": "DB10231", "customer_name": "Asha R", "status": "shipped", "courier": "Delhivery", "awb": "DL883201"}
        )
        assert "shipped" in reply_shipped.lower() and "DL883201" in reply_shipped

        reply_delivered = database.generate_suggested_reply(
            {"order_id": "DB10232", "customer_name": "Rohit K", "status": "delivered", "courier": "BlueDart", "awb": "BD772110"}
        )
        assert "delivered" in reply_delivered.lower() and "DB10232" in reply_delivered

        reply_returned = database.generate_suggested_reply(
            {"order_id": "DB10234", "customer_name": "Meera S", "status": "returned", "courier": "Delhivery", "awb": "DL883355"}
        )
        assert "returned" in reply_returned.lower() and "DB10234" in reply_returned

        # 8. Open tickets context check
        open_tickets = database.get_open_tickets_with_context(db_path=db_path, reference_date=FIXED_REF_DATE)
        assert len(open_tickets) == 4
        assert all(t["ticket"]["status"] == "open" for t in open_tickets)

    print("ALL PART C BACKEND TESTS PASSED")


if __name__ == "__main__":
    run_all_tests()
