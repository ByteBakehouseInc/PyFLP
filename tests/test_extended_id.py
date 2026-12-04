from __future__ import annotations

import pathlib
import struct

import pyflp
from pyflp._events import EXTENDED_ID_ESCAPE
from pyflp.project import ProjectID


def _flp(events: bytes) -> bytes:
    header = struct.pack("<4sIHHH", b"FLhd", 6, 0, 1, 96)
    return header + struct.pack("<4sI", b"FLdt", len(events)) + events


def _version_event(version: bytes = b"26.1.6.5639\0") -> bytes:
    return bytes([ProjectID.FLVersion]) + bytes([len(version)]) + version


def _escape(extended_id: int, payload: bytes, var: bool = False) -> bytes:
    out = bytes([EXTENDED_ID_ESCAPE]) + struct.pack("<I", extended_id)
    if var:
        out += bytes([len(payload)]) + payload
    else:
        out += payload
    return out


def test_extended_id_var_payload_keeps_stream_aligned(tmp_path: pathlib.Path):
    # FL writes 0xC0000101 (WriterName, var class) as a UTF-16 string.
    events = _version_event()
    events += _escape(0xC0000101, b"FL Studio 26.1.6.5639", var=True)
    events += bytes([ProjectID.Tempo]) + struct.pack("<I", 140000)

    flp = tmp_path / "extended.flp"
    flp.write_bytes(_flp(events))

    project = pyflp.parse(flp)
    assert project.tempo == 140.0


def test_extended_id_round_trips(tmp_path: pathlib.Path):
    events = _version_event()
    events += _escape(0xC0000101, b"FL Studio 26.1.6.5639", var=True)
    events += bytes([ProjectID.Tempo]) + struct.pack("<I", 140000)

    src = tmp_path / "extended.flp"
    src.write_bytes(_flp(events))
    project = pyflp.parse(src)

    assert b"".join(bytes(event) for event in project.events) == events
