from __future__ import annotations

import pathlib
import struct

import construct as c
import pytest

import pyflp
from pyflp._events import PLAYLIST_FLAGS_ID, EventEnum, U32Event, UnknownDataEvent
from pyflp.arrangement import ArrangementID, ArrangementsID, PlaylistEvent, TrackID
from pyflp.channel import ChannelID, ChannelType, DisplayGroupID
from pyflp.plugin import PluginID
from pyflp.project import FileFormat, ProjectID


def _framed(event_id: int, payload: bytes) -> bytes:
    return bytes((event_id,)) + c.VarInt.build(len(payload)) + payload


def _write_project(
    path: pathlib.Path,
    version: int,
    *events: bytes,
    channel_type: ChannelType = ChannelType.Sampler,
) -> bytes:
    channel = bytes((ChannelID.New, 1, 0, ChannelID.Type, channel_type))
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


def test_track_height_round_trip(tmp_path: pathlib.Path):
    path = tmp_path / "track-height.flp"
    payload = bytes(13) + c.Float32l.build(0.9921875) + bytes(53)
    original = _write_project(
        path,
        26,
        bytes((ArrangementID.New, 0, 0)),
        _framed(TrackID.Data, payload),
        bytes((ArrangementsID.Current, 0, 0)),
    )

    project = pyflp.parse(path)
    track = next(next(iter(project.arrangements)).tracks)
    assert track.height == "99%"
    pyflp.save(project, path)
    assert path.read_bytes() == original

    track.height = "125%"
    pyflp.save(project, path)
    saved_track = next(next(iter(pyflp.parse(path).arrangements)).tracks)
    assert saved_track.height == "125%"


@pytest.mark.parametrize("index,name", [(None, None), (-1, None), (100, None), (0, "Named")])
def test_channel_group(tmp_path: pathlib.Path, index: int | None, name: str | None):
    path = tmp_path / "groups.flp"
    group = _framed(DisplayGroupID.Name, "Named\0".encode("utf-16-le"))
    if index is not None:
        group += bytes((ChannelID.GroupNum,)) + index.to_bytes(4, "little", signed=True)
    _write_project(path, 26, group)

    channels = pyflp.parse(path).channels
    assert channels[:][0].group.name == name


def test_orphan_utf16_surrogate_round_trip(tmp_path: pathlib.Path):
    path = tmp_path / "surrogate.flp"
    payload = b"\x3d\xd8A\x00\x00\x00"  # lone high surrogate + 'A'
    original = _write_project(path, 26, _framed(ProjectID.Title, payload))

    project = pyflp.parse(path)
    assert project.title == "\ud83dA"
    pyflp.save(project, path)
    assert path.read_bytes() == original


def test_odd_length_utf16_remains_raw(tmp_path: pathlib.Path):
    path = tmp_path / "odd-text.flp"
    payload = b"\x3d\xd8A"
    original = _write_project(path, 26, _framed(ProjectID.Title, payload))

    project = pyflp.parse(path)
    assert isinstance(project.events.first(ProjectID.Title), UnknownDataEvent)
    pyflp.save(project, path)
    assert path.read_bytes() == original


def test_undecodable_plugin_name_is_preserved(tmp_path: pathlib.Path, monkeypatch):
    path = tmp_path / "opaque.flp"
    raw_name = b"\xff"  # Not a valid UTF-16LE string.
    original = _write_project(
        path,
        26,
        _framed(PluginID.InternalName, "Fruity Balance\0".encode("utf-16-le")),
        _framed(PluginID.InternalName, raw_name),
        _framed(PluginID.Data, b"\x01\x02"),
    )

    def unexpected_lookup(name):
        pytest.fail(f"Unexpected plugin lookup for {name!r}")

    monkeypatch.setattr(pyflp, "get_event_by_internal_name", unexpected_lookup)
    project = pyflp.parse(path)
    assert [event.value for event in project.events.get(PluginID.InternalName)] == [
        "Fruity Balance",
        raw_name,
    ]
    assert isinstance(project.events.first(PluginID.Data), UnknownDataEvent)
    pyflp.save(project, path)
    assert path.read_bytes() == original


def _flags_event(flags: int) -> bytes:
    return bytes((PLAYLIST_FLAGS_ID,)) + flags.to_bytes(4, "little")


def _playlist_record(rec_size: int, position: int = 0) -> bytes:
    core = struct.pack(
        "<IHHIHH2sH4sff",
        position,
        20480,
        20481,
        384,
        499,
        0,
        b"\x78\x00",
        0x40,
        b"\x40\x64\x80\x80",
        -1.0,
        -1.0,
    )
    return core + bytes(rec_size - len(core))


@pytest.mark.parametrize("version,flags,rec_size", [(21, 0, 60), (25, 0x2, 80), (26, 0xA, 88)])
def test_playlist_record_sizes_from_version_and_flags(
    tmp_path: pathlib.Path, version: int, flags: int, rec_size: int
):
    path = tmp_path / f"playlist-{rec_size}.flp"
    payload = _playlist_record(rec_size, 0) + _playlist_record(rec_size, 384)
    original = _write_project(
        path,
        version,
        _flags_event(flags),
        _framed(ArrangementID.Playlist, payload),
    )

    project = pyflp.parse(path)
    event = project.events.first(ArrangementID.Playlist)
    assert isinstance(event, PlaylistEvent)
    assert len(event) == 2
    pyflp.save(project, path)
    assert path.read_bytes() == original


