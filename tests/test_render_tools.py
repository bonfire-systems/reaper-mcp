from pathlib import Path
from unittest.mock import MagicMock

import pytest

from reaper_mcp import render_tools

DEFAULT = 41824
AUTO_CLOSE = 42230


class FakeMCP:
    """Collects the functions registered with @mcp.tool()."""

    def __init__(self):
        self.tools = {}

    def tool(self):
        def decorator(fn):
            self.tools[fn.__name__] = fn
            return fn
        return decorator


@pytest.fixture
def rpr(monkeypatch):
    """Mock RPR; the render command writes the file named in RENDER_FILE."""
    mock = MagicMock()
    state = {}

    def set_string(proj, key, value, is_set):
        state[key] = value

    def run_command(cmd, flag):
        Path(state["RENDER_FILE"]).write_bytes(b"RIFF")

    mock.GetSetProjectInfo_String.side_effect = set_string
    mock.Main_OnCommand.side_effect = run_command
    monkeypatch.setattr(render_tools, "RPR", mock)
    return mock


@pytest.fixture
def project(monkeypatch):
    proj = MagicMock()
    tracks = [MagicMock(), MagicMock()]
    tracks[0].name = "Kick"
    tracks[1].name = "Bass"
    proj.n_tracks = len(tracks)
    proj.tracks = tracks
    monkeypatch.setattr(render_tools, "get_project", lambda: proj)
    return proj


@pytest.fixture
def tools():
    mcp = FakeMCP()
    render_tools.register_tools(mcp)
    return mcp.tools


def commands(rpr):
    return [c.args[0] for c in rpr.Main_OnCommand.call_args_list]


def test_render_command_helper():
    assert render_tools._render_command() == DEFAULT
    assert render_tools._render_command(False) == DEFAULT
    assert render_tools._render_command(True) == AUTO_CLOSE


@pytest.mark.parametrize("kwargs, expected", [
    ({}, DEFAULT),
    ({"auto_close_dialog": False}, DEFAULT),
    ({"auto_close_dialog": True}, AUTO_CLOSE),
])
def test_render_project(rpr, tools, tmp_path, kwargs, expected):
    result = tools["render_project"](str(tmp_path / "mix.wav"), **kwargs)
    assert result["success"] is True
    assert commands(rpr) == [expected]


@pytest.mark.parametrize("kwargs, expected", [
    ({}, DEFAULT),
    ({"auto_close_dialog": False}, DEFAULT),
    ({"auto_close_dialog": True}, AUTO_CLOSE),
])
def test_render_time_selection(rpr, project, tools, tmp_path, kwargs, expected):
    result = tools["render_time_selection"](str(tmp_path / "part.wav"), 1.0, 5.0, **kwargs)
    assert result["success"] is True
    assert project.time_selection == (1.0, 5.0)
    assert commands(rpr) == [expected]


@pytest.mark.parametrize("kwargs, expected", [
    ({}, DEFAULT),
    ({"auto_close_dialog": False}, DEFAULT),
    ({"auto_close_dialog": True}, AUTO_CLOSE),
])
def test_render_stems(rpr, project, tools, tmp_path, kwargs, expected):
    result = tools["render_stems"](str(tmp_path / "stems"), **kwargs)
    assert result["success"] is True
    assert [s["track_name"] for s in result["stems"]] == ["Kick", "Bass"]
    assert commands(rpr) == [expected, expected]


@pytest.mark.parametrize("kwargs, expected", [
    ({}, DEFAULT),
    ({"auto_close_dialog": True}, AUTO_CLOSE),
])
def test_render_to_temp_file(rpr, kwargs, expected):
    path = render_tools.render_to_temp_file(**kwargs)
    try:
        assert path.endswith(".wav")
        assert commands(rpr) == [expected]
    finally:
        Path(path).unlink(missing_ok=True)
