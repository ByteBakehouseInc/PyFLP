"""Regression tests on clean FL Studio 25.2.5 project fixtures (see issue #2).

The projects were authored for the test suite (GPL-3.0) and contain no samples
or personal data.
"""
from __future__ import annotations

import pathlib

import pytest

import pyflp
from pyflp.arrangement import ChannelPLItem, PatternPLItem
from pyflp.channel import Automation, Sampler
from pyflp.exceptions import NoModelsFound
from pyflp.mixer import MixerID, MixerParamsEvent
from pyflp.plugin import FruityBalance, FruityNotebook2, FruitySoftClipper
from pyflp.timemarker import TimeMarkerType

ASSETS = pathlib.Path(__file__).parent / "assets" / "modern"
LONG_PAGE = "Long page for Fruity NoteBook 2 in FL Studio 25. " * 8


def test_fl25_empty_project():
    project = pyflp.parse(ASSETS / "FL 25.2.5 empty.flp")
    assert str(project.version) == "25.2.5.5055"
    assert project.title == "FL Studio 25.2.5 empty"
    assert [type(channel) for channel in project.channels] == [Sampler]
    assert [channel.name for channel in project.channels] == ["Sampler"]
    with pytest.raises(NoModelsFound):
        len(project.patterns)
    assert len(project.mixer) == 18

    arrangement = next(iter(project.arrangements))
    assert arrangement.name == "Arrangement"
    assert list(arrangement.timemarkers) == []
    assert len(list(arrangement.tracks)) == 500
    assert sum(len(list(track)) for track in arrangement.tracks) == 0


def test_fl25_200_inserts():
    mixer = pyflp.parse(ASSETS / "FL 25.2.5 200 inserts.flp").mixer
    inserts = list(mixer)
    # Master, 200 inserts and "current"
    assert len(inserts) == len(mixer) == 202
    assert mixer.max_inserts == 502
    # Set to 125% and 69% in FL Studio, 12800 is 100%
    volumes = {i: insert.volume for i, insert in enumerate(inserts[:201])}
    assert {i: v for i, v in volumes.items() if v != 12800} == {150: 16000, 200: 8882}


def test_fl25_features_channels():
    project = pyflp.parse(ASSETS / "FL 25.2.5 features.flp")
    assert str(project.version) == "25.2.5.5055"
    assert project.title == "FL Studio 25.2.5 features"

    channels = list(project.channels)
    assert [type(channel) for channel in channels] == [Sampler, Sampler, Automation]
    assert [channel.name for channel in channels] == ["Audio", "Bass", "Automation"]
    assert str(channels[0].sample_path) == "audio.wav"
    assert channels[0].insert == 1
    assert str(channels[1].sample_path) == "bass.wav"
    assert [int(point.position or 0) for point in channels[2]] == [0, 8, 8, 16, 24, 32]


def test_fl25_features_pattern_and_markers():
    project = pyflp.parse(ASSETS / "FL 25.2.5 features.flp")
    patterns = list(project.patterns)
    assert len(patterns) == 1
    pattern = patterns[0]
    assert pattern.iid == 1
    assert pattern.name == "Notes"
    notes = list(pattern.notes)
    assert [note.key for note in notes] == ["C5", "E5", "G5"]
    assert [note.position for note in notes] == [0, 192, 384]
    assert [note.rack_channel for note in notes] == [1, 1, 1]

    markers = list(pattern.timemarkers)
    assert len(markers) == 1
    marker = markers[0]
    assert marker.type == TimeMarkerType.KeyScale
    assert marker.position == 96
    assert marker.scale_root == 1
    assert marker.name == "C# Minor"
    in_scale = [note for note, inside in enumerate(marker.scale or ()) if inside]
    assert in_scale == [1, 3, 4, 6, 8, 9, 11]

    arrangement = next(iter(project.arrangements))
    assert arrangement.name == "Arrangement"
    assert [
        (marker.type, marker.position, marker.name) for marker in arrangement.timemarkers
    ] == [
        (TimeMarkerType.Start, 0, ""),
        (TimeMarkerType.Signature, 384, "3/4"),
        (TimeMarkerType.Marker, 768, "Verse"),
        (TimeMarkerType.KeyScale, 96, "C# Minor"),
    ]
    signature = list(arrangement.timemarkers)[1]
    assert (signature.numerator, signature.denominator) == (3, 4)


