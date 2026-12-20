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
        self.assertEqual(rows[0]["country"], "United States")
        self.assertIsNone(rows[1]["country"])
        self.assertEqual(open_db.call_count, 2)
        self.assertEqual([c.args for c in reader.get.call_args_list], [("8.8.8.8",)] * 2)

    @patch("checker.geo.maxminddb.open_database", side_effect=FileNotFoundError)
    def test_missing_database_preserves_dns(self, open_db):
        rows = describe_addresses([
            AddressResult("IPv4", message="No record"),
            AddressResult("IPv6", ("2606:4700:4700::1111",)),
        ])
        self.assertEqual(rows[0]["message"], "No record")
        self.assertEqual(rows[1]["ip"], "2606:4700:4700::1111")
        self.assertIsNone(rows[1]["country"])

    @patch("checker.geo.maxminddb.open_database")
    @patch("checker.views.lookup_registration", return_value={})
    def test_operator_available_without_country(self, registration, open_db):
        database = open_db.return_value
        database.__enter__.return_value.get.return_value = {
            "autonomous_system_number": 64500,
            "autonomous_system_organization": "Example Network",
        }
        open_db.side_effect = [FileNotFoundError(), database]
        with patch("checker.views.lookup_addresses", return_value=[
            AddressResult("IPv4", ("8.8.8.8",))
        ]):
            response = self.client.post("/", {"address": "example.org"})
        self.assertContains(response, "Country unknown")
        self.assertContains(response, "Example Network · AS64500")
