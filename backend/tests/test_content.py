"""Site copy ("whole data") validation and persistence."""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import content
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
    defaults = content.default_content()
    assert set(defaults) == set(content.FIELDS)
    assert len(defaults) > 100
    assert defaults["dashboard_heading"] == "Posture overview"
    for key, field in content.FIELDS.items():
        assert field.label, key
        assert field.limit > 0, key
        assert len(field.default) <= field.limit, key


def test_labels_are_unique():
    labels = [field.label for field in content.FIELDS.values()]
    assert len(labels) == len(set(labels))


def test_get_content_falls_back_to_defaults(db):
    assert content.get_content(db) == content.default_content()


def test_update_content_persists_and_trims(db):
    values = content.update_content(
        db,
        {"dashboard_heading": "  Estate overview  ", "login_login_title": " Enter "},
    )
    assert values["dashboard_heading"] == "Estate overview"
    assert values["login_login_title"] == "Enter"
    stored = content.get_content(db)
    assert stored["dashboard_heading"] == "Estate overview"
    # Untouched keys keep their defaults.
    assert stored["not_found_title"] == content.FIELDS["not_found_title"].default


def test_empty_value_is_allowed_and_hides_the_copy(db):
    values = content.update_content(db, {"login_login_alt_note": "   "})
    assert values["login_login_alt_note"] == ""
    assert content.get_content(db)["login_login_alt_note"] == ""


def test_unknown_keys_are_ignored_and_not_stored(db):
    values = content.update_content(db, {"not_a_real_key": "ignored", "dashboard_eyebrow": "Portfolio"})
    assert "not_a_real_key" not in values
    row = db.get(AppSetting, content.CONTENT_KEY)
    assert "not_a_real_key" not in row.value


def test_over_long_value_is_rejected_with_readable_message(db):
    limit = content.FIELDS["login_login_title"].limit
    with pytest.raises(ValueError) as excinfo:
        content.update_content(db, {"login_login_title": "x" * (limit + 1)})
    assert str(excinfo.value) == f"Sign-in title must be {limit} characters or fewer"
    # Nothing was written by the rejected update.
    assert content.get_content(db)["login_login_title"] == content.FIELDS["login_login_title"].default


def test_multiline_values_keep_line_breaks(db):
    source = "Line one\nLine two\nLine three"
    values = content.update_content(db, {"lab_compose_code": source})
    assert values["lab_compose_code"] == source


def test_corrupt_stored_json_falls_back_to_defaults(db):
    db.add(AppSetting(key=content.CONTENT_KEY, value="{not json"))
    db.commit()
    assert content.get_content(db) == content.default_content()
    # A subsequent update repairs the row.
    values = content.update_content(db, {"dashboard_heading": "Estate overview"})
    assert values["dashboard_heading"] == "Estate overview"
