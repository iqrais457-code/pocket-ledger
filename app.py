#!/usr/bin/env python3
"""Offline PKR money tracker. Run with: python3 app.py"""

from __future__ import annotations

import sqlite3
import tkinter as tk
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tkinter import messagebox, ttk


CATEGORIES = {
    "received": ("Received", "Money received"),
    "spent": ("Spent", "Money spent"),
    "owe": ("Need to return", "I need to return"),
    "owed": ("To be returned", "To be returned to me"),
}
ALL_CATEGORIES = "All sections"


def format_pkr(paisa: int) -> str:
    rupees, fraction = divmod(paisa, 100)
    return f"Rs {rupees:,}.{fraction:02d}"


def parse_amount(value: str) -> int:
    try:
        amount = Decimal(value.strip())
    except InvalidOperation as error:
        raise ValueError("Enter a valid amount in Pakistani rupees.") from error
    if not amount.is_finite() or amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError("Enter no more than two digits after the decimal point.")
    return int(amount * 100)


class LedgerStore:
    """SQLite storage for entries; amounts are stored as integer paisa."""

    def __init__(self, database_path: Path | str | None = None) -> None:
        if database_path is None:
            data_dir = Path.home() / ".pocket-ledger"
            data_dir.mkdir(parents=True, exist_ok=True)
            database_path = data_dir / "ledger.sqlite3"
        self.connection = sqlite3.connect(database_path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY,
                category TEXT NOT NULL CHECK(category IN ('received', 'spent', 'owe', 'owed')),
                name TEXT NOT NULL,
                amount_paisa INTEGER NOT NULL CHECK(amount_paisa > 0),
                entry_date TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT ''
            )
            """
        )
        self.connection.commit()

    def add(
        self, category: str, name: str, amount_paisa: int, entry_date: str, note: str
    ) -> None:
        if category not in CATEGORIES:
            raise ValueError("Choose a valid section.")
        if not name.strip():
            raise ValueError("Enter a name.")
        date.fromisoformat(entry_date)
        with self.connection:
            self.connection.execute(
                """INSERT INTO entries
                   (category, name, amount_paisa, entry_date, note)
                   VALUES (?, ?, ?, ?, ?)""",
                (category, name.strip(), amount_paisa, entry_date, note.strip()),
            )

    def totals(self) -> dict[str, int]:
        totals = {category: 0 for category in CATEGORIES}
        rows = self.connection.execute(
            "SELECT category, SUM(amount_paisa) AS total FROM entries GROUP BY category"
        )
        totals.update({row["category"]: row["total"] for row in rows})
        return totals

    def list_entries(
        self, category: str | None = None, search: str = ""
    ) -> list[sqlite3.Row]:
        conditions: list[str] = []
        values: list[str] = []
        if category:
            conditions.append("category = ?")
            values.append(category)
        if search.strip():
            conditions.append("(name LIKE ? OR note LIKE ?)")
            needle = f"%{search.strip()}%"
            values.extend((needle, needle))
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        return list(
            self.connection.execute(
                f"SELECT * FROM entries {where} ORDER BY entry_date DESC, id DESC",
                values,
            )
        )

    def delete(self, entry_id: int) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM entries WHERE id = ?", (entry_id,))

    def close(self) -> None:
        self.connection.close()


class PocketLedgerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.store = LedgerStore()
        self.root.title("Pocket Ledger — PKR Money Tracker")
        self.root.geometry("1020x740")
        self.root.minsize(760, 600)
        self.root.configure(bg="#f5f7f4")
        self._configure_styles()
        self._build_ui()
        self._refresh()
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background="#f5f7f4")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("TLabel", background="#f5f7f4", foreground="#25322a", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#ffffff", foreground="#25322a", font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background="#f5f7f4", foreground="#748078", font=("Segoe UI", 9))
        style.configure("CardMuted.TLabel", background="#ffffff", foreground="#748078", font=("Segoe UI", 9))
        style.configure("Title.TLabel", background="#f5f7f4", foreground="#25322a", font=("Segoe UI", 23, "bold"))
        style.configure("Total.TLabel", background="#ffffff", foreground="#2d7653", font=("Segoe UI", 16, "bold"))
        style.configure("Treeview", rowheight=32, font=("Segoe UI", 10), background="#ffffff", fieldbackground="#ffffff")
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background="#edf1ec")
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), foreground="#ffffff", background="#2d7653", padding=8)
        style.map("Accent.TButton", background=[("active", "#225d40")])

    def _build_ui(self) -> None:
        page = ttk.Frame(self.root, padding=(24, 20))
        page.pack(fill="both", expand=True)
        page.columnconfigure(0, weight=1)
        page.rowconfigure(4, weight=1)

        header = ttk.Frame(page)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 18))
        ttk.Label(header, text="Pocket Ledger", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Track money received, spent, and owed — all in Pakistani rupees.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        self.total_labels: dict[str, ttk.Label] = {}
        totals_frame = ttk.Frame(page)
        totals_frame.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        for column, (category, (label, _)) in enumerate(CATEGORIES.items()):
            totals_frame.columnconfigure(column, weight=1, uniform="totals")
            card = ttk.Frame(totals_frame, style="Card.TFrame", padding=(14, 12))
            card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 6, 0 if column == 3 else 6))
            ttk.Label(card, text=label, style="CardMuted.TLabel").pack(anchor="w")
            total = ttk.Label(card, text="Rs 0.00", style="Total.TLabel")
            total.pack(anchor="w", pady=(7, 0))
            self.total_labels[category] = total

        form_card = ttk.Frame(page, style="Card.TFrame", padding=16)
        form_card.grid(row=2, column=0, sticky="ew", pady=(0, 14))
        form_card.columnconfigure(1, weight=1)
        form_card.columnconfigure(3, weight=1)
        ttk.Label(form_card, text="Add a new entry", style="Card.TLabel", font=("Segoe UI", 13, "bold")).grid(
            row=0, column=0, columnspan=4, sticky="w", pady=(0, 8)
        )

        self.category_var = tk.StringVar(value="received")
        self.name_var = tk.StringVar()
        self.amount_var = tk.StringVar()
        self.date_var = tk.StringVar(value=date.today().isoformat())
        self.note_var = tk.StringVar()
        self._field(form_card, "Section", ttk.Combobox(
            form_card,
            textvariable=self.category_var,
            values=[CATEGORIES[key][1] for key in CATEGORIES],
            state="readonly",
            width=23,
        ), 1, 0)
        self.category_codes = {CATEGORIES[key][1]: key for key in CATEGORIES}
        self.category_var.set(CATEGORIES["received"][1])
        self._field(form_card, "Name", ttk.Entry(form_card, textvariable=self.name_var), 1, 2)
        self._field(form_card, "Amount (PKR)", ttk.Entry(form_card, textvariable=self.amount_var), 2, 0)
        self._field(form_card, "Date (YYYY-MM-DD)", ttk.Entry(form_card, textvariable=self.date_var), 2, 2)
        self._field(form_card, "Note (optional)", ttk.Entry(form_card, textvariable=self.note_var), 3, 0, colspan=3)
        ttk.Button(form_card, text="Add entry", style="Accent.TButton", command=self._add_entry).grid(
            row=6, column=3, sticky="e", padx=(8, 0), pady=(8, 0)
        )

        toolbar = ttk.Frame(page)
        toolbar.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(toolbar, text="Entries", font=("Segoe UI", 14, "bold")).pack(side="left")
        self.filter_var = tk.StringVar(value=ALL_CATEGORIES)
        filter_box = ttk.Combobox(
            toolbar,
            textvariable=self.filter_var,
            values=[ALL_CATEGORIES, *(label for label, _ in CATEGORIES.values())],
            state="readonly",
            width=20,
        )
        filter_box.pack(side="right", padx=(8, 0))
        filter_box.bind("<<ComboboxSelected>>", lambda _event: self._refresh_entries())
        self.search_var = tk.StringVar()
        search = ttk.Entry(toolbar, textvariable=self.search_var, width=28)
        search.pack(side="right")
        search.bind("<KeyRelease>", lambda _event: self._refresh_entries())
        ttk.Label(toolbar, text="Search name or note:").pack(side="right", padx=(0, 8))

        table_frame = ttk.Frame(page, style="Card.TFrame")
        table_frame.grid(row=4, column=0, sticky="nsew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        columns = ("date", "category", "name", "amount", "note")
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        for column, title, width in (
            ("date", "Date", 110),
            ("category", "Section", 150),
            ("name", "Name", 180),
            ("amount", "Amount (PKR)", 130),
            ("note", "Note", 260),
        ):
            self.table.heading(column, text=title)
            self.table.column(column, width=width, anchor="w")
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        footer = ttk.Frame(page)
        footer.grid(row=5, column=0, sticky="ew", pady=(9, 0))
        ttk.Label(footer, text="Saved locally on this computer.", style="Muted.TLabel").pack(side="left")
        ttk.Button(footer, text="Delete selected", command=self._delete_selected).pack(side="right")

    @staticmethod
    def _field(
        parent: ttk.Frame,
        label: str,
        widget: ttk.Widget,
        row: int,
        column: int,
        colspan: int = 1,
    ) -> None:
        ttk.Label(parent, text=label, style="CardMuted.TLabel").grid(
            row=row * 2 - 1, column=column, sticky="w", padx=(0, 12), pady=(3, 0)
        )
        widget.grid(
            row=row * 2, column=column, columnspan=colspan, sticky="ew", padx=(0, 12), pady=(3, 5)
        )

    def _add_entry(self) -> None:
        try:
            amount_paisa = parse_amount(self.amount_var.get())
            category = self.category_codes[self.category_var.get()]
            self.store.add(
                category,
                self.name_var.get(),
                amount_paisa,
                self.date_var.get().strip(),
                self.note_var.get(),
            )
        except (ValueError, KeyError) as error:
            messagebox.showerror("Check your entry", str(error), parent=self.root)
            return
        self.name_var.set("")
        self.amount_var.set("")
        self.note_var.set("")
        self._refresh()

    def _refresh(self) -> None:
        for category, total in self.store.totals().items():
            self.total_labels[category].configure(text=format_pkr(total))
        self._refresh_entries()

    def _refresh_entries(self) -> None:
        for item in self.table.get_children():
            self.table.delete(item)
        selected_label = self.filter_var.get()
        category = next(
            (key for key, (label, _) in CATEGORIES.items() if label == selected_label),
            None,
        )
        for entry in self.store.list_entries(category, self.search_var.get()):
            self.table.insert(
                "",
                "end",
                iid=str(entry["id"]),
                values=(
                    entry["entry_date"],
                    CATEGORIES[entry["category"]][0],
                    entry["name"],
                    format_pkr(entry["amount_paisa"]),
                    entry["note"],
                ),
            )

    def _delete_selected(self) -> None:
        selected = self.table.selection()
        if not selected:
            messagebox.showinfo("Select an entry", "Choose an entry in the list first.", parent=self.root)
            return
        if messagebox.askyesno("Delete entry", "Delete the selected entry?", parent=self.root):
            self.store.delete(int(selected[0]))
            self._refresh()

    def _close(self) -> None:
        self.store.close()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    PocketLedgerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
