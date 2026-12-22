from __future__ import annotations

import pytest

from pyflp._events import AsciiEvent, BoolEvent, EventEnum, EventTree, U8Event, WORD
from pyflp.arrangement import TrackEvent, TrackID
from pyflp.channel import ChannelID, ParametersEvent
from pyflp.exceptions import EventIDOutOfRange, InvalidEventChunkSize
from pyflp.mixer import InsertFlagsEvent, InsertID
from pyflp.project import ProjectID


def test_id_out_of_range():
    with pytest.raises(EventIDOutOfRange, match=str(tuple(range(0, WORD)))):
        U8Event(EventEnum(128), b"\x00")

    with pytest.raises(ValueError):
        AsciiEvent(EventEnum(0), b"1234-decode-me-baby")


def test_invalid_chunk_size():
    with pytest.raises(InvalidEventChunkSize, match="1"):
        U8Event(EventEnum(0), b"12")


def test_event_tree():
    root = EventTree()
    child = EventTree(root)
    assert child in root.children
    event = U8Event(EventEnum(0), b"\x01")
    child.append(event)
    assert root.first(EventEnum(0)) == event
    child.remove(EventEnum(0))
    assert not root


@pytest.mark.parametrize(
    ("event_type", "id", "data"),
    [
        (BoolEvent, ProjectID.Licensed, b"\x03"),  # FL 11 and 12
        (InsertFlagsEvent, InsertID.Flags, b"\0\0\0\0\x01"),  # FL 11, no room for flags
        (TrackEvent, TrackID.Data, bytes(47)),  # FL 11, no "locked"
        (ParametersEvent, ChannelID.Parameters, bytes(112)),  # FL 11, no "fix_trim"
    ],
)
def test_unchanged_event_keeps_its_bytes(event_type, id, data):
    header = bytes([id]) if len(data) == 1 else bytes([id, len(data)])
    assert bytes(event_type(id, data)) == header + data


def test_changed_event_is_rebuilt():
    event = BoolEvent(ProjectID.Licensed, b"\x03")
    event.value = False
    assert bytes(event)[1:] == b"\0"

    data = bytearray(168)
    data[104:108] = (-5461).to_bytes(4, "little", signed=True)
    params = ParametersEvent(ChannelID.Parameters, bytes(data))
    params["fx.normalize"] = True
    data[80] = 1
    # The stretch multiplier must not drift when another field changes
    assert bytes(params).endswith(data)
