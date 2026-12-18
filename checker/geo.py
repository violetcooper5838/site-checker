"""Read IP metadata locally, opening each database once per report."""

from ipaddress import ip_address
from pathlib import Path

import maxminddb

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def read_records(filename, addresses):
    if not addresses:
        return {}
    try:
        with maxminddb.open_database(str(DATA_DIR / filename)) as db:
            return {ip: db.get(ip) or {} for ip in addresses}
    except (OSError, maxminddb.InvalidDatabaseError):
        return {}


def describe_addresses(records):
    public = set()
    for record in records:
        for ip in record.addresses:
            address = ip_address(ip)
            if address.is_global and not address.is_multicast:
                public.add(ip)

    countries = read_records("country.mmdb", public)
    networks = read_records("asn.mmdb", public)
    rows = []
    for record in records:
        if record.message:
            rows.append({"label": record.label, "message": record.message})
        for ip in record.addresses:
            country = countries.get(ip, {}).get("country", {})
            network = networks.get(ip, {})
            names = country.get("names", {})
            rows.append({
                "label": record.label,
                "ip": ip,
                "asn": network.get("autonomous_system_number"),
                "operator": network.get("autonomous_system_organization"),
                "country": names.get("ru") or names.get("en") or country.get("iso_code"),
            })
    return rows
