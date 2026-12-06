"""The PIN file: random, six digits, private, and kept between restarts."""
import os
import stat

import pytest

import ws_server


@pytest.fixture
def pin_file(tmp_path, monkeypatch):
    path = tmp_path / ".iphone-trackpad-pin"
    monkeypatch.setattr(ws_server, "PIN_FILE", path)
    return path


def test_new_pin_has_six_digits(pin_file):
    pin = ws_server.load_or_create_pin()
    assert len(pin) == 6 and pin.isdigit()
    assert pin_file.read_text().strip() == pin


@pytest.mark.skipif(os.name == "nt", reason="Windows has no Unix file permissions")
def test_pin_file_is_readable_only_by_its_owner(pin_file):
    ws_server.load_or_create_pin()
    assert stat.S_IMODE(pin_file.stat().st_mode) == 0o600


def test_pin_is_kept_between_restarts(pin_file):
    first = ws_server.load_or_create_pin()
    assert ws_server.load_or_create_pin() == first


def test_new_pin_flag_replaces_the_old_pin(pin_file, monkeypatch):
    pin_file.write_text("000000\n")
    monkeypatch.setattr(ws_server.secrets, "randbelow", lambda _n: 424242)
    assert ws_server.load_or_create_pin(new=True) == "424242"


def test_small_numbers_keep_their_leading_zeros(pin_file, monkeypatch):
    monkeypatch.setattr(ws_server.secrets, "randbelow", lambda _n: 42)
    assert ws_server.load_or_create_pin() == "000042"


@pytest.mark.parametrize("junk", ["abc", "12345", "1234567", ""])
def test_a_broken_pin_file_is_replaced(pin_file, junk):
    pin_file.write_text(junk)
    pin = ws_server.load_or_create_pin()
    assert len(pin) == 6 and pin.isdigit()
