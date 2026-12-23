"""Registry metadata for the registrable domain, never the submitted URL."""

from datetime import datetime, timezone
from functools import lru_cache

import requests
import tldextract

extract = tldextract.TLDExtract(cache_dir=None, suffix_list_urls=())
BOOTSTRAP = "https://data.iana.org/rdap/dns.json"


def fetch_json(url):
    response = requests.get(url, timeout=(2, 4), allow_redirects=False)
    if response.status_code != 200:
        raise requests.HTTPError(response=response)
    data = response.json()
    if not isinstance(data, dict):
        raise ValueError("Invalid response")
    return data


@lru_cache(maxsize=1)
def registry_urls():
    services = fetch_json(BOOTSTRAP).get("services")
    if not isinstance(services, list):
        raise ValueError("Missing IANA registry list")
    result = {}
    for zones, urls in services:
        endpoint = next((url for url in urls if url.startswith("https://")), None)
        if endpoint:
            result.update(dict.fromkeys(zones, endpoint.rstrip("/")))
    return result


def event_date(data, action):
    for event in data.get("events") or []:
        if not isinstance(event, dict) or event.get("eventAction") != action:
            continue
        try:
            stamp = datetime.fromisoformat(event.get("eventDate", ""))
            if stamp.tzinfo:
                return stamp.astimezone(timezone.utc).date()
        except (ValueError, TypeError, OverflowError):
            continue
    return None


def registrar_name(data):
    for entity in data.get("entities") or []:
        if not isinstance(entity, dict) or "registrar" not in (entity.get("roles") or []):
            continue
        card = entity.get("vcardArray")
        if not isinstance(card, list) or len(card) != 2 or not isinstance(card[1], list):
            continue
        for field in card[1]:
            if isinstance(field, list) and len(field) == 4 and field[0] == "fn" and isinstance(field[3], str):
                return field[3]
    return None


def expiry_label(expires, today):
    """Describe the reported UTC date without inferring registration status."""
    if expires is None:
        return ""
    days = (expires - today).days
    if days == 0:
        return "Today"
    unit = "day" if abs(days) == 1 else "days"
    if days < 0:
        return f"{-days} {unit} ago"
    return f"{days} {unit} left"


def lookup_registration(host):
    domain = extract(host).top_domain_under_public_suffix
    if not domain:
        return {"error": "Could not identify the registrable domain."}
    result = {"domain": domain}
    try:
        base = registry_urls().get(domain.rsplit(".", 1)[1])
        if not base:
            return {**result, "error": "IANA lists no HTTPS RDAP server for this extension."}
        data = fetch_json(f"{base}/domain/{domain}")
        if str(data.get("ldhName")).lower().rstrip(".") != domain:
            raise ValueError("Unexpected domain")
        created = event_date(data, "registration")
        expires = event_date(data, "expiration")
        today = datetime.now(timezone.utc).date()
        result.update(
            created=created,
            age_days=(today - created).days if created and created <= today else None,
            expires=expires,
            expiry_label=expiry_label(expires, today),
            registrar=registrar_name(data),
        )
    except (requests.RequestException, ValueError, TypeError, AttributeError):
        return {**result, "error": "Could not retrieve registration details from the RDAP registry."}
    return result
