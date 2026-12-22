<!-- markdownlint-disable no-duplicate-heading -->
<!-- markdownlint-disable link-image-reference-definitions -->

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Playlists with audio clips whose `_u1` and `_u2` bytes differ from the usual values are
  parsed again. Since 2.4.0 the whole playlist was kept as raw bytes, leaving the
  arrangement without clips.

## [2.4.1] - 2026-12-21

### Fixed

- FL 25 send level records (kind `0x20`) no longer overwrite `Slot.enabled` or
  `Slot.mix` of an insert's first slot. They are kept in `MixerParamsEvent.sends_`.
- FL Studio 25 projects with more than 125 mixer inserts parse all of them:
  `Mixer.max_inserts` is 502 for FL 25 and `decode_channel_data()` accepts targets
  up to 948 as mixer inserts. Later inserts were silently skipped before.
- `Controller.value` is read as the integer FL Studio stores instead of a float,
  which returned values close to zero (e.g. `1.37e-41` instead of `9778`).

## [2.4.0] - 2026-12-21

### Added

- `MixerParamScope`, `MixerParamTarget` and `decode_channel_data()` decode the
  `channel_data` of `MixerParamsEvent` records as a 10-bit target id and a slot,
  classifying the target as channel, mixer insert, project or unknown. Up to
  FL Studio 24 the target is `(type << 7) | insert`; FL Studio 25 writes mixer
  inserts at base 448 instead of 128.
- `MixerParamsEvent.others_` holds records whose target is not a mixer insert
  (the project record at target 256 and FL 25's extra 32-record block at target
  949). They stay in `event.data` and serialise back unchanged.
- `VST3State` and `VSTPlugin.vst3_state` expose the VST3 component and optional
  controller streams saved by FL Studio (opaque bytes; `None` for VST2,
  unknown markers, `FourCC` plugins, missing/duplicate GUID or State fields,
  or malformed state). `VSTPlugin.state` remains the complete opaque wrapper
  field.
- `FruitySlicer` plugin model for Fruity Slicer presets (`bpm`, `pitch_shift`,
  `time_stretch`, `stretching_method`, fades, `file_path`, `slices`, and
  playback/view options), ported from upstream PR #158 by @ashduino101.

### Fixed

- `MixerParamsEvent` only files mixer-insert records into `items_`: the project
  record no longer shows up as insert 0 slot 0 enabled, and FL 25 projects get
  their volume, pan, stereo separation, EQ, routing and slot parameters on the
  right inserts (previously none, or the wrong ones, received them).
- Inserts without parameters (the last insert in FL 25 projects, or a bare
  `Insert`) return `None` from parameter properties, an empty `routes` iterator
  and an `InsertEQ` with `None` bands instead of raising `KeyError`.
- `Slot.enabled` and `Slot.mix` read and write slot parameters instead of raising
  `AttributeError`; `InsertEQ.size` no longer raises `KeyError` when an
  `InsertEQ` is repr()ed.
- Accept VST wrapper marker 11 (written by FL Studio 24.1 projects), which was
  already decoded correctly but emitted an `Unknown marker` warning for every
  VST plugin.
- Accept VST wrapper markers 6 and 9 in the warning allowlist; validate the
  full 32-bit wrapper marker instead of only its low byte, and avoid an
  `IndexError` on empty plugin payloads.
- Preserve exact raw `Track.height` float values across parse/save while still
  exposing truncated integer percent strings (e.g. `0.9921875` displays
  `"99%"`); assigning a new percent string writes that percent divided by 100.
- Channels without a `ChannelID.GroupNum` event no longer raise `KeyError`
  while iterating `ChannelRack`.
- FL Studio 24+ events that fail to decode (including `struct.error`, orphan
  UTF-16 surrogates, malformed playlist payloads and truncated/empty VST
  wrapper data) are preserved as raw `UnknownDataEvent` bytes instead of
  aborting the parse or losing bytes on save. Playlist payloads whose length
  does not match any fixed record size are also kept raw on every version (the
  arrangement opens with no clips derived from that event). Other malformed
  legacy (< 24) structured events remain strict. `surrogatepass` applies on all
  versions.
- Negative and stepped slices work on model collections such as
  `Arrangements` and `Patterns`.
- Mixer inserts with more than one loaded effect slot parse every slot again:
  plugin events precede their slot index event, so slot chunks are now yielded
  at each slot index instead of merging the next slot's plugin into the
  previous one (previously only the first effect was read and later effects
  shifted by a slot).

## [2.3.2] - 2026-12-19

### Changed

