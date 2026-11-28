"""Visitor IP for rate limiting: entries a visitor adds to X-Forwarded-For must not count."""

import pytest

from app.security.client_ip import UNKNOWN_CLIENT, client_ip

PEER = "10.1.2.3"  # Render's load balancer, as the app sees it
VISITOR = "198.51.100.7"


@pytest.mark.parametrize(
    ("forwarded_for", "expected"),
    [
        (VISITOR, VISITOR),
        # Anything left of the visitor was written by the visitor, so it is ignored.
        (f"203.0.113.9, {VISITOR}", VISITOR),
        (f"192.0.2.1, 203.0.113.9, {VISITOR}", VISITOR),
        # Our own hops on the right (Cloudflare, internal network) are skipped.
        (f"203.0.113.9, {VISITOR}, 172.70.1.1, 10.0.0.5", VISITOR),
        ("2001:db8::1, 2606:4700::1", "2001:db8::1"),
        # Formats some proxies write.
        (f"{VISITOR}:51234", VISITOR),
        ("[2001:db8::1]:443", "2001:db8::1"),
        (f"::ffff:{VISITOR}", VISITOR),
        # Nothing usable: fall back to the direct connection.
        (f"{VISITOR}, unknown", PEER),
        ("10.0.0.1, 172.70.1.1", PEER),
        ("", PEER),
    ],
)
def test_visitor_is_first_address_from_the_right_that_is_not_a_proxy(
    forwarded_for: str, expected: str
) -> None:
    assert client_ip(PEER, forwarded_for, trust_proxy=True) == expected


def test_header_ignored_unless_proxy_is_trusted() -> None:
    assert client_ip(PEER, f"203.0.113.9, {VISITOR}", trust_proxy=False) == PEER


def test_missing_peer_is_unknown() -> None:
    assert client_ip(None, None, trust_proxy=True) == UNKNOWN_CLIENT
