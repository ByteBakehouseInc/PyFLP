from __future__ import annotations

import copy
import pathlib

import construct as c
import pytest

import pyflp
from pyflp.channel import ChannelID, ChannelType, Instrument
from pyflp.plugin import FruitySlicer, FruitySlicerEvent, PluginID
from pyflp.project import FileFormat, ProjectID

from .conftest import get_model

ASSET = pathlib.Path(__file__).parent / "assets" / "plugins" / "fruity-slicer.fst"


def test_fruity_slicer():
    fruity_slicer = get_model(
        "plugins/fruity-slicer.fst", FruitySlicer, PluginID.Data, PluginID.Wrapper
    )
    assert fruity_slicer.bpm == 60
    assert fruity_slicer.pitch_shift == 100
    assert fruity_slicer.time_stretch == 4300
    assert fruity_slicer.stretching_method == "transient"
    assert fruity_slicer.fade_in == 56
    assert fruity_slicer.fade_out == 5
    assert fruity_slicer.file_path == r"Z:\home\user\Music\audio.wav"

    assert len(fruity_slicer.slices) == 301
    test_slice = fruity_slicer.slices[0]
    assert test_slice.name == "1 - Beat 1"
    assert test_slice.sample_offset == 0
    assert test_slice.key == -1
    assert test_slice.reversed is False
    last_slice = fruity_slicer.slices[-1]
    assert last_slice.name == "301 - Beat 301"
    assert last_slice.sample_offset == 13230000

    assert fruity_slicer.animate is False
    assert fruity_slicer.start_note == 0
    assert fruity_slicer.play_to_end is False
    assert fruity_slicer.bitrate == 44100
    assert fruity_slicer.auto_dump is False
    assert fruity_slicer.declick is True
    assert fruity_slicer.auto_fit is False
    assert fruity_slicer.view_spectrum is False


def _asset_event() -> FruitySlicerEvent:
    project = pyflp.parse(ASSET)
    return next(ie.e for ie in project.events.lst if isinstance(ie.e, FruitySlicerEvent))


def test_fruity_slicer_round_trip():
    raw_file = ASSET.read_bytes()
    event = _asset_event()
    frame = bytes(event)
    payload = FruitySlicerEvent.STRUCT.build(event.value, **event._kwds)
    assert len(frame) == 3 + 8294
    assert payload == frame[3:]
    assert frame in raw_file
    start = raw_file.index(frame)
    assert frame == raw_file[start : start + len(frame)]


@pytest.mark.parametrize("length", [254, 255, 257])
def test_fruity_slicer_extended_strings(length: int):
    event = _asset_event()
    value = copy.deepcopy(event.value)
    path_text = "P" * length
    slice_text = "S" * length
    value["file_path"] = path_text
    value["slices"][0]["name"] = slice_text
    payload = FruitySlicerEvent.STRUCT.build(value, **event._kwds)
    if length == 254:
        assert b"\xfe" + path_text.encode() in payload
        assert b"\xfe" + slice_text.encode() in payload
    elif length >= 255:
        assert b"\xff" + length.to_bytes(4, "little") + path_text.encode() in payload
        assert b"\xff" + length.to_bytes(4, "little") + slice_text.encode() in payload
    parsed = FruitySlicerEvent(PluginID.Data, payload)
    assert parsed["file_path"] == path_text
    assert parsed["slices"][0]["name"] == slice_text
    assert FruitySlicerEvent.STRUCT.build(parsed.value, **parsed._kwds) == payload


@pytest.mark.parametrize("length", [10, 260])
def test_fruity_slicer_non_utf8_strings_round_trip(length: int):
    event = _asset_event()
    value = copy.deepcopy(event.value)
    raw = (b"\xff\xfe-not-utf8" * (length // 13 + 1))[:length]
    text = raw.decode("utf-8", errors="surrogateescape")
    value["file_path"] = text
    value["slices"][0]["name"] = text
    payload = FruitySlicerEvent.STRUCT.build(value, **event._kwds)
    assert raw in payload
    parsed = FruitySlicerEvent(PluginID.Data, payload)
    assert parsed["file_path"] == text
    assert parsed["slices"][0]["name"] == text
    assert FruitySlicerEvent.STRUCT.build(parsed.value, **parsed._kwds) == payload


def _framed(event_id: int, payload: bytes) -> bytes:
    return bytes((event_id,)) + c.VarInt.build(len(payload)) + payload


def test_fruity_slicer_registered_on_instrument(tmp_path: pathlib.Path):
    event = _asset_event()
    payload = FruitySlicerEvent.STRUCT.build(event.value, **event._kwds)
    channel = bytes((ChannelID.New, 1, 0, ChannelID.Type, ChannelType.Instrument))
    channel += bytes((ChannelID.GroupNum,)) + b"\xff\xff\xff\xff"
    data = _framed(ProjectID.FLVersion, b"25.0.0.1\0") + channel
    data += _framed(PluginID.InternalName, "Fruity Slicer\0".encode("utf-16-le"))
    data += _framed(PluginID.Data, payload)
    contents = (
        pyflp.FLP_HEADER.pack(b"FLhd", 6, FileFormat.Project, 1, 96)
        + b"FLdt"
        + len(data).to_bytes(4, "little")
        + data
    )
    path = tmp_path / "slicer-instrument.flp"
    path.write_bytes(contents)
    project = pyflp.parse(path)
    channel_obj = next(iter(project.channels))
    assert isinstance(channel_obj, Instrument)
    assert isinstance(channel_obj.plugin, FruitySlicer)
    assert channel_obj.plugin.bpm == 60
