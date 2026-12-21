from __future__ import annotations

import pathlib
import struct
import warnings

import construct as c
import pytest

import pyflp
from pyflp._events import EventTree
from pyflp.channel import ChannelID, ChannelType, Instrument
from pyflp.plugin import PluginID, VST3State, VSTPlugin, VSTPluginEvent
from pyflp.project import FileFormat, ProjectID

from .conftest import get_model


def _framed(event_id: int, payload: bytes) -> bytes:
    return bytes((event_id,)) + c.VarInt.build(len(payload)) + payload


def _write_project(
    path: pathlib.Path,
    version: int,
    *events: bytes,
    channel_type: ChannelType = ChannelType.Sampler,
) -> bytes:
    channel = bytes((ChannelID.New, 1, 0, ChannelID.Type, channel_type))
    channel += bytes((ChannelID.GroupNum,)) + b"\xff\xff\xff\xff"
    data = _framed(ProjectID.FLVersion, f"{version}.0.0.1\0".encode("ascii"))
    data += channel + b"".join(events)
    contents = (
        pyflp.FLP_HEADER.pack(b"FLhd", 6, FileFormat.Project, 1, 96)
        + b"FLdt"
        + len(data).to_bytes(4, "little")
        + data
    )
    path.write_bytes(contents)
    return contents


def _get_plugin(name: str) -> VSTPlugin:
    return get_model(f"plugins/{name}", VSTPlugin, PluginID.Data, PluginID.Wrapper)


def _vst_record(record_id: int, data: bytes) -> bytes:
    return struct.pack("<IQ", record_id, len(data)) + data


def _write_vst_project(path: pathlib.Path, version: int, data: bytes) -> bytes:
    return _write_project(
        path,
        version,
        _framed(PluginID.InternalName, "Fruity Wrapper\0".encode("utf-16-le")),
        _framed(PluginID.Data, data),
        channel_type=ChannelType.Instrument,
    )


def test_vst3_state_from_loopcloud_preset():
    wrapper = _get_plugin("fruity-wrapper.fst")
    raw_state = wrapper.state
    assert wrapper.name == "Loopcloud"
    assert len(raw_state) == 370
    assert wrapper.vst3_state == VST3State(raw_state[92:], None)
    assert wrapper.state == raw_state


def test_vst3_state_none_for_vst2():
    plugin = _get_plugin("xfer-djmfilter.fst")
    assert len(plugin.state) == 66
    assert plugin.vst3_state is None


@pytest.mark.parametrize("controller", [b"editor state", b""])
def test_vst3_marker_12_round_trip(tmp_path: pathlib.Path, controller: bytes):
    path = tmp_path / "vst3.flp"
    state = struct.pack("<I", 1) + b"".join(
        _vst_record(record_id, data)
        for record_id, data in [(1, b"unknown"), (3, b"patch"), (999, b"opaque"), (4, controller)]
    )
    wrapper = (
        struct.pack("<I", 12)
        + _vst_record(52, bytes(range(16)))
        + _vst_record(999, b"unknown wrapper field")
        + _vst_record(53, state)
    )
    original = _write_vst_project(path, 26, wrapper)

    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        project = pyflp.parse(path)
    channel = next(iter(project.channels))
    assert isinstance(channel, Instrument)
    plugin = channel.plugin
    assert isinstance(plugin, VSTPlugin)
    assert plugin.state == state
    assert plugin.vst3_state == VST3State(b"patch", controller)
    pyflp.save(project, path)
    assert path.read_bytes() == original


@pytest.mark.parametrize(
    "records",
    [
        _vst_record(4, b"controller"),
        _vst_record(3, b"") + _vst_record(3, b"duplicate component"),
        _vst_record(3, b"patch") + _vst_record(4, b"") + _vst_record(4, b"duplicate"),
        _vst_record(3, b"patch") + _vst_record(4, b"truncated")[:-1],
        _vst_record(3, b"patch") + b"\x04",
    ],
)
def test_malformed_nested_vst3_state_remains_raw(tmp_path: pathlib.Path, records: bytes):
    path = tmp_path / "invalid-state.flp"
    state = struct.pack("<I", 1) + records
    wrapper = struct.pack("<I", 12) + _vst_record(52, bytes(16)) + _vst_record(53, state)
    original = _write_vst_project(path, 26, wrapper)
    project = pyflp.parse(path)
    channel = next(iter(project.channels))
    assert isinstance(channel, Instrument)
    plugin = channel.plugin
    assert isinstance(plugin, VSTPlugin)
    assert plugin.vst3_state is None
    assert plugin.state == state
    pyflp.save(project, path)
    assert path.read_bytes() == original