- README (and the PyPI project page): installation now says
  `pip install pyflp-community` with the import unchanged (`pyflp`), Python
  3.9–3.15; replaced the upstream issue-count table with a clean feature list;
  usage, contributing and contact links point to the community repository.
  No code changes.

## [2.3.1] - 2026-12-19

### Changed

- Package metadata: PyPI keywords, summary and classifiers; README badges now
  point to the community repository instead of the archived upstream.

### Fixed

- Parse the FL Studio 25+ channel-to-mixer routing event (`0x68`, a u16 where
  `0xFFFF` means the current insert); older files keep using the legacy signed
  byte (`0x16`), and the modern event wins when both are present.

## [2.3.0] - 2026-12-10

First release of the community-maintained fork, published as `pyflp-community`
(the import name stays `pyflp`). See the README for credits.

### Changed

- Distribution renamed to `pyflp-community`; Python 3.9 to 3.15 (3.8 dropped).

### Added

- `TimeMarkerType` knows every marker action FL Studio writes (marker loop, marker
  skip, pause, loop, start, pattern length, start/stop recording, loop length,
  key/scale).
- Key/scale markers: `TimeMarker.scale_root`, `scale_helper` and `scale`.

### Fixed

- Parse extended event IDs: 172 (`0xAC`) is an escape followed by a u32 ID whose
  top nibble selects the payload class (u8/u16/u32/var). Treating it as a normal
  DWORD desyncs the whole stream; unknown extended IDs are kept byte-for-byte.
- Select playlist record sizes (32/60/80/88 bytes) from the FL version and event
  169 flags, as FL's loader does. Payload divisibility alone is ambiguous: 80 and
  88 share multiples with 60, which made FL 25 files parse into ghost records.
- Read pattern-clip cut windows as integer ticks and clip flags bit `0x2000` as
  mute; both were misread as floats / a missing field.
- Stop surfacing a phantom pattern when a `NotesEvent` appears in the project header
  before any `PatternID.New`, as FL 2025+ can write.
- Accept VST wrapper marker 12 in addition to 8 and 10.
- `FruityNotebook2`: page text length is a byte, or `0xFF` + u32 from 255 code units
  (not a VarInt); the page list ends at index -1; FL Studio 25 appends a u32 after
  `editable`. Pages were read as empty and short notebooks raised `StreamError`.
  `pages` is now the documented `{index: text}` dict.
- `TimeMarker.position` and `type`: the action is the top byte of the position event.
  Markers other than plain and time signature ones had huge positions and the
  wrong type.
- Mixer: iterating the slots of an insert with no entry in the mixer params event
  raised `KeyError: 'params'` (every FL 25 project). The FL 25 params layout itself is
  not decoded yet.

## [2.2.1] - 2023-06-05

### Fixed

- Python 3.8 compatibility.

## [2.2.0] - 2023-05-28

### Changed

- All event parsing happens during `pyflp.parse` itself.
- `colour.Color` replaced with `pyflp.types.RGBA`.
- Increase *line-length* of 100.

### Fixed

- Backtracking issues in nested dictionaries.

### Removed

- Python 3.7 support.
- Bunch of intermediate `EventBase` subclasses.
- Removed dependency on `colour` library.

## [2.1.1] - 2023-05-24

### Changed

- Refactored `VSTPluginEvent` sub-event handling into `_VSTPluginProp`.
- All `VSTPluginEvent` string sub-events decoded as UTF8.

### Fixed

