from __future__ import annotations

import pathlib

import pyflp
from pyflp.plugin import FruitySlicer, FruitySlicerEvent, PluginID

from .conftest import get_model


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

    test_slice = fruity_slicer.slices[0]
    assert test_slice.name == "1 - Beat 1"
    assert test_slice.sample_offset == 0
    assert test_slice.key == -1
    assert test_slice.reversed is False

    assert fruity_slicer.animate is False
    assert fruity_slicer.start_note == 0
    assert fruity_slicer.play_to_end is False
    assert fruity_slicer.bitrate == 44100
    assert fruity_slicer.auto_dump is False
    assert fruity_slicer.declick is True
    assert fruity_slicer.auto_fit is False
    assert fruity_slicer.view_spectrum is False


def test_fruity_slicer_round_trip():
    path = pathlib.Path(__file__).parent / "assets" / "plugins" / "fruity-slicer.fst"
    project = pyflp.parse(path)
    event = next(
        ie.e
        for ie in project.events.lst
        if isinstance(ie.e, FruitySlicerEvent)
    )
    raw = bytes(event)
    built = FruitySlicerEvent.STRUCT.build(event.value, **event._kwds)
    assert len(raw) == 3 + 8294
    assert built == raw[3:]
