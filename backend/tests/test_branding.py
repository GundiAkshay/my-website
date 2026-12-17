"""Branding validation and persistence."""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import branding
from backend.database import Base
from backend.models import AppSetting  # noqa: F401  (registers the mapper)


@pytest.fixture()
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine)()
    try:
        yield session
    finally:
        session.close()


def test_defaults_cover_every_field():
    defaults = branding.default_branding()
    assert set(defaults) == set(branding.FIELDS)
    assert defaults["app_name"]
    assert defaults["report_title"]


def test_get_branding_falls_back_to_defaults(db):
    values = branding.get_branding(db)
    assert values == branding.default_branding()


def test_update_branding_persists_and_trims(db):
    values = branding.update_branding(
        db, {"app_name": "  Acme Sentinel  ", "tagline": "Posture, proven"}
    )
    assert values["app_name"] == "Acme Sentinel"
    assert values["tagline"] == "Posture, proven"
    assert branding.get_branding(db)["app_name"] == "Acme Sentinel"


def test_required_field_cannot_be_blank(db):
    with pytest.raises(ValueError):
        branding.update_branding(db, {"app_name": "   "})


def test_over_long_value_is_rejected(db):
    with pytest.raises(ValueError):
        branding.update_branding(db, {"tagline": "x" * 200})


def test_unknown_keys_are_ignored(db):
    values = branding.update_branding(db, {"unknown": "ignored"})
    assert "unknown" not in values


def test_appearance_defaults_exist():
    defaults = branding.default_branding()
    assert defaults["hero_heading"] == "Measure the posture.\nProve the fix."
    assert defaults["color_accent"] == "#000000"
    assert defaults["color_background"] == "#ffffff"
    assert defaults["login_background_url"] == ""
    assert defaults["app_background_url"] == ""


def test_heading_can_be_edited_but_not_blanked(db):
    values = branding.update_branding(
        db, {"hero_heading": "  Audit first.\nFix fast.  ", "hero_subheading": "One pass."}
    )
    assert values["hero_heading"] == "Audit first.\nFix fast."
    assert values["hero_subheading"] == "One pass."
    with pytest.raises(ValueError):
        branding.update_branding(db, {"hero_heading": "   "})
    with pytest.raises(ValueError):
        branding.update_branding(db, {"hero_subheading": "x" * 500})


def test_colour_values_are_normalised(db):
    values = branding.update_branding(
        db, {"color_accent": " #1A2B3C ", "color_background": "#abc"}
    )
    assert values["color_accent"] == "#1a2b3c"
    assert values["color_background"] == "#aabbcc"


@pytest.mark.parametrize(
    "bad", ["", "red", "#12345", "#1234567", "rgb(0,0,0)", "#12 456"]
)
def test_invalid_colour_is_rejected(db, bad):
    with pytest.raises(ValueError):
        branding.update_branding(db, {"color_accent": bad})


def test_background_images_accept_urls_and_data_urls(db):
    url = "https://cdn.example.com/hero.jpg?w=1600"
    data = "data:image/jpeg;base64," + "A" * 64
    values = branding.update_branding(
        db, {"login_background_url": url, "app_background_url": data}
    )
    assert values["login_background_url"] == url
    assert values["app_background_url"] == data
    # An empty value clears the photo again.
    cleared = branding.update_branding(db, {"login_background_url": ""})
    assert cleared["login_background_url"] == ""


@pytest.mark.parametrize(
    "bad",
    [
        "javascript:alert(1)",
        "data:text/html;base64,AAAA",
        "data:image/svg+xml;base64,AAAA",
        'https://x.test/a.jpg" onload="x',
        "https://x.test/a.jpg) ; background:red",
        "ftp://x.test/a.png",
        "/relative/path.jpg",
    ],
)
def test_background_images_reject_unsafe_values(db, bad):
    with pytest.raises(ValueError):
        branding.update_branding(db, {"login_background_url": bad})


def test_background_images_reject_oversized_data(db):
    oversize = "data:image/png;base64," + "A" * branding.IMAGE_MAX_LENGTH
    with pytest.raises(ValueError):
        branding.update_branding(db, {"app_background_url": oversize})


def test_heading_colour_is_optional_and_normalised(db):
    assert branding.default_branding()["color_heading"] == ""
    values = branding.update_branding(db, {"color_heading": " #1A2B3C "})
    assert values["color_heading"] == "#1a2b3c"
    shorter = branding.update_branding(db, {"color_heading": "#abc"})
    assert shorter["color_heading"] == "#aabbcc"
    # An empty value restores automatic heading colouring.
    cleared = branding.update_branding(db, {"color_heading": "  "})
    assert cleared["color_heading"] == ""


@pytest.mark.parametrize("bad", ["red", "#12345", "#1234567", "rgb(0,0,0)"])
def test_invalid_heading_colour_is_rejected(db, bad):
    with pytest.raises(ValueError):
        branding.update_branding(db, {"color_heading": bad})
