from __future__ import annotations

from typing import cast

import pytest

from pyflp._events import RGBA, EventTree, IndexedEvent, U16Event, UnicodeEvent
from pyflp.exceptions import PropertyCannotBeSet
from pyflp.mixer import (
    Insert,
    InsertDock,
    Mixer,
    MixerID,
    MixerParamScope,
    MixerParamTarget,
    MixerParamsEvent,
    SlotID,
    decode_channel_data,
)
from pyflp.plugin import FruityNotebook2, PluginID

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


# --- Issue #193: MixerParamsEvent channel_data decoding ---------------------


def _record(param_id: int, channel_data: int, msg: int = 0, kind: int = 31) -> bytes:
    return (
        b"\0\0\0\0"
        + bytes((param_id, kind))
        + channel_data.to_bytes(2, "little")
        + msg.to_bytes(4, "little", signed=True)
    )


def _event(*records: bytes) -> MixerParamsEvent:
    return MixerParamsEvent(MixerID.Params, b"".join(records))


@pytest.mark.parametrize(
    ("channel_data", "expected"),
    [
        (0, MixerParamTarget(0, MixerParamScope.Channel, None, 0)),
        (63, MixerParamTarget(0, MixerParamScope.Channel, None, 63)),
        (127 << 6, MixerParamTarget(127, MixerParamScope.Channel, None, 0)),
        (128 << 6, MixerParamTarget(128, MixerParamScope.Mixer, 0, 0)),
        ((128 << 6) | 1, MixerParamTarget(128, MixerParamScope.Mixer, 0, 1)),
        ((255 << 6) | 63, MixerParamTarget(255, MixerParamScope.Mixer, 127, 63)),
        (256 << 6, MixerParamTarget(256, MixerParamScope.Project, None, 0)),
        ((383 << 6) | 63, MixerParamTarget(383, MixerParamScope.Project, None, 63)),
        (384 << 6, MixerParamTarget(384, MixerParamScope.Unknown, None, 0)),
        (447 << 6, MixerParamTarget(447, MixerParamScope.Unknown, None, 0)),
        (448 << 6, MixerParamTarget(448, MixerParamScope.Mixer, 0, 0)),
        ((575 << 6) | 63, MixerParamTarget(575, MixerParamScope.Mixer, 127, 63)),
        (576 << 6, MixerParamTarget(576, MixerParamScope.Mixer, 128, 0)),
        ((948 << 6) | 63, MixerParamTarget(948, MixerParamScope.Mixer, 500, 63)),
        (949 << 6, MixerParamTarget(949, MixerParamScope.Unknown, None, 0)),
        (0xFFFF, MixerParamTarget(1023, MixerParamScope.Unknown, None, 63)),
    ],
)
def test_decode_channel_data(channel_data: int, expected: MixerParamTarget):
    assert decode_channel_data(channel_data) == expected


def test_decode_channel_data_issue_193_encoder():
    for insert in (0, 1, 63, 126, 127):
        for slot in (0, 5, 63):
            mixer = ((insert & 0x7F) << 6) | (slot & 0x3F) | (1 << 13)
            assert decode_channel_data(mixer) == MixerParamTarget(
                128 + insert, MixerParamScope.Mixer, insert, slot
            )
            project = ((insert & 0x7F) << 6) | (slot & 0x3F) | (2 << 13)
            decoded = decode_channel_data(project)
            assert (decoded.scope, decoded.insert, decoded.slot) == (
                MixerParamScope.Project,
                None,
                slot,
            )
            channel = ((insert & 0x7F) << 6) | (slot & 0x3F)
            decoded = decode_channel_data(channel)
            assert (decoded.scope, decoded.insert, decoded.slot) == (
                MixerParamScope.Channel,
                None,
                slot,
            )