@pytest.mark.parametrize("version,flags,rec_size", [(21, 0, 60), (25, 0x2, 80), (26, 0xA, 88)])
def test_variable_length_playlist_remains_raw(
    tmp_path: pathlib.Path, version: int, flags: int, rec_size: int
):
    path = tmp_path / f"playlist-variable-{rec_size}.flp"
    payload = _playlist_record(rec_size) + b"extra-clip-data"
    original = _write_project(
        path,
        version,
        _flags_event(flags),
        bytes((ArrangementID.New, 0, 0)),
        _framed(ArrangementID.Playlist, payload),
        bytes((ArrangementsID.Current, 0, 0)),
    )

    project = pyflp.parse(path)
    event = project.events.first(ArrangementID.Playlist)
    assert isinstance(event, UnknownDataEvent)
    assert event.value == payload
    arrangement = next(iter(project.arrangements))
    assert all(list(track) == [] for track in arrangement.tracks)
    pyflp.save(project, path)
    assert path.read_bytes() == original


def test_playlist_audio_clip_with_other_values(tmp_path: pathlib.Path):
    """Seen in FL 25.2.5 audio clips, these must not make the whole playlist raw."""
    path = tmp_path / "playlist-audio-clip.flp"
    normal = _playlist_record(80)
    changed = bytearray(_playlist_record(80, 384))
    changed[16:24] = bytes.fromhex("00000000" "ce130700")
    payload = normal + bytes(changed)
    original = _write_project(path, 25, _flags_event(0x2), _framed(ArrangementID.Playlist, payload))

    project = pyflp.parse(path)
    event = project.events.first(ArrangementID.Playlist)
    assert isinstance(event, PlaylistEvent)
    assert [item["position"] for item in event] == [0, 384]
    pyflp.save(project, path)
    assert path.read_bytes() == original


def test_variable_length_playlist_multiple_of_record_size_remains_raw(tmp_path: pathlib.Path):
    path = tmp_path / "playlist-variable-multiple.flp"
    payload = b"".join(_playlist_record(80, i * 384) + bytes(16) for i in range(5))
    assert len(payload) % 80 == 0
    original = _write_project(
        path,
        25,
        _flags_event(0x2),
        bytes((ArrangementID.New, 0, 0)),
        _framed(ArrangementID.Playlist, payload),
        bytes((ArrangementsID.Current, 0, 0)),
    )

    project = pyflp.parse(path)
    event = project.events.first(ArrangementID.Playlist)
    assert isinstance(event, UnknownDataEvent)
    assert event.value == payload
    pyflp.save(project, path)
    assert path.read_bytes() == original


def test_truncated_timestamp_remains_raw(tmp_path: pathlib.Path):
    path = tmp_path / "timestamp.flp"
    payload = b"\x01\x02"
    original = _write_project(path, 26, _framed(ProjectID.Timestamp, payload))
    project = pyflp.parse(path)
    event = project.events.first(ProjectID.Timestamp)
    assert isinstance(event, UnknownDataEvent)
    assert event.value == payload
    assert project.created_on is None
    assert project.time_spent is None
    pyflp.save(project, path)
    assert path.read_bytes() == original


def test_truncated_timestamp_still_strict_for_legacy(tmp_path: pathlib.Path):
    path = tmp_path / "timestamp-old.flp"
    _write_project(path, 20, _framed(ProjectID.Timestamp, b"\x01\x02"))
    with pytest.raises((c.ConstructError, struct.error)):
        pyflp.parse(path)


@pytest.mark.parametrize("version", [20, 26])
@pytest.mark.parametrize("payload", [b"", b"\x0c"])
def test_empty_or_short_vst_payload_remains_raw(
    tmp_path: pathlib.Path, version: int, payload: bytes
):
    path = tmp_path / "vst-empty.flp"
    original = _write_vst_project(path, version, payload)
    project = pyflp.parse(path)
    event = project.events.first(PluginID.Data)
    assert isinstance(event, UnknownDataEvent)
    assert event.value == payload
    pyflp.save(project, path)
    assert path.read_bytes() == original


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


@pytest.mark.parametrize("version", [20, 26])
def test_truncated_vst_wrapper_remains_raw(tmp_path: pathlib.Path, version: int):
    path = tmp_path / "truncated-wrapper.flp"
    wrapper = struct.pack("<I", 12) + _vst_record(54, b"Test") + _vst_record(53, b"state")[:-1]
    original = _write_vst_project(path, version, wrapper)
    project = pyflp.parse(path)
    event = project.events.first(PluginID.Data)
    assert isinstance(event, UnknownDataEvent)
    assert event.value == wrapper
    pyflp.save(project, path)
    assert path.read_bytes() == original


def test_supports_slice_negative_and_step():
    project = pyflp.parse(pathlib.Path(__file__).parent / "assets" / "FL 20.8.4.flp")
    arrangements = project.arrangements
    assert list(arrangements[-1:]) == [arrangements[1]]
    assert list(arrangements[::2]) == [arrangements[0]]
    assert list(arrangements[::-1]) == [arrangements[1], arrangements[0]]


def test_extended_event_ids_accepted():
    assert EventEnum(0xAC) == EventEnum(0xAC)
    assert EventEnum(0xC0000101) == EventEnum(0xC0000101)
    assert U32Event(EventEnum(0xAC), b"\x00\x00\x00\x00").value == 0
