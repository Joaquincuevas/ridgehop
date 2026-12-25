"""Offline tests for Open Graph social cards and site SEO metadata."""

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_social_cards  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def test_render_card_writes_1200x630_png(tmp_path: Path):
    out = tmp_path / "card.png"
    build_social_cards.render_card("Will it reach? Santiago", "Margin -20.1 dB over 12.1 km.", out)
    data = out.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    w, h = struct.unpack(">II", data[16:24])
    assert (w, h) == (1200, 630)


def test_card_prints_the_address_of_the_site(tmp_path: Path, monkeypatch):
    drawn: list[str] = []
    monkeypatch.setattr(build_social_cards, "_draw_text", lambda _img, text, *_: drawn.append(text))
    build_social_cards.render_card("Title", "Subtitle", tmp_path / "card.png")
    assert drawn[-1] == "ridgehop.org"


def test_build_social_cards_for_markdown_tree(tmp_path: Path):
    (tmp_path / "posts").mkdir(parents=True)
    (tmp_path / "index.md").write_text("---\ntitle: Home\ndescription: Desc\n---\n# Home\n", encoding="utf-8")
    (tmp_path / "posts/demo.md").write_text("# Demo Post\nBody\n", encoding="utf-8")
    assert build_social_cards.build_social_cards(tmp_path) == 2
    assert (tmp_path / "assets/og/index.png").exists()
    assert (tmp_path / "assets/og/posts-demo.png").exists()


def test_sitemap_lists_the_web_map():
    sitemap = (ROOT / "docs/site/overrides/sitemap.xml").read_text(encoding="utf-8")
    assert "{{ config.site_url|e }}playground/" in sitemap


def test_robots_and_og_override_present():
    robots = (ROOT / "docs/site/robots.txt").read_text(encoding="utf-8")
    assert "Sitemap: https://ridgehop.org/sitemap.xml" in robots
    override = (ROOT / "docs/site/overrides/main.html").read_text(encoding="utf-8")
    for tag in ("og:title", "og:description", "og:image", "twitter:card"):
        assert tag in override
