<p align="center">
  <img src="assets/logo.png" alt="LeprendiX logo" width="180">
</p>

<h1 align="center">LeprendiX</h1>

<p align="center">
  A desktop practice-management application with an optional mobile companion.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.1.5-blue" alt="Version 2.1.5">
  <a href="LICENSE.txt">
    <img src="https://img.shields.io/badge/license-CC%20BY--NC--ND%204.0-lightgrey" alt="CC BY-NC-ND 4.0 License">
  </a>
  <a href="https://wundpraxis-moedling.at/">
    <img src="https://img.shields.io/badge/website-wundpraxis--moedling.at-2c7a7b" alt="Wundpraxis Mödling website">
  </a>
</p>

LeprendiX brings patient records, service documentation, billing workflows, and
mobile-assisted contract capture together in one application. It is built for
local use in a practice and keeps its desktop data on the practice computer.

## Features

- Manage patient records, services, and archived patients.
- Prepare invoices and manage material-order documents.
- Use custom word and PDF documents for generation.
- The mobile Companion app features a offline check-in system for new patients.
- Use custom contracts that patients need to sign via a in-app sinnig process.
- Keep patient and configuration data under the practice's control with encrypted databases and login sequence.
- Teamup calender integration for auto-importing appointments.

The Companion app transfers data only when the user initiates a sync. See the
[Companion documentation](Companion/README.md) for its data handling and Android
installation details.

## Getting started

### Windows

Download the latest Windows release from
[GitHub Releases](https://github.com/qztq/LeprendiX/releases/latest). Extract or
run the provided package and start LeprendiX. The Install Wizard guides you through the initial setup.

### From source

Use Windows with Python 3.10 or later. Make sure the Python installation
includes Tcl/Tk, which provides the standard-library `tkinter` GUI module.

Install the desktop application's third-party packages:

```powershell
python -m pip install Flask geopy Pillow PyMuPDF python-docx qrcode requests
```

Then start the application from the project root:

```powershell
python start.py
```

### Package the Windows application

Install auto-py-to-exe:

```powershell
python -m pip install auto-py-to-exe
```

The project includes [exe_config.json](exe_config.json) with the PyInstaller
options and bundled files. All input paths are relative to the project root, so
run the packager from that directory:

```powershell
auto-py-to-exe --config exe_config.json
```

The configuration builds the GUI launcher `start.py` as a windowed,
one-directory application. You can also open auto-py-to-exe and load
`exe_config.json` from its configuration-file control.

### Build the Android Companion

The Android build uses Node.js 22 or later, Java 21, and Android SDK platform
36 with Build Tools 36.0.0. Capacitor Android, Capacitor Core, and the Capacitor
CLI are pinned to 8.6.0 in `package.json`; the Gradle wrapper is 8.14.3 and
Android Gradle Plugin is 8.13.0.

From the project root, install the locked npm dependencies and prepare the
Companion web assets:

```powershell
npm ci
npm run android:stage
```

The Android project is generated locally and is not included in source control.
Create it once, then synchronize the staged web app:

```powershell
npx cap add android
npx cap sync android
```

The Android preparation step installs the Companion's "Patienten erstellen"
home-screen widget into the generated project. If the app ID has changed,
Android treats it as a different app, so remove/re-add the app's widget from
the launcher after installing the new APK.

To create a debug APK, set the app version and Android version code manually,
then prepare and build:

```powershell
$versionName = "2.2.1"
$versionCode = [int](python scripts/release.py version-code $versionName)
npm run android:prepare -- --version-code $versionCode --version-name $versionName
.\android\gradlew.bat -p .\android assembleDebug
```

The Android `versionCode` reserves values 1–98 for release candidates and 99
for the final version. For example, `2.2.1-rc.1` has code `2020101`, while
`2.2.1` has code `2020199`. Use the same scheme for every Android build; the
Android project is not checked in, so calculate the value when preparing it.
The helper also calculates candidate codes:
`python scripts/release.py version-code 2.2.1-rc.1`.

The debug APK is written to
`android/app/build/outputs/apk/debug/app-debug.apk`. For release signing,
installation, and update requirements, see the complete
[Android Companion build guide](Companion/README.md).

## Publish a release

Update `version.txt` to a valid `X.Y.Z` version that is higher than the latest
published numbered release, then commit and push that change to the repository's
default branch. The workflow also rejects a version whose generated Android
`versionCode` would not increase. It builds all three release files and
publishes a GitHub Release with generated release notes automatically. Update
the version badge and Android version example in this README yourself. You can
also start the workflow manually from **GitHub → Actions → Build and publish
LeprendiX release → Run workflow**; the same checks apply.

To publish a release candidate, update `version.txt` on the `nightly` branch to
the upcoming stable version (for example `2.2.1`), then start **Actions →
Publish pre-release** on that branch and enter `2.2.1-rc.1`. RC numbers 1–98
are reserved for pre-releases; the final stable version receives slot 99, so it
can update an installed RC. The workflow signs the APK with the configured
release keystore and publishes all three assets as a GitHub pre-release.

The Android APK is signed with the configured release keystore. Repository
Actions secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`,
`ANDROID_KEY_ALIAS`, and `ANDROID_KEY_PASSWORD` must be set up before releasing.

The separate **Nightly build** workflow builds the `nightly` branch on each
push and every day at 02:00 UTC. It uploads Windows packages and a debug APK as
GitHub Actions artifacts for 14 days; it does not publish a GitHub Release.

## Project layout

| Path | Contents |
| --- | --- |
| `src/` | Desktop application modules |
| `assets/` | Shared application images and document template |
| `Companion/` | Mobile Companion web application and local server |
| `scripts/` | Companion staging, Android preparation, and release validation |
| `tests/` | Python unit tests |
| `android/` | Capacitor Android project |

## Data and privacy

LeprendiX is designed for local practice use. The desktop database, configuration,
and patient documents are stored locally. The Companion app connects to the
desktop application on the local network; contracts and patient data remain on
the mobile device for offline use until an explicit sync is started. Back up
application and patient data regularly and protect access to the devices that
store it.

## License

See [LICENSE.txt](LICENSE.txt) for the license terms.

## Support

For bug reports, questions, or feature requests, use the
[GitHub issue tracker](https://github.com/qztq/LeprendiX/issues).

## Use of AI in LeprendiX

Ai was used to quickly generate a moderate part of code, especially the new versions. The original program was however entirely programmed by me.
