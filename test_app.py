import os
import sqlite3
import tempfile
import unittest
import gc

from app import create_app


class LibraryWebTests(unittest.TestCase):
    def setUp(self):
        handle, self.database = tempfile.mkstemp(suffix=".db")
        os.close(handle)
        os.unlink(self.database)
        self.app = create_app(self.database)
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()

    def tearDown(self):
        gc.collect()
        if os.path.exists(self.database):
            os.unlink(self.database)

    def add_book(self, book_id="101", title="Python Basics", author="Guido"):
        return self.client.post(
            "/books",
            data={"book_id": book_id, "title": title, "author": author},
            follow_redirects=True,
        )

    def test_add_and_reject_duplicate_book(self):
        first = self.add_book()
        duplicate = self.add_book()
        self.assertIn(b"added successfully", first.data)
        self.assertIn(b"already exists", duplicate.data)

        db = sqlite3.connect(self.database)
        try:
            count = db.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        finally:
            db.close()
        self.assertEqual(count, 1)

    def test_issue_and_return_updates_status_and_history(self):
        self.add_book()
        issued = self.client.post(
            "/books/101/issue",
            data={"issued_to": "Ayesha", "due_at": "2026-12-31"},
            follow_redirects=True,
        )
        self.assertIn(b"Issued", issued.data)

        returned = self.client.post("/books/101/return", follow_redirects=True)
        self.assertIn(b"returned successfully", returned.data)

        db = sqlite3.connect(self.database)
        try:
            book = db.execute(
                "SELECT is_issued, issued_to FROM books WHERE book_id = '101'"
            ).fetchone()
            history = db.execute(
                "SELECT issued_to, returned_at FROM issue_history"
            ).fetchone()
        finally:
            db.close()
        self.assertEqual(book, (0, None))
        self.assertEqual(history[0], "Ayesha")
        self.assertIsNotNone(history[1])

    def test_issue_requires_member_name(self):
        self.add_book()
        response = self.client.post(
            "/books/101/issue",
            data={"issued_to": "", "due_at": ""},
            follow_redirects=True,
        )
        self.assertIn(b"Member name is required", response.data)

    def test_search_and_status_filter(self):
        self.add_book()
        response = self.client.get("/?q=python&status=available")
        self.assertIn(b"Python Basics", response.data)


if __name__ == "__main__":
    unittest.main()
