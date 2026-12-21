"""Retrieve source text from approved science domains with safe redirect handling."""
import ipaddress
import socket
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

import requests

ALLOWED = (
    "nasa.gov", "openstax.org", "physicsclassroom.com",
    "hyperphysics.phy-astr.gsu.edu", "britannica.com", "nist.gov",
    "cern.ch", "aps.org", "aip.org", "noaa.gov", "nature.com",
    "scientificamerican.com", "libretexts.org", "uzh.ch",
    "pressbooks.bccampus.ca",
)
REDIRECT_CODES = {301, 302, 303, 307, 308}


class Extractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "nav", "footer", "header", "noscript"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav", "footer", "header", "noscript") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.parts.append(data.strip())


def trusted(host):
    host = (host or "").lower().rstrip(".")
    return any(host == domain or host.endswith("." + domain) for domain in ALLOWED) or host.endswith(".edu")


def _validate_public_https(url):
    parsed = urlparse(url)
    if parsed.scheme != "https" or not trusted(parsed.hostname):
        raise ValueError("URL/redirect is not HTTPS on an approved science or education domain")
    if parsed.username or parsed.password:
        raise ValueError("Credentials in source URLs are not allowed")
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(parsed.hostname, parsed.port or 443, type=socket.SOCK_STREAM)}
    except OSError as exc:
        raise ValueError("Source host DNS lookup failed: " + str(exc)) from exc
    if not addresses or any(not ipaddress.ip_address(address).is_global for address in addresses):
        raise ValueError("Non-public source address rejected")
    return parsed


def _get_checked(url, max_redirects=4):
    current = url
    for hop in range(max_redirects + 1):
        _validate_public_https(current)
        response = requests.get(
            current,
            timeout=(8, 18),
            allow_redirects=False,
            headers={"User-Agent": "PhysicsShortsStudio/1.1"},
        )
        if response.status_code not in REDIRECT_CODES:
            response.raise_for_status()
            return response, current
        location = response.headers.get("Location")
        response.close()
        if not location:
            raise ValueError("Source redirect did not include a Location header")
        if hop == max_redirects:
            raise ValueError("Source exceeded the safe redirect limit")
        current = urljoin(current, location)
    raise ValueError("Source redirect handling failed")


def retrieve_sources(urls, limit=5):
    found = []
    errors = []
    domains = set()
    for url in (urls or [])[:limit]:
        try:
            response, final_url = _get_checked(str(url))
            if "text/html" not in response.headers.get("content-type", "").lower():
                raise ValueError("Source is not HTML")
            extractor = Extractor()
            extractor.feed(response.text[:1_000_000])
            body = " ".join(extractor.parts)
            host = urlparse(final_url).hostname or ""
            if len(body) < 500:
                raise ValueError("Insufficient readable source text")
            if host in domains:
                continue
            domains.add(host)
            found.append({"url": final_url, "domain": host, "excerpt": body[:7000]})
        except Exception as exc:
            errors.append({"url": str(url), "error": str(exc)[:250]})
    if len(found) < 2:
        raise RuntimeError(
            "Source gate failed: fewer than two independently retrieved approved sources. "
            + str(errors[:5])
        )
    return {"sources": found, "errors": errors}
