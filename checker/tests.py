from types import SimpleNamespace
from unittest.mock import patch

import dns.exception
import dns.resolver
from django.test import Client, SimpleTestCase
from django.urls import reverse

from .addresses import lookup_addresses
from .forms import DomainForm


class DomainFormTests(SimpleTestCase):
    def test_normalization(self):
        for value, expected in (
            ("  Example.ORG. ", "example.org"),
            ("HTTPS://www.Example.org:443/path?q=1#about", "www.example.org"),
            ("shop.example.org:8080/catalog", "shop.example.org"),
            ("пример.рф", "xn--e1afmkfd.xn--p1ai"),
            ("faß.de", "xn--fa-hia.de"),
        ):
            with self.subTest(value=value):
                form = DomainForm({"address": value})
                self.assertTrue(form.is_valid(), form.errors)
                self.assertEqual(form.cleaned_data["address"], expected)

    def test_invalid_addresses(self):
        for value in (
            "", "localhost", "one..org", "bad name.org", "-invalid.org",
            "127.0.0.1", "https://[::1]/", "https://[invalid", "ftp://example.org",
            "https://user:password@example.org/", "example.org:65536", "example.org:",
            "a" * 64 + ".org", "example.org\\@other.org",
        ):
            with self.subTest(value=value):
                self.assertFalse(DomainForm({"address": value}).is_valid())


class HomeTests(SimpleTestCase):
    def test_home(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Domain lookup")
        self.assertNotContains(response, "Host and IP addresses")

    @patch("checker.addresses.dns.resolver.resolve")
    @patch("checker.views.lookup_registration", return_value={})
    def test_idn_result(self, registration, resolve):
        resolve.side_effect = [
            [SimpleNamespace(address="192.0.2.1")],
            [SimpleNamespace(address="2001:db8::1")],
        ]
        response = self.client.post(reverse("home"), {"address": "https://Пример.РФ/path?key=query-marker-456"})
        registration.assert_called_once_with("xn--e1afmkfd.xn--p1ai")
        self.assertContains(response, "пример.рф")
        self.assertContains(response, "xn--e1afmkfd.xn--p1ai")
        self.assertNotContains(response, "query-marker-456")

        self.assertContains(response, "192.0.2.1")
        self.assertContains(response, "2001:db8::1")
        self.assertEqual(len(resolve.call_args_list), 2)
        for call, kind in zip(resolve.call_args_list, ("A", "AAAA")):
            self.assertEqual(call.args, ("xn--e1afmkfd.xn--p1ai", kind))
            self.assertFalse(call.kwargs["search"])

    @patch("checker.views.lookup_addresses")
    def test_error(self, lookup):
        response = self.client.post(reverse("home"), {"address": "no-domain"})
        lookup.assert_not_called()
        self.assertContains(response, "Enter a domain")
        self.assertContains(response, 'value="no-domain"')
        self.assertNotContains(response, "Host and IP addresses")

    @patch("checker.views.lookup_addresses")
    def test_rejected_links_do_not_echo_private_data(self, lookup):
        for value in (
            "https://user:private-marker@example.org/",
            "https://bad..example.org/path?key=private-marker",
            "https://broken:bad/path#private-marker",
        ):
            with self.subTest(value=value):
                response = self.client.post(reverse("home"), {"address": value})
                self.assertContains(response, "Enter a domain")
                self.assertNotContains(response, "private-marker")
        lookup.assert_not_called()

    def test_required_field_is_in_english(self):
        response = self.client.post(reverse("home"), {"address": ""})
        self.assertContains(response, 'lang="en"')
        self.assertContains(response, "This field is required.")

    def test_post_requires_csrf_token(self):
        response = Client(enforce_csrf_checks=True).post(reverse("home"), {"address": "example.org"})
        self.assertEqual(response.status_code, 403)


@patch("checker.addresses.dns.resolver.resolve")
class AddressTests(SimpleTestCase):
    def test_multiple_addresses_and_missing_ipv6(self, resolve):
        resolve.side_effect = [
            [SimpleNamespace(address=f"192.0.2.{n}") for n in (2, 1, 2)],
            dns.resolver.NoAnswer(),
        ]
        ipv4, ipv6 = lookup_addresses("example.org")
        self.assertEqual(ipv4.addresses, ("192.0.2.1", "192.0.2.2"))
        self.assertEqual(ipv6.message, "No record")

    def test_addresses_sorted_numerically(self, resolve):
        resolve.side_effect = [
            [SimpleNamespace(address=f"192.0.2.{n}") for n in (10, 2)],
            [SimpleNamespace(address=f"2001:db8::{n}") for n in (10, 2)],
        ]
        ipv4, ipv6 = lookup_addresses("example.org")
        self.assertEqual(ipv4.addresses, ("192.0.2.2", "192.0.2.10"))
        self.assertEqual(ipv6.addresses, ("2001:db8::2", "2001:db8::10"))

    def test_missing_name_stops_lookup(self, resolve):
        resolve.side_effect = dns.resolver.NXDOMAIN()
        result = lookup_addresses("example.invalid")
        self.assertEqual(result[0].message, "Name not found in DNS")
        resolve.assert_called_once()

    def test_timeout_keeps_other_result(self, resolve):
        resolve.side_effect = [dns.exception.Timeout(), [SimpleNamespace(address="2001:db8::1")]]
        ipv4, ipv6 = lookup_addresses("example.org")
        self.assertEqual(ipv4.message, "DNS request timed out")
        self.assertEqual(ipv6.addresses, ("2001:db8::1",))

    def test_resolver_failure(self, resolve):
        resolve.side_effect = dns.resolver.NoNameservers()
        result = lookup_addresses("example.org")
        self.assertEqual([r.message for r in result], ["DNS lookup failed"] * 2)
