"""Protect application source from a misconfigured destructive clean target."""
import pytest
from common.service_build import ROOT, target_for


def test_external_build_directory_is_service_specific(tmp_path,monkeypatch):
    monkeypatch.setenv('BUILD_OUTPUT_ROOT',str(tmp_path))
    assert target_for('assets',ROOT/'part1/assets')==tmp_path/'assets'


def test_build_directory_cannot_replace_service_source(monkeypatch):
    monkeypatch.setenv('BUILD_OUTPUT_ROOT',str(ROOT/'part1'))
    with pytest.raises(ValueError,match='outside the source checkout'):
        target_for('assets',ROOT/'part1/assets')


def test_build_directory_cannot_be_an_ancestor_of_checkout(monkeypatch):
    monkeypatch.setenv('BUILD_OUTPUT_ROOT',str(ROOT.parent))
    with pytest.raises(ValueError):
        target_for(ROOT.name,ROOT/'part1/assets')