def test_mixer_params_legacy_base():
    records = (
        _record(0, (128 << 6) | 0, 1),
        _record(1, (128 << 6) | 0, 12800),
        _record(192, (128 << 6) | 0, 10000),
        _record(0, (254 << 6) | 1, 0),
        _record(193, (254 << 6) | 1, -6400),
        _record(0, 0x4000, 12800, kind=0),  # project record last: must not overwrite insert 0
    )
    payload = b"".join(records)
    event = _event(*records)
    assert set(event.items_) == {0, 126}
    assert event.items_[0].slots[0][0]["msg"] == 1
    assert event.items_[0].slots[0][1]["msg"] == 12800
    assert event.items_[0].own[192]["msg"] == 10000
    assert event.items_[126].slots[1][0]["msg"] == 0
    assert event.items_[126].own[193]["msg"] == -6400
    assert len(event.others_) == 1
    assert event.others_[0]["channel_data"] == 0x4000
    assert bytes(event) == b"\xe1" + bytes((len(payload),)) + payload


def test_mixer_params_fl25_base():
    records = (
        _record(0, 0x4000, 12800, kind=0),
        _record(0, (448 << 6) | 0, 1),
        _record(1, (448 << 6) | 0, 12800),
        _record(0, (449 << 6) | 1, 0),
        _record(192, (449 << 6) | 0, 9000),
        _record(0, 949 << 6, 1),
        _record(192, 949 << 6, 12800),
    )
    payload = b"".join(records)
    event = _event(*records)
    assert set(event.items_) == {0, 1}
    assert event.items_[0].slots[0][0]["msg"] == 1
    assert event.items_[0].slots[0][1]["msg"] == 12800
    assert event.items_[1].slots[1][0]["msg"] == 0
    assert event.items_[1].own[192]["msg"] == 9000
    assert [r["channel_data"] for r in event.others_] == [0x4000, 949 << 6, 949 << 6]
    assert bytes(event) == b"\xe1" + bytes((len(payload),)) + payload


def test_mixer_params_boundaries():
    event = _event(
        _record(192, 128 << 6, 1),
        _record(192, (255 << 6) | 63, 2),
        _record(193, 448 << 6, 3),
        _record(193, (575 << 6) | 63, 4),
        _record(192, 0xFFFF, 5),
        _record(192, 0, 6),
    )
    assert set(event.items_) == {0, 127}
    assert event.items_[0].own[192]["msg"] == 1
    assert event.items_[0].own[193]["msg"] == 3
    assert event.items_[127].own[192]["msg"] == 2
    assert event.items_[127].own[193]["msg"] == 4
    assert [r["channel_data"] for r in event.others_] == [0xFFFF, 0]
    empty = _event()
    assert len(empty.items_) == 0
    assert empty.others_ == []
    assert bytes(empty) == b"\xe1\x00"


def test_mixer_params_unknown_param_id():
    records = (
        _record(7, 448 << 6, 3),
        _record(91, (450 << 6) | 1, 0),
    )
    payload = b"".join(records)
    event = _event(*records)
    assert set(event.items_) == {0, 2}
    assert 7 in event.items_[0].own
    assert 91 in event.items_[2].own
    assert bytes(event) == b"\xe1" + bytes((len(payload),)) + payload


def test_mixer_params_send_levels():
    """A send level's id is the target insert, which can equal any parameter's id."""
    insert_7 = (448 + 7) << 6
    records = (
        _record(0, insert_7, 1),
        _record(1, insert_7, 12800),
        _record(192, insert_7, 10000),
        _record(0, insert_7, 8448, kind=0x20),  # to master, not SlotEnabled
        _record(1, insert_7, 16000, kind=0x20),  # to insert 1, not SlotMix
        _record(6, insert_7, 8064, kind=0x20),
    )
    payload = b"".join(records)
    event = _event(*records)
    assert set(event.items_) == {7}
    assert event.items_[7].slots[0][0]["msg"] == 1
    assert event.items_[7].slots[0][1]["msg"] == 12800
    assert set(event.items_[7].own) == {192}
    assert [(r["id"], r["msg"]) for r in event.sends_] == [(0, 8448), (1, 16000), (6, 8064)]
    assert event.others_ == []
    assert bytes(event) == b"\xe1" + bytes((len(payload),)) + payload


