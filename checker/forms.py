from urllib.parse import urlsplit

import idna
from django import forms


class AddressInput(forms.TextInput):
    def format_value(self, value):
        # Keep simple typos editable, but never redisplay a URL with private parts.
        if value and any(char in value for char in "/@?#:\\"):
            return None
        return super().format_value(value)


class DomainForm(forms.Form):
    address = forms.CharField(
        label="Домен или ссылка",
        max_length=2048,
        widget=AddressInput(attrs={
            "placeholder": "example.org",
            "autocapitalize": "none",
            "spellcheck": "false",
        }),
    )

    def clean_address(self):
        value = self.cleaned_data["address"]
        invalid = forms.ValidationError("Введите домен или ссылку HTTP(S), например example.org.")
        if any(c.isspace() for c in value) or "\\" in value:
            raise invalid
        if not value.lower().startswith(("http://", "https://", "//")):
            value = "//" + value
        try:
            url = urlsplit(value)
            if not url.hostname or url.username is not None or url.netloc.endswith(":"):
                raise invalid
            if url.port == 0:
                raise invalid
            host = idna.encode(url.hostname, uts46=True, std3_rules=True).decode("ascii")
        except (ValueError, idna.IDNAError) as exc:
            raise invalid from exc

        host = host.removesuffix(".")
        # A domain needs a suffix. Numeric endings include literal IPv4 addresses.
        if "." not in host or host.rsplit(".", 1)[1].isdigit():
            raise invalid
        return host
