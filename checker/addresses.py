"""Look up address records for one validated ASCII domain."""

from dataclasses import dataclass
from ipaddress import ip_address

import dns.exception
import dns.resolver


@dataclass(frozen=True)
class AddressResult:
    label: str
    addresses: tuple[str, ...] = ()
    message: str = ""


def lookup_addresses(host: str) -> list[AddressResult]:
    results = []
    for label, record_type in (("IPv4", "A"), ("IPv6", "AAAA")):
        try:
            answer = dns.resolver.resolve(host, record_type, lifetime=2.0, search=False)
        except dns.resolver.NXDOMAIN:
            results.append(AddressResult(label, message="Имя не найдено в DNS"))
            break
        except dns.resolver.NoAnswer:
            results.append(AddressResult(label, message="Записи нет"))
        except dns.exception.Timeout:
            results.append(AddressResult(label, message="Время ожидания истекло"))
        except (dns.exception.DNSException, OSError):
            results.append(AddressResult(label, message="Ошибка запроса DNS"))
        else:
            addresses = tuple(sorted({record.address for record in answer}, key=ip_address))
            results.append(AddressResult(label, addresses))
    return results
