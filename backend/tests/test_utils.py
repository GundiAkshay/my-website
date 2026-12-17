"""Tests for URL normalisation and lab display-address mapping."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from backend import services
from backend.models import Site
from backend.utils import normalize_url


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("example.com", "https://example.com/"),
        ("https://example.com", "https://example.com/"),
        ("http://example.com:8080/path?q=1", "http://example.com:8080/path?q=1"),
        ("HTTPS://Example.COM/Path", "https://example.com/Path"),
    ],
)
def test_normalize_url(raw: str, expected: str) -> None:
    assert normalize_url(raw) == expected


@pytest.mark.parametrize(
    "raw",
    ["", "ftp://example.com", "https://user:pass@example.com", "https://example.com:99999"],
)
def test_normalize_url_rejects_unsafe_input(raw: str) -> None:
    with pytest.raises(ValueError):
        normalize_url(raw)


def make_site(url: str) -> Site:
    return Site(
        id=1,
        user_id=1,
        url=url,
        label="",
        hostname="host",
        port=443,
        scheme="https",
        is_local=False,
        ownership_token="ws-verify-test",
        verified=True,
    )


def test_display_url_is_identity_for_regular_targets() -> None:
    site = make_site("https://example.com/")
    assert services.display_url_for(site) == "https://example.com/"


def test_display_url_swaps_the_docker_internal_lab_hostname(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_settings = SimpleNamespace(
        lab_bad_https_url="https://bad-nginx",
        lab_bad_https_public_url="https://localhost:8081",
        lab_bad_http_url="http://bad-nginx",
        lab_bad_http_public_url="http://localhost:8080",
        lab_good_https_url="https://good-nginx",
        lab_good_https_public_url="https://localhost:8082",
    )
    monkeypatch.setattr(services, "settings", fake_settings)

    site = make_site("https://bad-nginx/")
    site.hostname = "bad-nginx"
    assert services.display_url_for(site) == "https://localhost:8081"

    other = make_site("https://example.org/")
    other.hostname = "example.org"
    assert services.display_url_for(other) == "https://example.org/"


def test_lab_targets_expose_three_fixtures() -> None:
    targets = services.lab_targets()
    assert [target["role"] for target in targets] == [
        "insecure nginx",
        "plaintext listener",
        "hardened nginx",
    ]
    assert all(target["url"] and target["public_url"] for target in targets)