- `VSTPlugin.name` encoded in UTF8 [#150].

[#150]: https://github.com/demberto/PyFLP/issues/150

## [2.1.0] - 2023-04-18

### Added

- Plugin data parsers: `FruitKick` and `Plucked`.
- `ArrangementsID.PLSelection` [#132].

### Changed

- Unbound descriptors return `self` - more `property`*esque* behaviour.
  This is primarily done to allow `flpinspect` to inspect descriptor types.
- Moved `Sampler.pitch_shift` upto its base class `_SamplerInstrument`.

### Deprecated

- `ArrangementID.LoopPos` [#132].

[#132]: https://github.com/demberto/PyFLP/issues/132

## [2.0.0] - 2023-03-18

Welcome PyFLP 2.0 🎉
Read the previous changelogs to get the complete list of changes.

### Added

- `FruityBloodOverdrive` - thanks to @@ttaschke [#120].

### Changed

- Docs are way more easier to navigate now.

### Fixed

- `VSTPluginEvent.__setitem__` and `_VSTPluginProp._set` [#113].

### Removed

- Support for PyPy 3.7 (unable to run tox, cannot find a download).

[#113]: https://github.com/demberto/PyFLP/issues/113
[#120]: https://github.com/demberto/PyFLP/pull/120

## [2.0.0a7] - 2022-12-19

### Added

- `Pattern` timemarkers [#27].
- Low-level API support for FL Studio 21's `PlaylistEvent` [#108].

### Changed

- Renamed `PlaylistEvent.track_index` to `PlaylistEvent.track_rvidx`.
- Optimized `Arrangement.tracks` iteration logic - 50% lesser time to run tests.
- `StructEventBase.value` raises `NotImplementedError`.
- Ambiguous `Pattern.__iter__` refactored into a property `Pattern.notes`.
- `Pattern.index` renamed to `Pattern.iid`.
- Improved `__repr__` strings; replaced with `ModelReprMixin` at some places
  use `__str__` for a more human readable representation.

### Fixed

- `Patterns.__getitem__` didn't work with pattern names as documented.

### Removed

- Ambiguous `__index__` methods from a bunch of model classes.
- Unimplemented `Slot.controllers`.

[#27]: https://github.com/demberto/PyFLP/issues/27
[#108]: https://github.com/demberto/PyFLP/issues/108

## [2.0.0a6] - 2022-11-19

### Added

- `Keyboard.main_pitch`, `Keyboard.add_root`, `Keyboard.key_region` [#92].
- `Sampler.filter` and `Filter` [#99].

### Changed

- `Channel.group` becomes a read-only property (modify event to change channel group).
- `PLItemBase.offsets` and its fields in `PlaylistEvent` are [float32](https://stackoverflow.com/a/74247360/)
  Thanks to `chrslg` from Stackoverflow and @jubabrut.
- `Track.height` returns an `str` of its percentage e.g. `100%`.
- `Instrument.plugin` and `Slot.plugin` return `_PluginBase` for unimplemented
  native plugins [#102].
- Reimplemented `EventTree` to use a list and got a 10+% perf boost in unit tests.

### Fixed

- `Channel.group` remained unitialised [#100].
- `Chanel.plugin` failed due to base class type parameter check [#101].

### Removed

- `Track.locked_height` as what this quantity stores is unknown to me yet.
- Use of fixture factories in unittests [#74].

[#74]: https://github.com/demberto/PyFLP/issues/74
[#92]: https://github.com/demberto/PyFLP/issues/92
[#99]: https://github.com/demberto/PyFLP/issues/99
[#100]: https://github.com/demberto/PyFLP/issues/100
[#101]: https://github.com/demberto/PyFLP/issues/101
[#102]: https://github.com/demberto/PyFLP/issues/102

## [2.0.0a5.post] - 2022-10-31

### Changed

- Upgrade `construct-typing` to 0.5.3.

## [2.0.0a5] - 2022-10-28

### Added

- Implementation for `Channel` and `Pattern` playlist items [#84].
- `FX.remove_dc`, `FX.trim`, `FX.fix_trim`, `FX.crossfade`,
  `FX.length`, `FX.normalize`, `FX.inverted`, `FX.start` [#55].
- Normalized linear values for certain properties, more user friendly to deal with.
  The required encode / decode is done at event level itself.
- `TimeStretching.time`, `TimeStretching.pitch`, `TimeStretching.multiplier` [#87].
- (Undiscovered) `MIDIControllerEvent`.
- `Delay.mod_x`, `Delay.mod_y`, `Delay.fat_mode` and `Delay.ping_pong` [#88].
- Improve enum performance by using `f-enum` library (`pyflp.parse` is 50% faster).
- `Time.gate`, `Time.shift` and `Time.full_porta` [#89].
- *Experimental* Python 3.11 support is back.
- A shit ton of flags in `VSTPlugin` and refactoring [#95].
- `WrapperEvent.page`, `WrapperEvent.height`, `WrapperEvent.width` [#93].
- `ItemModel.__setitem__` propagates back changes to owner event [#97].

### Changed

- `PlaylistItemBase.offsets` now returns start and end offsets.
- Use git commit for `construct-typing` which has fixed certain bugs.
- Rename `PlaylistItemBase` to `PLItemBase` and `PatternPlaylistItem` to `PatternPLItem`.
- Rename `Polyphony` members `is_mono` to `mono` and `is_porta` to `porta`.
- `NoModelsFound` also bases `LookupError` now.
- Compiled `VSTPluginEvent.STRUCT`.

### Fixed

- `EventTree.divide` fails to yield the only element [#90].
- `TrackID.Name` events were grouped instead of getting divided [#96].
- `PropBase.__set__` always raises `PropertyCannotBeSet` [#97].

### Removed

- `PlaylistItemBase.start_offset` and `PlaylistItemBase.end_offset`.
- Redundant exceptions `ExpectedValue`, `UnexpectedType`.
- Undiscovered `num_inputs`, `num_outputs` and `vst_number` from `VSTPlugin`.

[#55]: https://github.com/demberto/PyFLP/issues/55
[#84]: https://github.com/demberto/PyFLP/issues/84
[#87]: https://github.com/demberto/PyFLP/issues/87
[#88]: https://github.com/demberto/PyFLP/issues/88
[#89]: https://github.com/demberto/PyFLP/issues/89
[#90]: https://github.com/demberto/PyFLP/issues/90
[#93]: https://github.com/demberto/PyFLP/issues/93
[#95]: https://github.com/demberto/PyFLP/issues/95
[#96]: https://github.com/demberto/PyFLP/issues/96
[#97]: https://github.com/demberto/PyFLP/issues/97

## [2.0.0a4] - 2022-10-22

The way models were passed events has changed. I designed a new data structure
called `EventTree` (check `pyflp._events`) to allow the insertion and
deletion of events like a list while preserving the speed of a dict lookups.

Sounds *awfully* like `multidict` except that it doesn't allow mutable views.
`EventTree` knows its parents and any attempt to insert or delete an event
from it will also affect its parents *and vice-versa*. Took quite some to do.

`EventTree` will allow for insertion / removal of events when corresponding
descriptor setters / deleters (yet to implement) are invoked. This can allow
for wonderful things like creating new channels, moving inserts etc.

### Added

- A multidict with mutable dict view `EventTree`.
- PyPy 3.7+ support [#77].
- Slicing for ModelBase collections [#31].
- Fruity Center parser [#42].
- Dependency on `sortedcontainers` library for `EventTree`.
- Remaining and some new images for docstrings [#47].
- GUI locations of descriptors (w.r.t. FL 20.8.4) [#80].

### Changed

- Simplified some `__repr__` strings.
- Event IDs are all `EventEnum` members (better repr-strings).
- PyFLP is guaranteed to be not thread-safe.
- Moved up `Sampler.cut_group` to `_SamplerInstrument`.

### Fixed

- `ModelReprMixin`.

### Removed

- `Track.index` in favour of the redundant `Track.__index__`.
- `Track.items`. Iterate over a track, to get them now.
- Subclassing of protocol classes keeping [PEP544] in mind [#50].
- Models are no longer hashable as events were made unhashable previously.
- Commented out currently unimplemented `Channel.controllers`.

[#31]: https://github.com/demberto/PyFLP/issues/31
[#42]: https://github.com/demberto/PyFLP/discussions/42
[#47]: https://github.com/demberto/PyFLP/issues/47
[#50]: https://github.com/demberto/PyFLP/issues/50
[#77]: https://github.com/demberto/PyFLP/issues/77
[#80]: https://github.com/demberto/PyFLP/issues/80
[PEP544]: https://peps.python.org/pep-0544

## [2.0.0a3] - 2022-10-08

### Added

- 100% mypy tested *for all you mypy geeks*. It makes me play cat-and-mouse.
- `Automation` points and LFO, via [#29].

### Changed

- All `StructBaseEvent` classes overhauled to use the `construct` library.
- `EventBase.__len__` is now `EventBase.size`, a property.
- Shift all subclass event parsing to `PODEventBase`.
- Replace all uses of `bytesioex` with equivalents from `construct`.
- Struct definitions moved to `StructEventBase` itself.
- Enums used in structs directly now inherit from `construct_typed.EnumBase`.
- `LFO` renamed to `SamplerLFO` to be distinguishable from `AutomationLFO`.

### Fixed

- `InsertEQ` was't working [#46].
- Negative `FileFormat` weren't being read.
- Incorrect event size calculation in `StructEventBase` [#72].
- `Pattern.__repr__` failed for empty patterns.

### Removed

- `_StructMeta` (voodoo magic) and `StructBase` from `pyflp._events`.
- `SoundgoodizerMode`, `FruityFastDistKind`, `StereoEnhancerInvertPosition`,
  `StereoEnhancerEffectPosition` from `pyflp.plugin` in favour of equivalent
  string literals.
- Protocol subclassing of `EventBase` hierarchy.
- Faulty `EventBase.__hash__`.
- Python 3.11 support due to <https://github.com/timrid/construct-typing/issues/15>
- Incomplete support for `Sequence` in model collections.

[#29]: https://github.com/demberto/PyFLP/issues/29
[#46]: https://github.com/demberto/PyFLP/issues/46
[#72]: https://github.com/demberto/PyFLP/issues/72

## [2.0.0a2] - 2022-10-01

### Added

- `FX.clip`, `FX.fade_stereo`, `FX.freq_tilt`, `FX.pogo`, `FX.ringmod`,
  `FX.swap_stereo` & `FX.reverse` [#55].
- `TimeStretching.mode` and `StretchMode` [#56].
- `Playback.start_offset` [#57].
- `Content.declick_mode` and `DeclickMode` [#58].
- User guide and contibutor's guide.
- Official support for Python 3.11.
- Super basic `__repr__` for `StructBase` to ease debugging.
- `Envelope.amount`, `Envelope.synced`, `LFO.amount`,
  `LFO.attack`, `LFO.predelay` & `LFO.speed` [#69].

### Changed

- Moved `stretching` to `Sampler`, instruments don't have it.
- `Note.key` now returns a note name with octave [#66].
- A cleaner implementation of `MixerParamsEvent`.
- `Layer.__repr__` now shows the number of children also.
- Separated test assets into presets for better isolation of results [#6].
- Renamed `LFO.is_synced` to `LFO.synced` and `LFO.is_retrig` to `LFO.retring`.
- `StructBase` and `ListEventBase` are lazily evaluated now.
- Model collections are indexable by item names as well [#45].

### Fixed

- String are decoded as UTF16 when version is 11.5+ now [#65].
- `Insert.stereo_separation` docstring for maximum, minimum value.
- `U16TupleEvent.value` [#68].
- Minimum and maximum value docstrings for certain `FX` properties.
- `Sampler.pitch_shift` internal representation.

### Removed

- Images for individual FX properties as they were redundant.
- Redundant member `_SamplerInstrument.flags`.

[#6]: https://github.com/demberto/PyFLP/issues/6
[#45]: https://github.com/demberto/PyFLP/issues/45
[#55]: https://github.com/demberto/PyFLP/issues/55
[#56]: https://github.com/demberto/PyFLP/issues/56
[#57]: https://github.com/demberto/PyFLP/issues/57
[#58]: https://github.com/demberto/PyFLP/issues/58
[#65]: https://github.com/demberto/PyFLP/issues/65
[#66]: https://github.com/demberto/PyFLP/issues/66
[#68]: https://github.com/demberto/PyFLP/issues/68
[#69]: https://github.com/demberto/PyFLP/issues/69

## [2.0.0a1] - 2022-09-21

### Added

- `PlaylistItemBase.group` for `ChannelPlaylistItem` and `PatternPlaylistItem` [#36].
- More info in contributor's guide.
- VSCode Python extension configuration, recommended extensions and tasks.
- `ChannelRack.height` which tells the height of the channel rack in pixels.
- `Track[x]` returns `Track.items[x]`.
- `Patterns` warns when tried to be accessed with an index of 0.
- `Note.group`, a number which notes of the same group share [#28].
- `Note.slide` which indicates whether a note is a sliding note.
- Plugin wrapper properties to docs.
- A user guide section in docs.
- `Sampler.content`, `Layer.random` & `Layer.crossfade` [#24].
- `Playback.ping_pong_loop`.

### Changed

- `Pattern.notes` refactored into `Pattern.__iter__`.
- `Sampler.sample_path` returns `pathlib.Path` instead of `str` now [#41].
- `PluginID.Data` events get parsed during event collection itself.
- All models are now equatable and hashable.

### Fixed

- `Arrangement` parsing logic is incorrect [#32].
- `Track.color` returns `int` instead of `colour.Color` [#33].
- `_PlaylistItemStruct.track_index` should be 2 bytes [#36].
- Tracks don't get assigned playlist items [#37].
- KeyError when accessing `Track.content_locked` [#38].
- Channel type wasn't correctly detected at times [#40].
- `Arrangements.height` was actually `ChannelRack.height` [#43].
- TypeError when accessing `Insert.dock` [#44].
- `Pattern.note` and `Pattern.controllers` [#48].
- `Track.items` [#49]
- Certain properties of `Note` were interpreted incorrectly.
- `Slot.plugin` wasn't working at all (events, properties, repr) [#53].
- `FruitySend.send_to` was interepreted incorrectly.
- `Instrument.plugin` and `Slot.plugin` setter.
- `Playback.use_loop_points`.

### Removed

- `Arrangements.height`.

[#24]: https://github.com/demberto/PyFLP/issues/24
[#28]: https://github.com/demberto/PyFLP/issues/28
[#32]: https://github.com/demberto/PyFLP/issues/32
[#33]: https://github.com/demberto/PyFLP/issues/33
[#36]: https://github.com/demberto/PyFLP/issues/36
[#37]: https://github.com/demberto/PyFLP/issues/37
[#38]: https://github.com/demberto/PyFLP/issues/38
[#40]: https://github.com/demberto/PyFLP/issues/40
[#41]: https://github.com/demberto/PyFLP/issues/41
[#43]: https://github.com/demberto/PyFLP/issues/43
[#44]: https://github.com/demberto/PyFLP/issues/44
[#48]: https://github.com/demberto/PyFLP/issues/48
[#49]: https://github.com/demberto/PyFLP/issues/49
[#53]: https://github.com/demberto/PyFLP/issues/53

## [2.0.0a0] - 2022-09-14

PyFLP has been rewritten ✨

Highlights:

1. Richer events: Variable data events now parse their structure themselves.
   Fixed size events are categorized closely to the data they represent.
2. Lazy evaluation: Properties are evaluated as lazily as possible to prevent
   the use of private variables and keep them synced with event data.
3. Neatly organised models: Appropriate use of composition and subclassing.
4. Zero pre-parse field validation: Makes sense for an undocumented format.
5. Fully type hinted: Ensures strict adherence with pyright.
6. Simplified single-level module hierarchy to ease imports.
7. Docs now contain images for corresponding model types.

*The major version number bump indicates a breaking change, however I would highly
encourage you to upgrade to this version. **I WILL NOT BE MAINTAINING OLDER VERSIONS.***

## 1.1.2 - Unreleased

### Fixed

- [#9](https://github.com/demberto/PyFLP/pull/9), thanks to @zacanger.

## [1.1.1] - 2022-07-10

### Added

- Avoid mkdocs warnings in tox.

### Changed

- `_FLObject._save` always returns a list now.
- CI: Merge `dev` and `publish` workflows into one.

### Fixed

- [#8](https://github.com/demberto/PyFLP/issues/8).
- Type hints and type variables are much better.
- `FSoftClipper` property setter typo caused it to be set to zero.
- `ChannelParameters._save()` didn't return an event.

### Removed

- Wait action in CI workflow.
- `setup-cfg-fmt` pre-commit hook, [why?](https://github.com/asottile/setup-cfg-fmt/issues/147)

## [1.1.0] - 2022-05-29

### Added

- Support for Fruity Stereo Enhancer @@nickberry17
- Instructions for alternate methods to install PyFLP.

### Changed

- Improvements to CI

### Fixed

- Incorrect encoding used to dump UTF-16 strings in `_TextEvent`.
- [#4](https://github.com/demberto/PyFLP/issues/4).

### Removed

- `_FLObject.max_count`, `MaxInstancesError`, `test_flobject.py` and
  `_MaxInstancedFLObject`.
- Gitter links from README and room itself, due to inactivity.

## [1.0.1] - 2022-04-02

This update is more about QOL improvements, testing and refactoring. Few bugs
have been fixed as well, while Python 3.6 support has been deprecated.

### Added

- Adopted `bandit`.
- `_MaxInstancedFLObject`: `FLObject` with a limit on number of instances.
- GPL3 short license headers.
- Missing docs about `PatternNote` and `PatternController` events.
- Exceptions: `InvalidHeaderSizeError`, `InvalidMagicError` and `MaxInstancesError`.
- Import statements in submodules to simplify import process externally.
- Test validators and properties and project version setter.
- OTT plugin to test project to test VST plugins.

### Changed

- All use of `assert` has been replaced by exceptions (bandit: assert-used).
- Version links in changelog now show changes.
- LF line endings used and enforced everywhere.
- `ppq` field moved to `_FLObject` from `Playlist`.
- Much improved `tox.ini` and pre-commit configuration.
- Modules which aren't meant for external use are prefixed with a _.
- Simplified property declaration.

### Deprecated

- Python 3.6 support will be dropped in a future major release.

### Fixed

- All this time, `VSTPluginEvent` was never getting created/saved.
- Lint errors reported by flake8, pylint and bandit.
- Just realised `__setattr__` works only on instances 😅, came up with
  `_FLObjectMeta` which is the metaclass used by `_FLObject`.

### Removed

- Redundant `__repr__` from `PatternNote`.

## [1.0.0] - 2021-11-12

### **Highlights**

- The entire module hierarchy of PyFLP has been simplified.
- Internal/abstract base classes have bee renamed to start with _.
- `repr` for `_FLObject` subclasses.
- The way properties are handled is now completely changed.
- Data events get parsed by a `DataEvent` subclass.
- Way better testing, with a coverage of whooping 79%.
- `color` properties now return a `colour.Color` object.
- Almost everything has a docstring now, even enum members.
- PyFLP has adopted Contributor Covenant Code of Conduct v2.1.

### Added

- `__repr__()` for all `_FLObject` subclasses.
- `Channel.color`, `Insert.color` and `Pattern.color` now return `colour.Color`.
  This is implemented by `ColorEvent` (*which subclasses `DWordEvent`*).
- New event implementations for `ChannelFX.EventID` (`Cutoff`, `Fadein`, `Fadeout` and more).
- New event implementations for `Channel.EventID` (`ChannelTracking`,
  `ChannelLevels`, `ChannelLevelOffsets`, `ChannelPolyphony` and more).
- `Channel.cut_group` implementing `Channel.EventID.CutSelfCutBy`.
- Remote controllers (`RemoteController`). Accessible from `Project.controllers`.
- Saving for `VSTPlugin`.
- All enum members used by `FLObject` subclasses now have a docstring.
- Added links in docstrings to official FL Studio Manual wherever possible.
- `Parser.__build_event_store()` uses inner methods now to parse different kind of events; very helpful for the new `DataEvents`.
- Added support for pattern controller events (`PatternController`, `PatternControllerEvent` who implement `PatternEventID.Controllers`).
- Many attribute docstrings now include minimum, maximum and default values. **These limits are enforced by setters**.
- Added `.editorconfig`, *using CRLF line endings btw*.
- Added `test_parser.py` and `test_events.py`.
- `Parser.parse_zip` now accepts a `bytes` object for `zip_file` parameter.
- `Misc.registered` for `Misc.EventID.Registered`.

### Changed

- All `_FLObject` subclasses have been moved to parent `pyflp/` from `pyflp/flobject/` to ease import names.
- All `Event` subclasses have been moved in a single `event.py` and `event/` folder is removed.
- All event ID enum names are now inner classes of `_FLObject` subclasses.
- Constructor of `Project` has been simplified.
- `VSTPlugin`'s underlying event now supports saving, it has been refactored out of `_parse_data_event` also.
- `InsertParametersEvent` to replace the equivalent parsing in `Insert._parse_data_event`.
- The `TODO` *(deleted now)* has been changed to reflect the type of goals.
- `_FLObject.save` is now `_FLObject._save`.
- Some constants present in `utils.py` have been moved to `constants.py`.
- Docs include a brief summary of the underlying data event wherever applicable.
- Minor property name changes; made them more concise.
- Absolute imports are used everywhere now.

### Fixed

- `ChannelFXReverb` was not getting initialised.
- `InsertParamsEvent` was not getting initialised.
- Syntax is highlighted in the [docs](https://pyflp.rtfd.io/) as expected now.
- `FNotebook2` text parsing.
- `Insert.routing` returned `True` for all tracks.
- `Misc.start_date` and `Misc.work_time` parsing.

### Removed

- Any and all sort of logging, not useful anymore. Haven't seen any 3rd party
  Python library ever using it. Used `warnings` wherever necessary.
- `mypy`. Its useless tbh, I will use types as I see fit.
- Setters for all properties containing `_FLObject` (or any sort of a collection of them), *e.g. Arrangement.tracks*.

## [0.2.0]

### **Highlights**

- **PyFLP has passed the null test for a full project of mine (FL 20.7.2) 🥳**.
- This library uses code from [FLParser](https://github.com/monadgroup/FLParser),
  a GPL license project, PyFLP is now under GPL.
- API reference documentation is complete now.
- Few new events implemented for `Channel`.
- Refactored `FLObject` and `Plugin`.

#### `FLObject` refactoring

- `parseprop` is now `_parseprop`.
- All `_parseprop` delegates are now "protected" as well.
- `setprop` is now `_setprop`.

### Added

- `ChannelEvent.Delay` is implemented by `ChannelDelay` and `Channel.delay`.
- `Event.to_raw` and `Event.dump` now log when they are called.
- Exceptions `DataCorruptionDetected` and `OperationNotPermitted`.

### Fixed

- Can definitely say, all naming inconsistencies have been fixed.
- Fixed `TimeMarker` assign to `Arrangement` logic in `Parser`.
- Extraneous data dumped sometimes by `InsertSlotEvent.Plugin`, caused due to
  double dumping of same events.
- Empty pattern events, `PatternEvent.Name` and `PatternEvent.Color` don't get saved.

---

❗ These versions below don't work due to naming inconsistencies 😅, you will not find them 👇

## [0.1.2]

### Added

- More docs.
- Add some new properties/events to `Channel`.
- A sample empty FLP has been provided to allow running tests.
- All `FLObject` subclasses now have a basic `__repr__` method.

### Fixed

- Improve the GitHub workflow action, uploads to PyPI will not happen unless the test is passed.
- ~~Fix all naming inconsistencies caused due to migration to [`BytesIOEx`](https://github.com/demberto/BytesIOEx)~~ Not all.

### Known issues

Same as in 0.1.1

## [0.1.1]

~~The first version of PyFLP that works correctly 🥳~~ No, unfortunately

### **Highlights**

- Changed documentation from Sphinx to MkDocs.
- [FLPInfo](https://github.com/demberto/FLPInfo) is now a separate package.
- FLPInspect is now a separate package.
- PyFLP now uses [BytesIOEx](https://github.com/demberto/BytesIOEx/) as an external dependency.

### Fixed

- `ByteEvent`, `WordEvent` and `DWordEvent` now raise a `TypeError`.
  when they are initialised with the wrong size of data.
- Fix setup.cfg, project structure is now as expected, imports will work.
- [Docs](https://pyflp.rtfd.io/) are now up and running.

### Known issues

- Extraneous data dumped sometimes by `InsertSlotEvent.Plugin`, why this is caused is not known.

---

**❗ These versions below don't work because I didn't know how to configure `setup.cfg` properly 😅**

## 0.1.0

- `flpinspect` - An FLP Event Viewer made using Tkinter.
- `flpinfo` - A CLI utility to get basic information about an FLP.
- Switched to MIT License.

### Added

- Lots of changes, refactoring and code cleanup of `pyflp`.
- New docs.
- Changes to `README`.
- Adopted [`black`](https://github.com/psf/black) coding style.
- Added a `log_level` argument to `Parser`.
- `Project.create_zip` copies stock samples as well now.
- `Project.get_events` for getting just the events; they are not parsed.
  Read [docs](https://pyflp.rtfd.io) for more info about this.
- `Event` classes now have an `__eq__` and `__repr__` method.

### Fixed

- Tests don't give module import errors.
- `Pattern` event parsing.
- Initialise `_count` to 0, everytime `Parser` is initialised.
- `Project.create_zip` now works as intended.
- Overhauled logging.
- A lot of potential bugs in `FLObject` subclasses.

### Known issues

- `flpinfo` doesn't output correctly sometimes due to long strings.
- Extraneous data dumped sometimes by `InsertSlotEvent.Plugin`, why this is caused is not known.

[2.2.1]: https://github.com/demberto/PyFLP/compare/v2.2.0...v2.2.1
[2.2.0]: https://github.com/demberto/PyFLP/compare/v2.1.1...v2.2.0
[2.1.1]: https://github.com/demberto/PyFLP/compare/v2.1.0...v2.1.1
[2.1.0]: https://github.com/demberto/PyFLP/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/demberto/PyFLP/compare/v2.0.0a7.post0...v2.0.0
[2.0.0a7]: https://github.com/demberto/PyFLP/compare/v2.0.0a6...v2.0.0a7
[2.0.0a6]: https://github.com/demberto/PyFLP/compare/v2.0.0a5.post...v2.0.0a6
[2.0.0a5.post]: https://github.com/demberto/PyFLP/compare/v2.0.0a5...v2.0.0a5.post
[2.0.0a5]: https://github.com/demberto/PyFLP/compare/v2.0.0a4...v2.0.0a5
[2.0.0a4]: https://github.com/demberto/PyFLP/compare/v2.0.0a3...v2.0.0a4
[2.0.0a3]: https://github.com/demberto/PyFLP/compare/v2.0.0a2...v2.0.0a3
[2.0.0a2]: https://github.com/demberto/PyFLP/compare/v2.0.0a1...v2.0.0a2
[2.0.0a1]: https://github.com/demberto/PyFLP/compare/v2.0.0a0...v2.0.0a1
[2.0.0a0]: https://github.com/demberto/PyFLP/compare/v1.1.1...v2.0.0a0
[1.1.1]: https://github.com/demberto/PyFLP/compare/1.1.0...v1.1.1
[1.1.0]: https://github.com/demberto/PyFLP/compare/1.0.1...1.1.0
[1.0.1]: https://github.com/demberto/PyFLP/compare/1.0.0...1.0.1
[1.0.0]: https://github.com/demberto/PyFLP/compare/0.2.0...1.0.0
[0.2.0]: https://github.com/demberto/PyFLP/compare/0.1.2...0.2.0
[0.1.2]: https://github.com/demberto/PyFLP/compare/0.1.1...0.1.2
[0.1.1]: https://github.com/demberto/PyFLP/releases/tag/0.1.1
