"""Find the visitor's IP address for rate limiting (see docs/security.md, section 4).

Behind Render, a request passes through Cloudflare and Render's load balancer. Each proxy
appends the address it received the request from to ``X-Forwarded-For``. The right-hand end
of the header is therefore written by our own proxies, while anything to the left of the
visitor's address was sent by the visitor and can be faked. So we read the header from the
right, skip our proxies, and use the first address that is not one of them.
"""

from __future__ import annotations

from ipaddress import IPv4Address, IPv6Address, ip_address, ip_network

type IPAddress = IPv4Address | IPv6Address

# Private and internal networks that hosting load balancers use between themselves.
_INTERNAL_NETWORKS = (
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
    "100.64.0.0/10",
    "127.0.0.0/8",
    "169.254.0.0/16",
    "::1/128",
    "fc00::/7",
    "fe80::/10",
)

# Cloudflare's published proxy ranges (https://www.cloudflare.com/ips/, checked 29 Nov 2026).
_CLOUDFLARE_NETWORKS = (
    "173.245.48.0/20",
    "103.21.244.0/22",
    "103.22.200.0/22",
    "103.31.4.0/22",
    "141.101.64.0/18",
    "108.162.192.0/18",
    "190.93.240.0/20",
    "188.114.96.0/20",
    "197.234.240.0/22",
    "198.41.128.0/17",
    "162.158.0.0/15",
    "104.16.0.0/13",
    "104.24.0.0/14",
    "172.64.0.0/13",
    "131.0.72.0/22",
    "2400:cb00::/32",
    "2606:4700::/32",
    "2803:f800::/32",
    "2405:b500::/32",
    "2405:8100::/32",
    "2a06:98c0::/29",
    "2c0f:f248::/32",
)

PROXY_NETWORKS = tuple(ip_network(net) for net in _INTERNAL_NETWORKS + _CLOUDFLARE_NETWORKS)
UNKNOWN_CLIENT = "unknown"


def client_ip(peer: str | None, forwarded_for: str | None, *, trust_proxy: bool) -> str:
    """Return the visitor's IP address.

    Args:
        peer: Address of the direct connection (our last proxy, when behind one).
        forwarded_for: The ``X-Forwarded-For`` header, with repeated headers joined by commas.
        trust_proxy: True only when every request arrives through a proxy that appends to
            ``X-Forwarded-For`` (Render). When False the header is ignored, because a visitor
            could write anything in it.

    Returns:
        The right-most forwarded address that is not one of our proxies. Falls back to
        ``peer`` when the header is missing, malformed or lists only proxies.
    """
    fallback = peer or UNKNOWN_CLIENT
    if not trust_proxy or not forwarded_for:
        return fallback
    for entry in reversed(forwarded_for.split(",")):
        address = _parse(entry)
        if address is None:
            return fallback  # our proxies never write this, so nothing left of it is trusted
        if not _is_proxy(address):
            return str(address)
    return fallback


def _parse(entry: str) -> IPAddress | None:
    """Parse one header entry, allowing ``1.2.3.4:port`` and ``[2001:db8::1]:port``."""
    text = entry.strip()
    if text.startswith("["):
        text = text[1:].split("]", 1)[0]
    elif text.count(":") == 1:
        text = text.split(":", 1)[0]
    try:
        address = ip_address(text)
    except ValueError:
        return None
    if isinstance(address, IPv6Address) and address.ipv4_mapped:
        return address.ipv4_mapped
    return address


def _is_proxy(address: IPAddress) -> bool:
    """True for internal networks and Cloudflare, the hops between the visitor and us."""
    return any(address in network for network in PROXY_NETWORKS)
