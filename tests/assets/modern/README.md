# Modern project fixtures

Projects in this folder were authored for the PyFLP community test suite and
are distributed under the repository's GPL-3.0 license. They contain no
samples, no personal data and no third-party content.

- `FL 25.2.5 empty.flp`: empty FL Studio 25.2.5 project (one default Sampler
  channel, 18 mixer blocks, empty arrangement).
- `FL 25.2.5 200 inserts.flp`: FL Studio 25.2.5 project with 200 mixer inserts,
  insert 150 at 125% volume and insert 200 at 69%. Authored by @cesarr0s.
- `FL 25.2.5 features.flp`: FL Studio 25.2.5 project used by
  `tests/test_modern.py`:
  - two Sampler channels and an Automation channel with envelope points;
  - a pattern with notes and a piano roll key/scale marker (C# natural minor);
  - an arrangement with Start, 3/4 time signature, text marker and key/scale
    marker events;
  - named tracks with a trimmed pattern clip, an audio clip, an automation clip
    and a muted pattern clip;
  - a mixer insert (`Effects`) with Fruity NoteBook 2 (short and long page),
    Fruity Balance and Fruity Soft Clipper (disabled).
- `FL 25.2.5 mixer.flp`: FL Studio 25.2.5 project used by `tests/test_modern.py`,
  authored by @cesarr0s. Inserts are named after what was set in FL Studio:
  - three inserts with changed volumes (84%, 103% and 46%);
  - two inserts with Distructor in the first slot, one off and one on;
  - an insert routed to insert 6 at 63% and one routed to Master at 66%.
