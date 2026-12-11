"""Flask web application for the Daily Brew internal order-tracking support tool."""

import os
from datetime import datetime
from pathlib import Path

from flask import Flask, render_template, request

import database


def create_app(
    db_path: Path | None = None,
    reference_date: datetime | None = None,
) -> Flask:
    """Create and configure the Flask support dashboard application."""
    app = Flask(__name__)
    target_db = db_path or database.DEFAULT_DB_PATH
    database.init_db(db_path=target_db)

    @app.route("/")
    def index():
        ref = reference_date or datetime.now()
        stats = database.get_dashboard_stats(db_path=target_db, reference_date=ref)
        tickets = database.get_open_tickets_with_context(db_path=target_db, reference_date=ref)
        return render_template("index.html", stats=stats, tickets=tickets)

    @app.route("/search")
    def search():
        ref = reference_date or datetime.now()
        query = request.args.get("q", "").strip()
        result = (
            database.search_orders(query, db_path=target_db, reference_date=ref)
            if query
            else None
        )
        return render_template("search.html", query=query, result=result)

    @app.route("/tickets")
    def tickets():
        ref = reference_date or datetime.now()
        open_tickets = database.get_open_tickets_with_context(
            db_path=target_db, reference_date=ref
        )
        return render_template("tickets.html", tickets=open_tickets)

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port, debug=False)
