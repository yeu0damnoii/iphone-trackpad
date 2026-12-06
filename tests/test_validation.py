"""Input validation: the server must never trust numbers or names sent over the network."""
import math

import pytest

import ws_server


def test_read_delta_accepts_normal_numbers():
    assert ws_server.read_delta({"dx": 3.5, "dy": -1}) == (3.5, -1)


@pytest.mark.parametrize("bad", [True, False, "3", None, [1], math.nan, math.inf, -math.inf,
                                 ws_server.MAX_DELTA + 1, -(ws_server.MAX_DELTA + 1)])
def test_read_delta_rejects_bad_values(bad):
    # bool counts as int in Python and json.loads accepts NaN/Infinity, so both need a check
    assert ws_server.read_delta({"dx": bad, "dy": 0}) is None
    assert ws_server.read_delta({"dx": 0, "dy": bad}) is None


def test_read_delta_rejects_missing_fields():
    assert ws_server.read_delta({"dx": 1}) is None
    assert ws_server.read_delta({}) is None


def test_read_mods_keeps_only_strings():
    assert ws_server.read_mods({"mods": ["meta", 3, None, "shift"]}) == ["meta", "shift"]


@pytest.mark.parametrize("bad", ["meta", 7, None, {"meta": True}])
def test_read_mods_rejects_anything_but_a_list(bad):
    assert ws_server.read_mods({"mods": bad}) == []


def test_read_mods_defaults_to_no_modifiers():
    assert ws_server.read_mods({}) == []
