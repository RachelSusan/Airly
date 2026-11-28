"""Static accessibility and CSP checks on the frontend shell (see docs/accessibility.md)."""

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import STATIC_DIR, create_app

INDEX = STATIC_DIR / "index.html"
CSS_DIR = STATIC_DIR / "css"
WHITE = (255.0, 255.0, 255.0)
AA_NORMAL_TEXT = 4.5

RGB = tuple[float, float, float]
RGBA = tuple[float, float, float, float]


class _Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, dict(attrs)))


@pytest.fixture(scope="module")
def tags() -> list[tuple[str, dict[str, str | None]]]:
    parser = _Collector()
    parser.feed(INDEX.read_text(encoding="utf-8"))
    return parser.tags


def test_html_has_language(tags) -> None:
    html = next(attrs for tag, attrs in tags if tag == "html")
    assert html.get("lang") == "en"


def test_landmarks_and_skip_link(tags) -> None:
    names = {tag for tag, _ in tags}
    assert {"header", "nav", "main", "footer"} <= names
    assert any(tag == "a" and attrs.get("class") == "skip-link" for tag, attrs in tags)


def test_every_input_has_a_label(tags) -> None:
    label_targets = {attrs.get("for") for tag, attrs in tags if tag == "label"}
    for tag, attrs in tags:
        if tag in {"input", "select", "textarea"}:
            assert attrs.get("id") in label_targets or attrs.get("aria-label"), attrs


def test_decorative_svgs_are_hidden(tags) -> None:
    for tag, attrs in tags:
        if tag == "svg":
            assert attrs.get("aria-hidden") == "true"


def test_no_inline_scripts_or_styles() -> None:
    parser = _Collector()
    parser.feed(INDEX.read_text(encoding="utf-8"))
    for tag, attrs in parser.tags:
        assert "style" not in attrs
        assert not any(name.startswith("on") for name in attrs)
        if tag == "script":
            assert attrs.get("src"), "inline <script> would be blocked by the CSP"


def test_frontend_never_uses_inner_html() -> None:
    for path in Path(STATIC_DIR, "js").rglob("*.js"):
        assert "innerHTML" not in path.read_text(encoding="utf-8"), path


def _declaration(css: str, selector: str, prop: str) -> str:
    """Value of ``prop`` in the first rule written exactly as ``selector {``."""
    block = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert block, selector
    value = re.search(rf"(?:^|;)\s*{re.escape(prop)}\s*:\s*([^;]+)", block.group(1))
    assert value, (selector, prop)
    return value.group(1).strip()


def _color(value: str) -> RGBA:
    """Parse ``#rrggbb`` or ``rgb(r g b / alpha)``."""
    if value.startswith("#"):
        red, green, blue = (float(int(value[i : i + 2], 16)) for i in (1, 3, 5))
        return (red, green, blue, 1.0)
    match = re.fullmatch(r"rgb\((\d+) (\d+) (\d+)(?: / ([\d.]+))?\)", value)
    assert match, value
    red, green, blue, alpha = match.groups()
    return (float(red), float(green), float(blue), float(alpha or 1))


def _over(color: RGBA, backdrop: RGB) -> RGB:
    """Paint a see-through colour over a solid one."""
    *rgb, alpha = color
    red, green, blue = (c * alpha + b * (1 - alpha) for c, b in zip(rgb, backdrop, strict=True))
    return (red, green, blue)


def _contrast(first: RGB, second: RGB) -> float:
    """WCAG contrast ratio."""

    def luminance(rgb: RGB) -> float:
        srgb = [c / 255 for c in rgb]
        lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_nav_links_stay_readable_over_a_white_page() -> None:
    """The floating nav is see-through. White page content behind it is the worst case."""
    tokens = (CSS_DIR / "tokens.css").read_text(encoding="utf-8")
    components = (CSS_DIR / "components.css").read_text(encoding="utf-8")
    pill = _over(_color(_declaration(tokens, ":root", "--glass")), WHITE)
    hovered = _over(_color(_declaration(components, ".tabs__link:hover", "background")), pill)
    for selector, backdrop in ((".tabs__link", pill), (".tabs__link:hover", hovered)):
        text = _over(_color(_declaration(components, selector, "color")), backdrop)
        assert _contrast(text, backdrop) >= AA_NORMAL_TEXT, selector


def test_index_served_with_csp() -> None:
    with TestClient(create_app(Settings(gemini_api_key=None))) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert "Content-Security-Policy" in response.headers