def test_fl25_features_playlist():
    project = pyflp.parse(ASSETS / "FL 25.2.5 features.flp")
    tracks = list(next(iter(project.arrangements)).tracks)
    assert [track.name for track in tracks[:4]] == ["Pattern", "Audio", "Automation", "Muted clip"]

    clipped = list(tracks[0])
    assert len(clipped) == 1
    clipped_item = clipped[0]
    assert isinstance(clipped_item, PatternPLItem)
    assert clipped_item.pattern.iid == 1
    assert clipped_item.position == 0
    assert clipped_item.length == 384
    assert clipped_item.offsets == (0, 384)
    assert not clipped_item.muted

    audio_item = list(tracks[1])[0]
    assert isinstance(audio_item, ChannelPLItem)
    assert isinstance(audio_item.channel, Sampler)
    assert audio_item.channel.iid == 0
    assert audio_item.position == 0
    assert audio_item.length == 384
    assert not audio_item.muted

    automation_item = list(tracks[2])[0]
    assert isinstance(automation_item, ChannelPLItem)
    assert isinstance(automation_item.channel, Automation)
    assert automation_item.channel.iid == 2
    assert automation_item.length == 768
    assert not automation_item.muted

    muted_item = list(tracks[3])[0]
    assert isinstance(muted_item, PatternPLItem)
    assert muted_item.pattern.iid == 1
    assert muted_item.position == 384
    assert muted_item.length == 384
    assert muted_item.muted


def test_fl25_features_mixer():
    project = pyflp.parse(ASSETS / "FL 25.2.5 features.flp")
    insert = next(insert for insert in project.mixer if insert.name == "Effects")
    slots = list(insert)
    assert len(slots) == 10

    notes = slots[0]
    assert notes.index == 0
    assert notes.name == "Notes"
    assert notes.internal_name == "Fruity NoteBook 2"
    assert notes.enabled == 1
    assert isinstance(notes.plugin, FruityNotebook2)
    assert notes.plugin.pages == {1: "Short page.", 2: LONG_PAGE}

    gain = slots[1]
    assert gain.index == 1
    assert gain.name == "Gain"
    assert gain.enabled == 1
    assert isinstance(gain.plugin, FruityBalance)
    assert gain.plugin.pan == 0
    assert gain.plugin.volume == 256

    clipper = slots[2]
    assert clipper.index == 2
    assert clipper.name == "Clipper"
    assert clipper.enabled == 0
    assert isinstance(clipper.plugin, FruitySoftClipper)
    assert clipper.plugin.threshold == 100
    assert clipper.plugin.post == 128

    for slot in slots[3:]:
        assert slot.name is None
        assert slot.plugin is None


def test_fl25_mixer_volumes():
    """Insert names say what was set in FL Studio, 12800 is 100%."""
    inserts = list(pyflp.parse(ASSETS / "FL 25.2.5 mixer.flp").mixer)
    assert [(insert.name, insert.volume) for insert in inserts[1:4]] == [
        ("84 percent vol", 10814),
        ("103 percent vol", 13242),
        ("46 percent vol", 5846),
    ]
    # Inserts whose volume was left alone keep the default
    assert [insert.volume for insert in inserts[4:8]] == [12800] * 4


def test_fl25_mixer_slots():
    inserts = {i.name: i for i in pyflp.parse(ASSETS / "FL 25.2.5 mixer.flp").mixer}
    for name, enabled in (("distructor off", 0), ("distructor on", 1)):
        slots = list(inserts[name])
        assert slots[0].internal_name == "Distructor"
        assert slots[0].enabled == enabled
        # The empty slots after it are unaffected
        assert [slot.enabled for slot in slots[1:]] == [1] * 9


def test_fl25_mixer_params_targets():
    project = pyflp.parse(ASSETS / "FL 25.2.5 mixer.flp")
    event = project.mixer.events.first(MixerID.Params)
    assert isinstance(event, MixerParamsEvent)
    # Master and inserts 1-16; the trailing "current" block (target 949) is separate
    assert sorted(event.items_) == list(range(17))
    assert {item["channel_data"] >> 6 for item in event.others_} == {256, 949}
