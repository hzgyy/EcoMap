"""Helpers for rendering the integrated Beyond Hiking landing page."""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path
import re


FRONTEND_DIR = Path(__file__).with_name("frontend")


@lru_cache(maxsize=1)
def landing_page_html() -> str:
    """Return the static landing page with its local assets inlined for Streamlit."""
    page = (FRONTEND_DIR / "index.html").read_text(encoding="utf-8")
    styles = (FRONTEND_DIR / "styles.css").read_text(encoding="utf-8")
    hero_styles = (FRONTEND_DIR / "hero.css").read_text(encoding="utf-8")
    script = (FRONTEND_DIR / "app.js").read_text(encoding="utf-8")
    image = base64.b64encode((FRONTEND_DIR / "images" / "background.png").read_bytes()).decode("ascii")
    hero_styles = hero_styles.replace(
        'url("images/background.png")', f'url("data:image/png;base64,{image}")'
    )

    for slug in ("mount-si", "twin-falls", "rattlesnake", "wallace-falls"):
        artwork = base64.b64encode((FRONTEND_DIR / "images" / f"{slug}.svg").read_bytes()).decode("ascii")
        hero_styles = hero_styles.replace(
            f'url("images/{slug}.svg")', f'url("data:image/svg+xml;base64,{artwork}")'
        )

    page = re.sub(
        r'<link rel="stylesheet" href="styles\.css"\s*/?>',
        f"<style>{styles}</style>",
        page,
    )
    page = re.sub(
        r'<link rel="stylesheet" href="hero\.css"\s*/?>',
        f"<style>{hero_styles}</style>",
        page,
    )
    page = re.sub(
        r'<script src="app\.js" defer></script>',
        f"<script>{script}</script>",
        page,
    )
    return page
