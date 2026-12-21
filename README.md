# PyFLP

PyFLP is an unofficial parser for [FL Studio](https://www.image-line.com/fl-studio/)
project and preset files written in Python.

> [!NOTE]
> **This is `pyflp-community`, a community-maintained continuation of
> [demberto/PyFLP](https://github.com/demberto/PyFLP).** Upstream has had no commits
> since 2023 (last release 2.2.1), while FL Studio 2024, 2025 and 2026 changed the file
> format enough that 2.2.1 silently misreads or fails on most new projects. This fork
> collects the fixes that were scattered across pull requests and forks, keeps them
> tested, and follows each FL Studio release. If upstream becomes active again, the
> intent is to merge everything back there.
>
> ```sh
> pip uninstall pyflp          # if installed: both provide the `pyflp` module
> pip install pyflp-community
> ```
>
> The import name is unchanged (`import pyflp`). Python 3.9–3.15.

## What changed in the community fork

- **FL Studio 2024–2026 projects parse again.** Event `0xAC` is an extended-ID escape
  (a u32 ID whose top nibble gives the payload width), not a DWORD; playlist records are
  32/60/80/88 bytes depending on the version; Python 3.12+ enum lookups work.
- **Fruity NoteBook 2** pages are read correctly (the length is a byte or `0xFF` + u32,
  not a VarInt); short notebooks no longer abort the whole parse.
- **Time markers** expose every action (loop, pause, start, recording, pattern length,
  key/scale…) and the piano roll key/scale (`scale_root`, `scale`).
- Mixer slots iterate on FL 25 projects whose inserts have no params entry.
- **VST3 state** (`VSTPlugin.vst3_state`), a **Fruity Slicer** model and full FL 25
  mixer params decoded by target id (2.4.0).
- FL 25 send levels, projects with more than 125 mixer inserts and `Controller.value`
  parse correctly (2.4.1).

Checked against the bundled FL 20.8 test project and real projects saved by FL Studio
24.1, 25.1 and 25.2 (24 files; not published, they are private work). FL 26 support
comes from a comparison with FL 26.2's own loader by Vidalnt. See the
[changelog](CHANGELOG.md) for details.

### Credits

The FL 2024–2026 work in this fork comes from people who published it upstream or in
their own forks:

- [@Vidalnt](https://github.com/Vidalnt) — extended event IDs, playlist record sizes and
  flags from FL's loader, pattern clip offsets and mute bit, VST marker 12
  ([Vidalnt/PyFLP](https://github.com/Vidalnt/PyFLP)), building on:
- [@icedream](https://github.com/icedream) — Python 3.12+ `EventEnum` lookup
  ([#207](https://github.com/demberto/PyFLP/pull/207));
- [@thereisnotime](https://github.com/thereisnotime) — diagnosis of event 172 in
  FL 2024+ files ([#208](https://github.com/demberto/PyFLP/pull/208));
- [@CryptoJones](https://github.com/CryptoJones) — 80-byte playlist records
  ([#205](https://github.com/demberto/PyFLP/pull/205));
- [@Rensykes](https://github.com/Rensykes) — Fruity NoteBook 2, time marker actions and
  key/scale markers, mixer slots ([#209](https://github.com/demberto/PyFLP/pull/209),
  [#210](https://github.com/demberto/PyFLP/pull/210));
- [@ashduino101](https://github.com/ashduino101) — Fruity Slicer model
  ([#158](https://github.com/demberto/PyFLP/pull/158));
- [@cesarr0s](https://github.com/cesarr0s) — VST wrapper marker 11 (FL Studio 24.1),
  FL 25.2.5 mixer test projects and fixes for send levels, max inserts and
  `Controller.value` ([#4](https://github.com/ByteBakehouseInc/PyFLP/pull/4),
  [#14](https://github.com/ByteBakehouseInc/PyFLP/pull/14),
  [#15](https://github.com/ByteBakehouseInc/PyFLP/pull/15),
  [#16](https://github.com/ByteBakehouseInc/PyFLP/pull/16),
  [#17](https://github.com/ByteBakehouseInc/PyFLP/pull/17)).

Other forks with FL 2024–2026 findings still being reviewed for inclusion:
[mrjoes/PyFLP](https://github.com/mrjoes/PyFLP),
[Meowrium/PyFLP](https://github.com/Meowrium/PyFLP),
[dawhubapp/PyFLP](https://github.com/dawhubapp/PyFLP). Thank you to
[@demberto](https://github.com/demberto) for PyFLP itself.

### Contributing

Issues and pull requests are welcome on
[ByteBakehouseInc/PyFLP](https://github.com/ByteBakehouseInc/PyFLP/issues). What helps most:
**small test projects saved by recent FL Studio versions** (an empty project, one with a
few playlist clips, markers, a mixer insert with effects) that can be published under
the repository's license — every format change so far was found because someone had a
file that failed.

<!-- SHIELDS -->
<!-- markdownlint-disable -->
<table>
  <colgroup>
    <col style="width: 10%;"/>
    <col style="width: 90%;"/>
  </colgroup>
  <tbody>
    <tr>
      <th>CI</th>
      <td>
        <a href="https://github.com/ByteBakehouseInc/PyFLP/actions/workflows/test.yml">
          <img alt="test" src="https://github.com/ByteBakehouseInc/PyFLP/actions/workflows/test.yml/badge.svg"/>
        </a>
        <a href="https://pyflp.readthedocs.io/en/latest/">
          <img alt="Upstream documentation" src="https://img.shields.io/readthedocs/pyflp/latest?logo=read-the-docs"/>
        </a>
      </td>
    </tr>
    <tr>
      <th>PyPI</th>
      <td>
        <a href="https://pypi.org/project/pyflp-community">
          <img alt="PyPI - Package Version" src="https://img.shields.io/pypi/v/pyflp-community"/>
        </a>
        <a href="https://pypi.org/project/pyflp-community">
          <img alt="PyPI - Supported Python Versions" src="https://img.shields.io/pypi/pyversions/pyflp-community?logo=python&amp;logoColor=white"/>
        </a>
        <a href="https://pypi.org/project/pyflp-community">
          <img alt="PyPI - Supported Implementations" src="https://img.shields.io/pypi/implementation/pyflp-community"/>
        </a>
        <a href="https://pypi.org/project/pyflp-community">
          <img alt="PyPI - Wheel" src="https://img.shields.io/pypi/wheel/pyflp-community"/>
        </a>
      </td>
    </tr>
    <tr>
      <th>Activity</th>
      <td>
        <a href="https://github.com/ByteBakehouseInc/PyFLP/commits/master">
          <img alt="Last commit" src="https://img.shields.io/github/last-commit/ByteBakehouseInc/PyFLP"/>
        </a>
        <a href="https://pypistats.org/packages/pyflp-community">
          <img alt="PyPI - Downloads" src="https://img.shields.io/pypi/dm/pyflp-community"/>
        </a>
      </td>
    </tr>
    <tr>
      <th>QA</th>
      <td>
        <a href="http://mypy-lang.org/">
          <img alt="Checked with mypy" src="http://www.mypy-lang.org/static/mypy_badge.svg">
        </a>
        <a href="https://github.com/pre-commit/pre-commit">
          <img alt="pre-commit" src="https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit&amp;logoColor=white"/>
        </a>
        <a href="https://github.com/PyCQA/bandit">
          <img alt="Security Status" src="https://img.shields.io/badge/security-bandit-yellow.svg"/>
        </a>
      </td>
    </tr>
    <tr>
      <th>Other</th>
      <td>
        <a href="https://github.com/ByteBakehouseInc/PyFLP/blob/master/LICENSE">
          <img alt="License" src="https://img.shields.io/github/license/ByteBakehouseInc/PyFLP"/>
        </a>
        <img alt="GitHub top language" src="https://img.shields.io/github/languages/top/ByteBakehouseInc/PyFLP"/>
        <a href="https://github.com/psf/black">
          <img alt="Code Style: Black" src="https://img.shields.io/badge/code%20style-black-black"/>
        </a>
        <a href="https://github.com/ByteBakehouseInc/PyFLP/blob/master/CODE_OF_CONDUCT.md">
          <img alt="covenant" src="https://img.shields.io/badge/Contributor%20Covenant-2.1-4baaaa.svg"/>
        </a>
      </td>
    </tr>
  </tbody>
</table>
<!-- markdownlint-restore -->

From a very general point-of-view, this is the state of what is currently
implemented. Click on a link to go to the documentation for that feature; the
API reference is hosted from the upstream docs and applies unchanged to this fork.

<!-- FEATURE TABLE -->
| Group | Features |
| --- | --- |
| [Arrangements](https://pyflp.readthedocs.io/en/latest/reference/arrangements.html) | [🎼 Playlist](https://pyflp.readthedocs.io/en/latest/reference/arrangements.html#playlist), [🎞️ Tracks](https://pyflp.readthedocs.io/en/latest/reference/arrangements.html#track) |
| [Channel Rack](https://pyflp.readthedocs.io/en/latest/reference/channels.html) | [📈 Automations](https://pyflp.readthedocs.io/en/latest/reference/channels.html#pyflp.channel.Automation), [🎹 Instruments](https://pyflp.readthedocs.io/en/latest/reference/channels.html#pyflp.channel.Instrument), [📚 Layer](https://pyflp.readthedocs.io/en/latest/reference/channels.html#pyflp.channel.Layer), [📁 Sampler](https://pyflp.readthedocs.io/en/latest/reference/channels.html#pyflp.channel.Sampler) |
| [Mixer](https://pyflp.readthedocs.io/en/latest/reference/mixer.html) | [🎚️ Inserts](https://pyflp.readthedocs.io/en/latest/reference/mixer.html#pyflp.mixer.Insert), [🎰 Effect slots](https://pyflp.readthedocs.io/en/latest/reference/mixer.html#pyflp.mixer.Slot) |
| [Patterns](https://pyflp.readthedocs.io/en/latest/reference/patterns.html) | [🎛 Controllers](https://pyflp.readthedocs.io/en/latest/reference/patterns.html#pyflp.pattern.Controller), [🎵 Notes](https://pyflp.readthedocs.io/en/latest/reference/patterns.html#pyflp.pattern.Note), [🚩 Timemarkers](https://pyflp.readthedocs.io/en/latest/reference/timemarkers.html) |
| [Plugins](https://pyflp.readthedocs.io/en/latest/reference/plugins.html) | Native — 8 effects, 1 synth; [VST 2/3](https://pyflp.readthedocs.io/en/latest/reference/plugins.html#pyflp.plugin.VSTPlugin) |
| [Project](https://pyflp.readthedocs.io/en/latest/reference/project.html) | Settings and song metadata |

## ⏬ Installation

CPython 3.9–3.15 / PyPy required.

```sh
pip uninstall pyflp          # if installed: both packages provide the `pyflp` module
python -m pip install -U pyflp-community
```

The import name is unchanged (`import pyflp`).

## ▶ Usage

[Load](https://pyflp.readthedocs.io/en/latest/reference.html#pyflp.parse) a project file:

```py
import pyflp
project = pyflp.parse("/path/to/parse.flp")
```

> If you get any sort of errors or warnings while doing this, please open an
> [issue](https://github.com/ByteBakehouseInc/PyFLP/issues). A small `.flp` that
> fails to parse is the most useful report.

[Save](https://pyflp.readthedocs.io/en/latest/reference.html#pyflp.save) the project:

```py
pyflp.save(project, "/path/to/save.flp")
```

> It is advised to do a backup of your projects before doing any changes.
> It is also recommended to open the modified project in FL Studio to ensure
> that it works as intended.

Check the [reference](https://pyflp.rtfd.io/en/latest/reference.html) for a
complete list of useable features.

## 🙏 Acknowledgements

- Monad.FLParser: <https://github.com/monadgroup/FLParser>
- FLPEdit (repo deleted by [author](https://github.com/roadcrewworker))

## ✨ Contributors

<!-- ALL-CONTRIBUTORS-BADGE:START - Do not remove or modify this section -->
![All Contributors](https://img.shields.io/badge/all_contributors-3-orange.svg?style=flat-square)
<!-- ALL-CONTRIBUTORS-BADGE:END -->

Thanks goes to these wonderful people:

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<!-- prettier-ignore-start -->
<!-- markdownlint-disable -->
<table>
  <tbody>
    <tr>
      <td align="center"><a href="https://github.com/nickberry17"><img src="https://avatars.githubusercontent.com/u/18670565?v=4?s=50" width="50px;" alt=""/><br /><sub><b>nickberry17</b></sub></a><br /><a href="https://github.com/demberto/PyFLP/commits?author=nickberry17" title="Code">💻</a></td>
      <td align="center"><a href="https://github.com/zacanger"><img src="https://avatars.githubusercontent.com/u/12520493?v=4?s=50" width="50px;" alt=""/><br /><sub><b>zacanger</b></sub></a><br /><a href="https://github.com/demberto/PyFLP/issues?q=author%3Azacanger" title="Bug reports">🐛</a> <a href="https://github.com/demberto/PyFLP/commits?author=zacanger" title="Documentation">📖</a></td>
      <td align="center"><a href="https://github.com/ttaschke"><img src="https://avatars.githubusercontent.com/u/7067750?v=4?s=50" width="50px;" alt=""/><br /><sub><b>Tim</b></sub></a><br /><a href="https://github.com/demberto/PyFLP/commits?author=ttaschke" title="Documentation">📖</a> <a href="https://github.com/demberto/PyFLP/commits?author=ttaschke" title="Code">💻</a> <a href="#maintenance-ttaschke" title="Maintenance">🚧</a></td>
    </tr>
  </tbody>
</table>
<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->
<!-- ALL-CONTRIBUTORS-LIST:END -->

This project follows the [all-contributors](https://allcontributors.org/) specification.
Contributions of any kind are welcome!

See [Contributing](#contributing) above for what helps most.
The [upstream contributor's guide](https://pyflp.rtfd.io/en/latest/contributing.html)
still applies to the code base.

## 📧 Contact

Use [issues](https://github.com/ByteBakehouseInc/PyFLP/issues) for bugs and
[discussions](https://github.com/ByteBakehouseInc/PyFLP/discussions) for
questions. Please report upstream `pyflp` / upstream documentation problems
there too, or at [demberto/PyFLP](https://github.com/demberto/PyFLP).

## © License

The code in this project has been licensed under the
[GNU Public License v3](https://www.gnu.org/licenses/gpl-3.0.en.html).
