import tempfile
import unittest
from pathlib import Path

from app import LedgerStore, format_pkr, parse_amount


class AmountTests(unittest.TestCase):
    def test_pkr_amounts_use_paisa_without_float_rounding(self):
        self.assertEqual(parse_amount("1250.75"), 125075)
        self.assertEqual(format_pkr(125075), "Rs 1,250.75")

    def test_rejects_invalid_or_over_precision_amounts(self):
        for value in ("0", "-1", "abc", "1.999"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_amount(value)


class LedgerStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = LedgerStore(Path(self.temp_dir.name) / "test.sqlite3")

    def tearDown(self):
        self.store.close()
        self.temp_dir.cleanup()

    def test_totals_filter_search_and_delete(self):
        self.store.add("received", "Employer", 250000, "2026-12-15", "Salary")
        self.store.add("owe", "Sara", 50000, "2026-12-14", "Lunch")
        self.assertEqual(self.store.totals(), {
            "received": 250000, "spent": 0, "owe": 50000, "owed": 0
        })
        self.assertEqual(len(self.store.list_entries(search="salary")), 1)
        sara = self.store.list_entries(category="owe")[0]
        self.store.delete(sara["id"])
        self.assertEqual(self.store.totals()["owe"], 0)


if __name__ == "__main__":
    unittest.main()
