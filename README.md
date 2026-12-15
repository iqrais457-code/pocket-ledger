# Pocket Ledger

Track money received, spent, money you need to return, and money others need to return to you. Entries are recorded by name and each section displays its own total in Pakistani rupees (PKR).

## Python desktop app

The offline desktop app uses Python's built-in Tkinter and SQLite modules; it needs no package installation or internet connection.

```bash
python3 app.py
```

Entries are saved on this computer at `~/.pocket-ledger/ledger.sqlite3`. To back up your ledger, copy that file somewhere safe.

Run the app tests with:

```bash
python3 -m unittest
```

## Browser version

Open `index.html` in a browser to use the static web version. The browser version stores entries in that browser's local storage.
