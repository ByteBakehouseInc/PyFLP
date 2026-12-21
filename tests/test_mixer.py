from __future__ import annotations

import pathlib
from typing import cast

import pyflp
from pyflp._events import RGBA
from pyflp.mixer import Insert, InsertDock, Mixer, MixerID, MixerParamsEvent, _MixerParamsID

from .conftest import get_model


def get_insert(preset: str):
    # Parse as Mixer to get events, because an Insert cannot parse
    # MixerID.Params which holds most of its information.
    mixer = get_model(f"inserts/{preset}", Mixer)

    # A preset stores items only for a single insert, currently thats 32 per
    # insert. Pass these to Insert's constructor. This mimics Mixer's normal
    # behaviour, however that depends on InsertID.Output as a marker to indicate
    # the end of an Insert, which surprisingly isn't a part of presets.
    params = cast(MixerParamsEvent, mixer.events.first(MixerID.Params))
    items = tuple(params.items_.values())[0]
    return Insert(mixer.events, iid=0, max_slots=10, params=items)


def test_insert_bypassed():
    assert get_insert("effects-bypassed.fst").bypassed


def test_insert_channels_swapped():
    assert get_insert("channels-swapped.fst").channels_swapped


def test_insert_color():
    assert get_insert("colored.fst").color == RGBA.from_bytes(bytes((255, 20, 20, 0)))


def test_insert_dock(inserts: tuple[Insert, ...]):
    sends = (101, 102, 103, 104)
    for insert in inserts:
        if insert.name in ("Docked left", "Master"):
            assert insert.dock == InsertDock.Left
        elif insert.name == "Docked right" or insert.iid in sends:
            assert insert.dock == InsertDock.Right
        else:
            assert insert.dock == InsertDock.Middle


def test_insert_enabled():
    assert not get_insert("disabled.fst").enabled


def test_insert_locked():
    assert get_insert("locked.fst").locked


def test_insert_pan():
    assert get_insert(r"100%-left.fst").pan == -6400
    assert get_insert(r"100%-right.fst").pan == 6400


def test_insert_polarity_reversed():
    assert get_insert("polarity-reversed.fst").polarity_reversed


def test_insert_routes(inserts: tuple[Insert, ...]):
    assert not tuple(inserts[5].routes)


def test_insert_stereo_separation():
    assert get_insert(r"100%-merged.fst").stereo_separation == 64
    assert get_insert(r"100%-separated.fst").stereo_separation == -64


def test_insert_eq():
    eq = get_insert("post-eq.fst").eq
    assert eq.low.freq == 0
    assert eq.low.gain == 1800
    assert eq.low.reso == 0
    assert eq.mid.freq == 33145
    assert eq.mid.gain == 0
    assert eq.mid.reso == 17500
    assert eq.high.freq == 65536
    assert eq.high.gain == -1800
    assert eq.high.reso == 65536


def test_mixer(mixer: Mixer):
    assert mixer.apdc
    assert len(mixer) == mixer.max_inserts == 127
    assert mixer.max_slots == 10


def test_insert_without_params_iterates_slots(inserts: tuple[Insert, ...]):
    # FL 25 projects can have inserts with no entry in the mixer params event.
    bare = Insert(inserts[1].events, iid=0, max_slots=10)
    assert len(list(bare)) == len(list(inserts[1]))


def test_fl25_mixer_params():
    # Each insert in this project is named after the value set in FL Studio.
    path = pathlib.Path(__file__).parent / "assets" / "modern" / "FL 25.2.5 mixer.flp"
    mixer = pyflp.parse(path).mixer
    inserts = {insert.name: insert for insert in mixer}

    assert len(mixer) == 18
    assert mixer.max_inserts == 502

    # 12800 is 100%
    assert inserts["84 percent vol"].volume == 10814
    assert inserts["103 percent vol"].volume == 13242
    assert inserts["46 percent vol"].volume == 5846

    def first_slot_enabled(name: str) -> bool:
        slots = inserts[name]._kw["params"].slots
        return bool(slots[0][_MixerParamsID.SlotEnabled]["msg"])

    assert not first_slot_enabled("distructor off")
    assert first_slot_enabled("distructor on")

    # The last insert ("current") has a fixed address, unlike the others.
    assert tuple(mixer)[-1].volume == 12800
