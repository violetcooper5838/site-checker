from unittest.mock import patch

from django.test import SimpleTestCase

from .addresses import AddressResult
from .geo import describe_addresses


class GeoTests(SimpleTestCase):
    @patch("checker.geo.maxminddb.open_database")
    def test_local_country(self, open_db):
        reader = open_db.return_value.__enter__.return_value
        reader.get.return_value = {"country": {"names": {"ru": "США", "en": "United States"}}}
        rows = describe_addresses([AddressResult("IPv4", ("8.8.8.8", "10.0.0.1"))])
        self.assertEqual(rows[0]["country"], "США")
        self.assertIsNone(rows[1]["country"])
        reader.get.assert_called_once_with("8.8.8.8")

    @patch("checker.geo.maxminddb.open_database", side_effect=FileNotFoundError)
    def test_missing_database_preserves_dns(self, open_db):
        rows = describe_addresses([
            AddressResult("IPv4", message="Записи нет"),
            AddressResult("IPv6", ("2606:4700:4700::1111",)),
        ])
        self.assertEqual(rows[0]["message"], "Записи нет")
        self.assertEqual(rows[1]["ip"], "2606:4700:4700::1111")
        self.assertIsNone(rows[1]["country"])
