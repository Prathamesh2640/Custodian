# Custodian

Drive care for Windows. Custodian scans any local drive, explains what is taking space, and cleans
only what you approve. It has guard rails that stop it from touching Windows, program folders or your
personal folders.

![Dashboard with live drive gauges, activity charts and recommendations](docs/screenshots/dashboard.png)

| Cleanup results | Live scan progress |
|---|---|
| ![Cleanup results grouped by category](docs/screenshots/cleanup.png) | ![Scan in progress with live counters](docs/screenshots/scanning.png) |

![Toolbox and guide](docs/screenshots/guide.png)

## Features

| Page | What it does |
|---|---|
| **Home** | Drive gauges with one-click *Clean junk* and *What's using space?*, recommendations for your machine (low space, hibernation file, page file, Windows.old, WSL disks and more), and live CPU, memory and disk charts. |
| **Clean junk** | Temp folders, Windows Update cache, crash dumps, and browser, app and developer caches (npm, pip, uv, Gradle, Maven, NuGet, JetBrains...), for one or every user account. It also finds junk without a per-app list: web caches of any Chromium or Electron app, old app versions left by updaters, and superseded editor extensions. The whole-drive search adds `node_modules`, build output (`build`, `.next`, `target`, `.venv`, only next to their project file), `__pycache__`, test caches, dump files, unfinished downloads, Office lock files and macOS metadata. |
| **Space usage** | Which folders fill the drive, biggest first, as far down as you want to open. Look only. |
| **Large files** | The biggest files, with an optional "not modified for N days" filter. Sortable, and you can open a file before deciding. |
| **Duplicates** | Files with identical content (size, then a quick hash, then a full hash). Hard links and online-only cloud files are ignored. One-click "keep oldest" or "keep newest". |
| **Tools & guide** | 36 cleaning procedures, each with its risk, typical impact, steps and one-click actions: DISM component cleanup, hibernation, page file, restore points, Compact OS, Docker/WSL compaction and more. |
| **History** | Colour-coded log of every action, also saved to `%LOCALAPPDATA%\Custodian\logs`. |

**Always available:**
- **Stop** button (Esc) during any scan or clean.
- **Move to Recycle Bin** tick box: recoverable when ticked, frees space at once when not. The *Recycle Bin* row is skipped while it is ticked, because emptying is permanent.
- Keyboard shortcuts: Ctrl+1–7 switch pages, F5 scans.

## Guard rails

- Scanning is read-only. Deleting needs a confirmation that shows the total size, the mode, and every item marked *Review*.
  Permanently deleting personal files needs an extra "I understand" tick.
- Every path is checked again right before it is deleted:
  - Always refused: drive roots, `Windows`, `Program Files`, `ProgramData`, every account's profile and its
    Desktop/Documents/Downloads/AppData folders.
  - Refused at any depth: `System32`, `WinSxS`, `Installer`, `System Volume Information`, `Recovery`.
- Junctions and symlinks are never followed or removed. Any path that passes through one is refused.
- Deleting is limited to the drive that was scanned. Changing the drive clears the results.
  Network and optical drives are not offered.
- Caches of running apps (Chrome, VS Code, Gradle...) are blocked. This is checked again at clean time.
  If Windows cannot list the running apps, those caches are skipped.
- Automatic findings are limited to folder layouts only browser engines create, and to versions that a newer one has replaced.
- Temp and log folders keep files changed in the last 24 hours.
- Large files and duplicates are only removed if their size and timestamp still match the scan.
  At least one copy of every duplicate set is always kept, and it is compared byte for byte right before another copy is removed.
- Recycle Bin mode is refused on drives that have no Recycle Bin (USB sticks).
- Handles paths longer than 260 characters and read-only files. Runs as a single instance and keeps a crash log.

## Install

Download `Custodian-Setup-x.y.z.exe` from the [latest release](https://github.com/Prathamesh2640/Custodian/releases/latest)
and run it. The installer contains everything (no Python or anything else to install) and:

- installs to `Program Files\Custodian` (asks for administrator once);
- adds a Start menu entry and, if ticked, a desktop icon;
- if ticked, adds Custodian to `PATH`, so `custodian` works in a terminal and in Win+R;
- can be removed from *Settings > Apps*.

The app itself starts without admin rights. Click **Restart as administrator** in the sidebar to clean Windows
folders and other accounts, and to run system procedures.

> **"Windows protected your PC" when running the setup?** Releases are not code-signed yet (see *Code signing
> policy*), so Windows SmartScreen asks once for the downloaded setup. Click **More info → Run anyway**. The
> installed app opens without the warning. `SHA256SUMS.txt` on the release page lets you check the download.

## Build from source

Requires Windows and Python 3.12.

```bat
build.bat
```

Needs [Inno Setup 6](https://jrsoftware.org/isinfo.php) (`winget install JRSoftware.InnoSetup`). The script:
1. Creates `.venv` and installs `requirements.txt`.
2. Runs `tests\test_engine.py`. The build stops if any guard-rail test fails.
3. Builds the app folder `dist\Custodian` and checks it with `Custodian.exe --selftest`.
4. Produces `dist\Custodian-Setup-x.y.z.exe`. The version comes from `VERSION` in `src\main.py`.

Run from source instead:

```bat
.venv\Scripts\python src\main.py
```

### Project layout

```
src/
  main.py        window, pages, task runner
  engine.py      scanning, cleaning, guard rails (no Qt, fully testable)
  rules.py       what gets cleaned: paths, risk, locking apps, minimum age
  knowledge.py   procedures guide and machine recommendations
  monitor.py     live CPU / memory / disk readings (Windows APIs)
  theme.py       palette, type and style sheet
  widgets.py     storage bars, hazard-tape progress, sparklines, drive cards, dialogs
  make_icon.py   regenerates icon.ico (platter key logo)
tests/
  test_engine.py guard-rail and deletion checks
packaging/
  custodian.spec    PyInstaller build, with the unused parts of Qt left out
  installer.iss     Inno Setup installer: shortcuts, PATH, uninstall
```

To add a cleanup target, add a rule in `src/rules.py`. Every path a rule produces still has to pass the guard rails.

## Code signing policy

Custodian will use free open-source code signing from [SignPath Foundation](https://signpath.org).
Until the project is approved, release binaries are unsigned.

Once approved:
- Only builds made by this repository's GitHub Actions workflow, from a `v*` tag, are submitted for signing.
  Nothing built on a personal machine is signed.
- Each signing request needs manual approval by a maintainer.
- Every release lists its commit, and the workflow file shows exactly how the installer was built.

| Role | Members |
|---|---|
| Committers and reviewers | [Prathamesh2640](https://github.com/Prathamesh2640) |
| Approvers | [Prathamesh2640](https://github.com/Prathamesh2640) |

**Privacy:** Custodian does not send any data anywhere. It has no telemetry, update checks or network access.
Logs stay on your PC in `%LOCALAPPDATA%\Custodian\logs`.

**Enabling signing in CI:** once SignPath approves the project, set these on the GitHub repository:
- the secret `SIGNPATH_API_TOKEN`;
- the variable `SIGNPATH_ORGANIZATION_ID`;
- the variables `SIGNPATH_PROJECT_SLUG` and `SIGNPATH_POLICY_SLUG`, if they are not `Custodian` and `release-signing`.

The next tagged release is then signed automatically.
In the SignPath project, set the artifact configuration to a ZIP file containing `Custodian-Setup-*.exe`.

## License

[MIT](LICENSE)
