from django.test import Client, SimpleTestCase
from django.urls import reverse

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
        self.assertContains(response, "Проверка домена")
        self.assertNotContains(response, "Формат корректен")

    def test_idn_result(self):
        response = self.client.post(reverse("home"), {"address": "https://Пример.РФ/path?key=query-marker-456"})
        self.assertContains(response, "пример.рф")
        self.assertContains(response, "xn--e1afmkfd.xn--p1ai")
        self.assertNotContains(response, "query-marker-456")

    def test_error(self):
        response = self.client.post(reverse("home"), {"address": "no-domain"})
        self.assertContains(response, "Введите домен")
        self.assertNotContains(response, "Формат корректен")

    def test_post_requires_csrf_token(self):
        response = Client(enforce_csrf_checks=True).post(reverse("home"), {"address": "example.org"})
        self.assertEqual(response.status_code, 403)