def test_mixer_params_fixture_project_record(mixer: Mixer):
    params = cast(MixerParamsEvent, mixer.events.first(MixerID.Params))
    assert len(params.others_) == 1
    assert params.others_[0]["channel_data"] == 0x4000
    assert params.others_[0]["id"] == 0
    assert params.others_[0]["msg"] == 12800
    assert set(params.items_) == set(range(127))
    assert params.items_[0].slots[0][0]["msg"] == 1
    for insert in params.items_.values():
        assert all(item["channel_data"] != 0x4000 for item in insert.own.values())
        for slot in insert.slots.values():
            assert all(item["channel_data"] != 0x4000 for item in slot.values())


def test_mixer_fixture_all_inserts_have_params(mixer: Mixer):
    inserts = list(mixer)
    assert len(inserts) == 127
    for insert in inserts:
        assert insert.volume is not None
        assert insert.pan is not None
        assert insert.stereo_separation is not None


def test_slot_params(inserts: tuple[Insert, ...]):
    assert inserts[18][0].enabled == 1
    assert inserts[18][0].mix == 0
    assert inserts[20][4].enabled == 1
    assert inserts[20][4].mix == 0


def test_slot_params_setter():
    insert = get_insert("effects-bypassed.fst")
    slot = insert[0]
    assert slot.mix == 0
    slot.mix = 6400
    assert slot.mix == 6400


def test_insert_without_params(inserts: tuple[Insert, ...]):
    bare = Insert(inserts[1].events, iid=0, max_slots=10)
    assert bare.volume is None
    assert bare.pan is None
    assert bare.stereo_separation is None
    assert list(bare.routes) == []
    assert bare.eq.low.gain is None
    assert bare.eq.size == 0
    assert len(list(bare)) == len(list(inserts[1]))
    assert bare[0].enabled is None
    assert bare[0].mix is None
    with pytest.raises(PropertyCannotBeSet):
        bare.volume = 1
    with pytest.raises(PropertyCannotBeSet):
        bare.eq.low.gain = 1
    with pytest.raises(PropertyCannotBeSet):
        bare[0].mix = 1


def test_insert_eq_size_and_repr():
    eq = get_insert("post-eq.fst").eq
    assert eq.size > 0
    assert repr(eq).startswith("InsertEQ(")


def test_effects_bypassed_preset_slot_zero():
    slots = list(get_insert("effects-bypassed.fst"))
    assert len(slots) == 10
    assert slots[0].index == 256
    assert slots[0].name == "IGNORE\u2006ME"
    assert slots[0].internal_name == "Fruity NoteBook 2"
    assert isinstance(slots[0].plugin, FruityNotebook2)
    assert slots[0].enabled == 1
    assert slots[0].mix == 0


def test_fl20_multi_effect_inserts(inserts: tuple[Insert, ...]):
    assert inserts[19].name == "Plugin Test"
    assert [s.internal_name for s in inserts[19]][:7] == [
        "Fruity Balance",
        "Fruity Fast Dist",
        "Fruity Send",
        "Fruity Soft Clipper",
        "Fruity Stereo Enhancer",
        "Soundgoodizer",
        "Fruity Wrapper",
    ]
    assert inserts[20].name == "Effect slots"
    assert [s.name for s in inserts[20]][:2] == ["Colored", "Iconified"]
    assert [s.internal_name for s in inserts[20]][:2] == [
        "Fruity NoteBook 2",
        "Fruity NoteBook 2",
    ]


def test_trailing_plugin_chunk():
    tree = EventTree(
        init=[
            IndexedEvent(0, U16Event(SlotID.Index, (0).to_bytes(2, "little"))),
            IndexedEvent(
                1,
                UnicodeEvent(PluginID.InternalName, "Fruity Balance".encode("utf-16-le")),
            ),
        ]
    )
    insert = Insert(tree, iid=0, max_slots=10)
    slots = list(insert)
    assert len(slots) == len(insert) == 2
    assert slots[0].index == 0
    assert slots[1].internal_name == "Fruity Balance"
