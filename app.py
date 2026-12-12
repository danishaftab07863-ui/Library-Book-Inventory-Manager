import json
import os
import sqlite3
from datetime import datetime

from flask import Flask, flash, g, redirect, render_template, request, url_for


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATABASE = os.path.join(BASE_DIR, "library.db")
DEFAULT_JSON = os.path.join(BASE_DIR, "books.json")


def create_app(database=DEFAULT_DATABASE):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "development-only-change-me")
    app.config["DATABASE"] = database

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_error=None):
        connection = g.pop("db", None)
        if connection is not None:
            connection.close()

    def initialize_database():
        os.makedirs(os.path.dirname(app.config["DATABASE"]) or ".", exist_ok=True)
        with get_db() as db:
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS books (
                    book_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    is_issued INTEGER NOT NULL DEFAULT 0,
                    issued_to TEXT,
                    issued_at TEXT,
                    due_at TEXT
                );

                CREATE TABLE IF NOT EXISTS issue_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id TEXT NOT NULL,
                    issued_to TEXT,
                    issued_at TEXT NOT NULL,
                    due_at TEXT,
                    returned_at TEXT,
                    FOREIGN KEY (book_id) REFERENCES books(book_id)
                );
                """
            )

            count = db.execute("SELECT COUNT(*) AS count FROM books").fetchone()["count"]
            if (
                os.path.abspath(app.config["DATABASE"]) == os.path.abspath(DEFAULT_DATABASE)
                and count == 0
                and os.path.exists(DEFAULT_JSON)
            ):
                try:
                    with open(DEFAULT_JSON, "r", encoding="utf-8") as source:
                        old_books = json.load(source)
                    for book_id, data in old_books.items():
                        db.execute(
                            """
                            INSERT OR IGNORE INTO books
                            (book_id, title, author, is_issued)
                            VALUES (?, ?, ?, ?)
                            """,
                            (
                                str(book_id),
                                data["title"].strip(),
                                data["author"].strip(),
                                1 if data.get("is_issued", False) else 0,
                            ),
                        )
                except (OSError, json.JSONDecodeError, KeyError, TypeError):
                    pass

    with app.app_context():
        initialize_database()

    @app.route("/", methods=["GET"])
    def index():
        query = request.args.get("q", "").strip()
        status = request.args.get("status", "all")

        sql = "SELECT * FROM books WHERE 1 = 1"
        params = []
        if query:
            sql += " AND (LOWER(title) LIKE LOWER(?) OR LOWER(author) LIKE LOWER(?) OR LOWER(book_id) LIKE LOWER(?))"
            search = f"%{query}%"
            params.extend([search, search, search])
        if status == "available":
            sql += " AND is_issued = 0"
        elif status == "issued":
            sql += " AND is_issued = 1"
        sql += " ORDER BY title COLLATE NOCASE"

        with get_db() as db:
            books = db.execute(sql, params).fetchall()
            report = db.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN is_issued = 1 THEN 1 ELSE 0 END) AS issued,
                    SUM(CASE WHEN is_issued = 0 THEN 1 ELSE 0 END) AS available
                FROM books
                """
            ).fetchone()

        return render_template(
            "index.html",
            books=books,
            report=report,
            query=query,
            status=status,
        )

    @app.post("/books")
    def add_book():
        book_id = request.form.get("book_id", "").strip()
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()

        if not book_id or not title or not author:
            flash("Book ID, title, and author are required.", "error")
            return redirect(url_for("index"))

        try:
            with get_db() as db:
                db.execute(
                    "INSERT INTO books (book_id, title, author) VALUES (?, ?, ?)",
                    (book_id, title, author),
                )
            flash(f"Book '{title}' added successfully.", "success")
        except sqlite3.IntegrityError:
            flash(f"A book with ID {book_id} already exists.", "error")
        return redirect(url_for("index"))

    @app.post("/books/<book_id>/issue")
    def issue_book(book_id):
        issued_to = request.form.get("issued_to", "").strip()
        due_at = request.form.get("due_at", "").strip()

        if not issued_to:
            flash("Member name is required to issue a book.", "error")
            return redirect(url_for("index"))

        with get_db() as db:
            book = db.execute(
                "SELECT book_id, title, is_issued FROM books WHERE book_id = ?",
                (book_id,),
            ).fetchone()
            if book is None:
                flash("Book ID not found.", "error")
            elif book["is_issued"]:
                flash(f"Book '{book['title']}' is already issued.", "error")
            else:
                issued_at = datetime.now().isoformat(timespec="minutes")
                db.execute(
                    """
                    UPDATE books
                    SET is_issued = 1, issued_to = ?, issued_at = ?, due_at = ?
                    WHERE book_id = ?
                    """,
                    (issued_to, issued_at, due_at or None, book_id),
                )
                db.execute(
                    """
                    INSERT INTO issue_history
                    (book_id, issued_to, issued_at, due_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (book_id, issued_to, issued_at, due_at or None),
                )
                flash(f"Book '{book['title']}' issued successfully.", "success")
        return redirect(url_for("index"))

    @app.post("/books/<book_id>/return")
    def return_book(book_id):
        with get_db() as db:
            book = db.execute(
                "SELECT book_id, title, is_issued FROM books WHERE book_id = ?",
                (book_id,),
            ).fetchone()
            if book is None:
                flash("Book ID not found.", "error")
            elif not book["is_issued"]:
                flash(f"Book '{book['title']}' was not issued.", "error")
            else:
                returned_at = datetime.now().isoformat(timespec="minutes")
                db.execute(
                    """
                    UPDATE books
                    SET is_issued = 0, issued_to = NULL, issued_at = NULL, due_at = NULL
                    WHERE book_id = ?
                    """,
                    (book_id,),
                )
                db.execute(
                    """
                    UPDATE issue_history
                    SET returned_at = ?
                    WHERE id = (
                        SELECT id
                        FROM issue_history
                        WHERE book_id = ? AND returned_at IS NULL
                        ORDER BY id DESC
                        LIMIT 1
                    )
                    """,
                    (returned_at, book_id),
                )
                flash(f"Book '{book['title']}' returned successfully.", "success")
        return redirect(url_for("index"))

    @app.route("/history")
    def history():
        with get_db() as db:
            records = db.execute(
                """
                SELECT h.*, b.title, b.author
                FROM issue_history h
                JOIN books b ON b.book_id = h.book_id
                ORDER BY h.id DESC
                """
            ).fetchall()
        return render_template("history.html", records=records)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
