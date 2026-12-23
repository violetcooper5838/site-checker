from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

import requests
from django.test import SimpleTestCase

from .registration import BOOTSTRAP, expiry_label, lookup_registration, registry_urls


class ExpiryTests(SimpleTestCase):
    def test_calendar_days(self):
        today = date(2028, 2, 29)
        for offset, label in [
            (-2, "2 days ago"), (-1, "1 day ago"), (0, "Today"),
            (1, "1 day left"), (30, "30 days left"),
        ]:
            with self.subTest(offset=offset):
                self.assertEqual(expiry_label(today + timedelta(days=offset), today), label)

    def test_missing_date(self):
        self.assertEqual(expiry_label(None, date(2028, 1, 1)), "")


@patch("checker.registration.fetch_json")
class RegistrationTests(SimpleTestCase):
    def setUp(self):
        registry_urls.cache_clear()
        self.addCleanup(registry_urls.cache_clear)
        self.index = {"services": [[["uk"], ["https://registry.example/"]]]}

    def test_domain_age_and_registrar(self, fetch):
        registered = datetime.now(timezone.utc).date() - timedelta(days=500)
        fetch.side_effect = [self.index, {
            "ldhName": "EXAMPLE.CO.UK",
            "events": [
                {"eventAction": "registration", "eventDate": f"{registered}T00:00:00Z"},
                {"eventAction": "expiration", "eventDate": "2030-07-01T01:00:00+02:00"},
            ],
            "entities": [
                {"roles": ["registrant"], "vcardArray": ["vcard", [["fn", {}, "text", "Private"]]]},
                {"roles": ["registrar"], "vcardArray": ["vcard", [["fn", {}, "text", "Registry Ltd"]]]},
            ],
        }]
        info = lookup_registration("shop.example.co.uk")
        self.assertEqual(fetch.call_args_list[0].args, (BOOTSTRAP,))
        fetch.assert_called_with("https://registry.example/domain/example.co.uk")
        self.assertEqual(info["registrar"], "Registry Ltd")
        self.assertEqual(info["age_days"], 500)
        self.assertEqual(info["expires"].isoformat(), "2030-06-30")

    def test_expiry_report(self, fetch):
        fetch.side_effect = [self.index, {"ldhName": "example.uk", "events": [
            {"eventAction": "expiration", "eventDate": "2030-07-01T01:00:00+02:00"},
        ]}]
        with patch("checker.registration.datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime(2030, 6, 29, 23, 55, tzinfo=timezone.utc)
            info = lookup_registration("example.uk")
        self.assertEqual(info["expiry_label"], "1 day left")

    def test_unknown_suffix(self, fetch):
        self.assertIn("error", lookup_registration("host.invalid"))
        fetch.assert_not_called()

    def test_missing_service(self, fetch):
        fetch.return_value = self.index
        self.assertIn("error", lookup_registration("example.org"))
        fetch.assert_called_once()

    def test_invalid_date(self, fetch):
        fetch.side_effect = [self.index, {"ldhName": "example.uk", "events": [
            {"eventAction": "registration", "eventDate": "unknown"},
        ]}]
        info = lookup_registration("example.uk")
        self.assertIsNone(info["age_days"])
        self.assertIsNone(info["registrar"])

    def test_timeout(self, fetch):
        fetch.side_effect = requests.Timeout()
        self.assertIn("error", lookup_registration("example.uk"))

    def test_wrong_domain(self, fetch):
        fetch.side_effect = [self.index, {"ldhName": "other.uk"}]
        self.assertIn("error", lookup_registration("example.uk"))


@patch("checker.views.lookup_addresses", return_value=[])
@patch("checker.views.lookup_registration")
class RegistrationViewTests(SimpleTestCase):
    def test_new_domain(self, registration, addresses):
        registration.return_value = {"domain": "example.org", "age_days": 0}
        response = self.client.post("/", {"address": "https://shop.example.org/path"})
        self.assertContains(response, "<dd>0</dd>")
        self.assertContains(response, "<code>example.org</code>")

    def test_expiry_display(self, registration, addresses):
        registration.return_value = {"expires": date(2030, 1, 1), "expiry_label": "Today"}
        response = self.client.post("/", {"address": "example.org"})
        self.assertContains(response, "2030-01-01")
        self.assertContains(response, "<small>Today</small>")

    def test_dns_survives_registry_error(self, registration, addresses):
        from .addresses import AddressResult

        registration.return_value = {"error": "Registry unavailable"}
        addresses.return_value = [AddressResult("IPv4", ("192.0.2.1",))]
        response = self.client.post("/", {"address": "example.org"})
        self.assertContains(response, "Registry unavailable")
        self.assertContains(response, "192.0.2.1")
