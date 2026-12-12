# 📚 Library Book Inventory Manager

A simple and efficient Python-based Library Inventory Management System built using Object-Oriented Programming (OOP) principles and JSON for persistent data storage.

## ✨ Features
- **Add Books:** Add new books with unique IDs, titles, and authors.
- **Fast Lookup:** Uses Python dictionaries (HashMap concept) for $O(1)$ fast searching.
- **Search Functionality:** Search books easily by title or author name.
- **Issue & Return:** Track book status (Available / Issued) in real time.
- **JSON Data Persistence:** Automatically saves and reloads book data from `books.json`.
- **Inventory Reports:** Generate quick summary reports showing total, issued, and available books.

## 🛠️ Tech Stack
- **Language:** Python 3
- **Data Format:** JSON
- **IDE:** Visual Studio Code

## 🚀 How to Run
1. Clone or download this project folder.
2. Open VS Code in the project folder directory.
3. Run the following command in the terminal:

```bash
python main.py
```

## 🌐 Web App
Launch the Flask web interface:

```bash
pip install flask
python app.py
```

Open `http://127.0.0.1:5000`.

The web app stores inventory and issue history in `library.db`. Existing `books.json` data is automatically migrated when the database is first created.