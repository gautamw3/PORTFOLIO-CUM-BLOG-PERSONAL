import os
import ipaddress
import logging
from django.conf import settings
from django.contrib.gis.geoip2 import GeoIP2
from user_agents import parse as parse_ua

logger = logging.getLogger("admin_honeypot")


def _load_trusted_proxies() -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
    raw = os.environ.get("TRUSTED_PROXY_CIDRS", "")
    networks = []
    for item in raw.split(","):
        cidr = item.strip()
        if cidr:
            networks.append(ipaddress.ip_network(cidr, strict=False))
    return networks


TRUSTED_PROXIES = _load_trusted_proxies()


def is_trusted_proxy(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str)
        return any(addr in net for net in TRUSTED_PROXIES)
    except ValueError:
        return False


def get_client_ip(request) -> tuple[str | None, str]:
    remote_addr = request.META.get("REMOTE_ADDR", "")
    xff = request.META.get("HTTP_X_FORWARDED_FOR", "")

    if xff and is_trusted_proxy(remote_addr):
        # First public/non-proxy hop from the right, or leftmost client IP set by trusted edge
        hops = [h.strip() for h in xff.split(",") if h.strip()]
        client_ip = hops[0] if hops else remote_addr
    else:
        client_ip = remote_addr

    try:
        ipaddress.ip_address(client_ip)
        return client_ip, xff
    except ValueError:
        return None, xff


def extract_request_telemetry(request) -> dict:
    ip_address, forwarded_for = get_client_ip(request)
    ua_raw = request.META.get("HTTP_USER_AGENT", "")
    ua = parse_ua(ua_raw)

    geo_data = {"country": "", "city": "", "asn": "", "isp_org": ""}
    if ip_address and getattr(settings, "GEOIP_PATH", None):
        try:
            g = GeoIP2()
            city_info = g.city(ip_address)
            geo_data["country"] = city_info.get("country_name") or ""
            geo_data["city"] = city_info.get("city") or ""
        except Exception:
            pass
        try:
            g = GeoIP2()
            asn_info = g.asn(ip_address)
            geo_data["asn"] = str(asn_info.get("autonomous_system_number") or "")
            geo_data["isp_org"] = asn_info.get("autonomous_system_organization") or ""
        except Exception:
            pass

    interesting_headers = {
        k: v
        for k, v in request.headers.items()
        if k.lower()
        in {
            "host",
            "origin",
            "referer",
            "accept-language",
            "accept-encoding",
            "sec-ch-ua",
            "sec-ch-ua-platform",
            "sec-ch-ua-mobile",
            "cf-connecting-ip",
            "cf-ipcountry",
            "x-real-ip",
            "x-forwarded-for",
        }
    }

    return {
        "ip_address": ip_address,
        "forwarded_for": forwarded_for,
        "method": request.method,
        "path": request.get_full_path(),
        "attempted_username": (
            request.POST.get("username", "")[:255] if request.method == "POST" else ""
        ),
        "user_agent_raw": ua_raw,
        "browser": f"{ua.browser.family} {ua.browser.version_string}".strip(),
        "os": f"{ua.os.family} {ua.os.version_string}".strip(),
        "device": ua.device.family or "",
        "is_bot": ua.is_bot,
        "accept_language": request.headers.get("Accept-Language", "")[:255],
        "referer": request.headers.get("Referer", ""),
        "headers_snapshot": interesting_headers,
        **geo_data,
    }
