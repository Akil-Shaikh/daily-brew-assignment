"""SQLite initialization, CSV import, indexed search, flags, and reply suggestions for Part C."""

import contextlib
import csv
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "orders.db"
DEFAULT_ORDERS_CSV = BASE_DIR / "data" / "orders.csv"
DEFAULT_TICKETS_CSV = BASE_DIR / "data" / "tickets.csv"

DELAY_THRESHOLD_DAYS = 7


@contextlib.contextmanager
def get_connection(db_path: Path = DEFAULT_DB_PATH):
    """Yield an SQLite connection that commits on success and always closes cleanly."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(
    db_path: Path = DEFAULT_DB_PATH,
    orders_csv: Path = DEFAULT_ORDERS_CSV,
    tickets_csv: Path = DEFAULT_TICKETS_CSV,
) -> dict[str, int]:
    """Create tables & indexes if needed and idempotently import orders and tickets CSVs."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                customer_phone TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL,
                courier TEXT NOT NULL DEFAULT '',
                awb TEXT NOT NULL DEFAULT '',
                pincode TEXT NOT NULL,
                items TEXT NOT NULL,
                total INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id TEXT PRIMARY KEY,
                customer_phone TEXT NOT NULL,
                created_at TEXT NOT NULL,
                channel TEXT NOT NULL,
                message TEXT NOT NULL,
                status TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_orders_order_id ON orders(order_id);
            CREATE INDEX IF NOT EXISTS idx_orders_phone ON orders(customer_phone);
            CREATE INDEX IF NOT EXISTS idx_orders_awb ON orders(awb);
            CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders(created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_tickets_phone_status ON tickets(customer_phone, status);
            """
        )

        with open(orders_csv, newline="", encoding="utf-8") as f:
            order_rows = [
                (
                    r["order_id"].strip(),
                    r["customer_phone"].strip(),
                    r["customer_name"].strip(),
                    r["created_at"].strip(),
                    r["status"].strip().lower(),
                    (r.get("courier") or "").strip(),
                    (r.get("awb") or "").strip(),
                    r["pincode"].strip(),
                    r["items"].strip(),
                    int(r["total"]),
                )
                for r in csv.DictReader(f)
            ]

        conn.executemany(
            """
            INSERT OR REPLACE INTO orders
            (order_id, customer_phone, customer_name, created_at, status, courier, awb, pincode, items, total)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            order_rows,
        )

        with open(tickets_csv, newline="", encoding="utf-8") as f:
            ticket_rows = [
                (
                    r["ticket_id"].strip(),
                    r["customer_phone"].strip(),
                    r["created_at"].strip(),
                    r["channel"].strip().lower(),
                    r["message"].strip(),
                    r["status"].strip().lower(),
                )
                for r in csv.DictReader(f)
            ]

        conn.executemany(
            """
            INSERT OR REPLACE INTO tickets
            (ticket_id, customer_phone, created_at, channel, message, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            ticket_rows,
        )

        orders_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        tickets_count = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]

    return {"orders": orders_count, "tickets": tickets_count}


def is_order_delayed(order: dict, reference_date: datetime | None = None) -> bool:
    """Return True if an order is 'shipped' and was created more than 7 days ago."""
    if str(order.get("status", "")).lower() != "shipped":
        return False
    ref = reference_date or datetime.now()
    created_dt = datetime.fromisoformat(order["created_at"])
    return (ref - created_dt) > timedelta(days=DELAY_THRESHOLD_DAYS)


def generate_suggested_reply(order: dict | None, customer_name: str = "Customer") -> str:
    """Generate an editable support reply template based on the latest order's status."""
    if not order:
        return (
            f"Hi {customer_name}, thanks for reaching out to Daily Brew! "
            "Could you please share your order ID so we can check the latest update for you?"
        )

    name = order.get("customer_name") or customer_name
    order_id = order["order_id"]
    status = str(order["status"]).lower()
    courier = order.get("courier") or "our courier partner"
    awb = order.get("awb") or "pending"

    if status == "packed":
        return (
            f"Hi {name}, your Daily Brew order {order_id} is currently packed and "
            "awaiting courier pickup. Once dispatched, we will share your tracking details."
        )
    if status == "shipped":
        return (
            f"Hi {name}, your Daily Brew order {order_id} has been shipped via {courier} "
            f"(AWB: {awb}). Please share if you need help checking the latest courier scan."
        )
    if status == "delivered":
        return (
            f"Hi {name}, our records show your Daily Brew order {order_id} "
            f"(AWB: {awb} via {courier}) has been marked delivered. "
            "If you haven't received the package, please reply here so our team can investigate."
        )
    if status == "returned":
        return (
            f"Hi {name}, your Daily Brew order {order_id} (AWB: {awb}) is marked as returned. "
            "Please confirm whether you would prefer a reshipment or a refund review with our team."
        )

    return (
        f"Hi {name}, we are reviewing your Daily Brew order {order_id} "
        f"(current status: {status}) and will update you shortly."
    )


def _get_open_ticket_counts(conn: sqlite3.Connection) -> dict[str, int]:
    """Return a mapping of customer_phone -> number of open tickets."""
    rows = conn.execute(
        "SELECT customer_phone, COUNT(*) AS cnt FROM tickets WHERE status = 'open' GROUP BY customer_phone"
    ).fetchall()
    return {row["customer_phone"]: int(row["cnt"]) for row in rows}


def search_orders(
    query: str,
    db_path: Path = DEFAULT_DB_PATH,
    reference_date: datetime | None = None,
) -> dict:
    """Search by phone number, order ID, or AWB and return all customer orders newest first."""
    cleaned = (query or "").strip()
    if not cleaned:
        return {
            "query": query,
            "customer_phone": None,
            "customer_name": None,
            "orders": [],
            "open_ticket_count": 0,
            "has_multiple_open_tickets": False,
        }

    upper_q = cleaned.upper()
    with get_connection(db_path) as conn:
        match = conn.execute(
            """
            SELECT customer_phone, customer_name
            FROM orders
            WHERE customer_phone = ?
               OR UPPER(order_id) = ?
               OR (awb != '' AND UPPER(awb) = ?)
            LIMIT 1
            """,
            (cleaned, upper_q, upper_q),
        ).fetchone()

        if match is None:
            return {
                "query": cleaned,
                "customer_phone": None,
                "customer_name": None,
                "orders": [],
                "open_ticket_count": 0,
                "has_multiple_open_tickets": False,
            }

        phone = match["customer_phone"]
        name = match["customer_name"]
        order_rows = conn.execute(
            """
            SELECT * FROM orders
            WHERE customer_phone = ?
            ORDER BY created_at DESC
            """,
            (phone,),
        ).fetchall()

        open_counts = _get_open_ticket_counts(conn)
        open_count = open_counts.get(phone, 0)

    orders = []
    for row in order_rows:
        item = dict(row)
        item["is_delayed"] = is_order_delayed(item, reference_date=reference_date)
        orders.append(item)

    return {
        "query": cleaned,
        "customer_phone": phone,
        "customer_name": name,
        "orders": orders,
        "open_ticket_count": open_count,
        "has_multiple_open_tickets": open_count > 1,
    }


def get_open_tickets_with_context(
    db_path: Path = DEFAULT_DB_PATH,
    reference_date: datetime | None = None,
) -> list[dict]:
    """Return all open tickets with the customer's latest order, flags, and suggested reply."""
    with get_connection(db_path) as conn:
        open_tickets = conn.execute(
            """
            SELECT * FROM tickets
            WHERE status = 'open'
            ORDER BY created_at DESC
            """
        ).fetchall()
        open_counts = _get_open_ticket_counts(conn)

        enriched: list[dict] = []
        for t in open_tickets:
            ticket = dict(t)
            phone = ticket["customer_phone"]
            latest_row = conn.execute(
                """
                SELECT * FROM orders
                WHERE customer_phone = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (phone,),
            ).fetchone()

            latest_order = dict(latest_row) if latest_row else None
            if latest_order is not None:
                latest_order["is_delayed"] = is_order_delayed(
                    latest_order, reference_date=reference_date
                )

            open_count = open_counts.get(phone, 0)
            customer_name = latest_order["customer_name"] if latest_order else "Customer"
            enriched.append({
                "ticket": ticket,
                "customer_name": customer_name,
                "latest_order": latest_order,
                "open_ticket_count": open_count,
                "has_multiple_open_tickets": open_count > 1,
                "is_delayed": latest_order["is_delayed"] if latest_order else False,
                "suggested_reply": generate_suggested_reply(latest_order, customer_name),
            })

    return enriched


def get_dashboard_stats(
    db_path: Path = DEFAULT_DB_PATH,
    reference_date: datetime | None = None,
) -> dict[str, int]:
    """Return summary counts for orders, open tickets, delayed shipments, and repeat-ticket customers."""
    with get_connection(db_path) as conn:
        total_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        shipped_rows = conn.execute(
            "SELECT * FROM orders WHERE status = 'shipped'"
        ).fetchall()
        open_counts = _get_open_ticket_counts(conn)

    delayed_count = sum(
        1 for row in shipped_rows if is_order_delayed(dict(row), reference_date=reference_date)
    )
    multi_ticket_customers = sum(1 for cnt in open_counts.values() if cnt > 1)
    open_tickets_total = sum(open_counts.values())

    return {
        "total_orders": total_orders,
        "open_tickets": open_tickets_total,
        "delayed_shipments": delayed_count,
        "multi_ticket_customers": multi_ticket_customers,
    }