@pytest.mark.parametrize("marker", [6, 8, 9, 10, 11, 12])
def test_known_vst_markers_do_not_warn(tmp_path: pathlib.Path, marker: int):
    path = tmp_path / f"marker-{marker}.flp"
    wrapper = struct.pack("<I", marker) + _vst_record(54, b"Test")
    original = _write_vst_project(path, 26, wrapper)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        project = pyflp.parse(path)
    assert not [w for w in caught if "Unknown marker" in str(w.message)]
    pyflp.save(project, path)
    assert path.read_bytes() == original


def test_unknown_vst_marker_checks_all_four_bytes(tmp_path: pathlib.Path):
    path = tmp_path / "unknown-marker.flp"
    wrapper = struct.pack("<I", 0x10C) + _vst_record(54, b"Test")
    original = _write_vst_project(path, 26, wrapper)
    with pytest.warns(RuntimeWarning, match="Unknown marker 268"):
        project = pyflp.parse(path)
    pyflp.save(project, path)
    assert path.read_bytes() == original


def test_empty_vst_payload_does_not_raise_index_error():
    with pytest.raises((c.ConstructError, struct.error)):
        VSTPluginEvent(PluginID.Data, bytearray())


def test_vst3_state_controller_defaults_to_none():
    assert VST3State(b"component") == VST3State(b"component", None)


def test_vst3_state_without_data_event_returns_none():
    assert VSTPlugin(EventTree()).vst3_state is None


def test_truncated_vst_wrapper_raises_construct_error():
    wrapper = struct.pack("<I", 12) + _vst_record(54, b"Test") + _vst_record(53, b"state")[:-1]
    with pytest.raises((c.ConstructError, struct.error)):
        VSTPluginEvent(PluginID.Data, bytearray(wrapper))


@pytest.mark.parametrize(
    "fields",
    [
        [_vst_record(53, struct.pack("<I", 1) + _vst_record(3, b"patch"))],
        [_vst_record(52, bytes(15)), _vst_record(53, struct.pack("<I", 1) + _vst_record(3, b"p"))],
        [
            _vst_record(52, bytes(16)),
            _vst_record(52, bytes(16)),
            _vst_record(53, struct.pack("<I", 1) + _vst_record(3, b"p")),
        ],
        [_vst_record(52, bytes(16))],
        [
            _vst_record(52, bytes(16)),
            _vst_record(53, struct.pack("<I", 1) + _vst_record(3, b"p")),
            _vst_record(53, struct.pack("<I", 1) + _vst_record(3, b"q")),
        ],
        [
            _vst_record(51, b"VST3"),
            _vst_record(52, bytes(16)),
            _vst_record(53, struct.pack("<I", 1) + _vst_record(3, b"patch")),
        ],
    ],
)
def test_vst3_state_rejection_branches(tmp_path: pathlib.Path, fields: list[bytes]):
    path = tmp_path / "rejected-state.flp"
    wrapper = struct.pack("<I", 12) + b"".join(fields)
    original = _write_vst_project(path, 26, wrapper)
    project = pyflp.parse(path)
    plugin = next(iter(project.channels)).plugin
    assert isinstance(plugin, VSTPlugin)
    assert plugin.vst3_state is None
    pyflp.save(project, path)
    assert path.read_bytes() == original


@pytest.mark.parametrize(
    "state", [b"", b"\x01\x02\x03", b"\x02\x00\x00\x00" + _vst_record(3, b"p")]
)
def test_vst3_state_requires_magic(tmp_path: pathlib.Path, state: bytes):
    path = tmp_path / "bad-magic.flp"
    wrapper = struct.pack("<I", 12) + _vst_record(52, bytes(16)) + _vst_record(53, state)
    original = _write_vst_project(path, 26, wrapper)
    project = pyflp.parse(path)
    plugin = next(iter(project.channels)).plugin
    assert isinstance(plugin, VSTPlugin)
    assert plugin.vst3_state is None
    assert plugin.state == state
    pyflp.save(project, path)
    assert path.read_bytes() == original


def test_vst3_state_unknown_marker_returns_none(tmp_path: pathlib.Path):
    path = tmp_path / "marker-7.flp"
    state = struct.pack("<I", 1) + _vst_record(3, b"patch")
    wrapper = struct.pack("<I", 7) + _vst_record(52, bytes(16)) + _vst_record(53, state)
    original = _write_vst_project(path, 26, wrapper)
    with pytest.warns(RuntimeWarning, match="Unknown marker 7"):
        project = pyflp.parse(path)
    plugin = next(iter(project.channels)).plugin
    assert isinstance(plugin, VSTPlugin)
    assert plugin.vst3_state is None
    assert plugin.state == state
    pyflp.save(project, path)
    assert path.read_bytes() == original
