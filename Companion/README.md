# LeprendiX Companion (Android)

## Voraussetzungen

- Node.js 24 oder neuer
- Java Development Kit (JDK) 21
- Android SDK mit Plattform 36 und Build Tools 36.0.0
- Python 3 mit `npm`-Skripten ausführbar über den Befehl `python`
- Für Release-Updates: derselbe Android-Keystore und Schlüssel wie bei der
  bisherigen Release-APK

Die Android-Konfiguration verwendet Capacitor 9.2.1, Android Gradle Plugin
8.13.0 und den Gradle Wrapper 8.14.3. Die App-ID lautet
`com.leprendix.android`; als Mindestversion ist Android API 24 festgelegt. Die
Paket-ID wird in `capacitor.config.json` über `appId` festgelegt und muss mit
der in der Google Play Console registrierten ID übereinstimmen.

## Debug-APK erstellen

Alle Befehle zunächst im Projektverzeichnis ausführen:

```powershell
npm ci
npm run android:stage

# Nur beim ersten Mal bzw. wenn der lokale Android-Ordner fehlt:
npx cap add android

npx cap sync android
$versionName = (Get-Content .\version.txt -Raw).Trim()
if (-not $versionName) { throw "version.txt ist leer" }
$versionCode = [int](python scripts/release.py version-code $versionName)
npm run android:prepare -- --version-code $versionCode --version-name $versionName
Set-Location android
.\gradlew.bat assembleDebug
```

`android:stage` kopiert die Companion-Webdateien nach `build/companion-web`.
`android:prepare` richtet das Companion-Widget und die nötigen Manifest-
Berechtigungen ein und setzt die Android-Version. Wenn sich die App-ID ändert,
behandelt Android die App als neue Anwendung; vorhandene Widget-Platzierungen
müssen danach im Launcher neu hinzugefügt werden. Der `versionCode` wird nach
demselben Schema wie im Release-Workflow mit `scripts/release.py` berechnet.

Die Debug-APK befindet sich nach dem Build unter
`android/app/build/outputs/apk/debug/app-debug.apk`. Sie ist zum lokalen Testen
gedacht und kann keine installierte Release-APK ersetzen, wenn diese mit einem
anderen Schlüssel signiert ist.

## Release erstellen

Den kompletten Release (Windows Portable-ZIP, Windows-Installer und Android-APK)
erstellt `.github/workflows/release.yml`, sobald eine höhere `X.Y.Z`-Version in
`version.txt` auf den Standardbranch gepusht wird. Alternativ lässt sich der
Workflow in GitHub unter **Actions → Build and publish LeprendiX release →
Run workflow** starten. Er prüft die Version gegen das letzte veröffentlichte
nummerierte Release sowie den daraus berechneten Android-`versionCode` und
veröffentlicht anschließend alle drei Dateien mit generierten Releasenotes.
Versions-Badge und Versionsbeispiel in der README aktualisieren Sie manuell.

Für einen GitHub-Pre-Release starten Sie **Actions → Publish pre-release** auf
dem Branch `nightly` und geben eine Version wie `2.2.1-rc.1` ein. Die
`version.txt` auf diesem Branch muss dazu `2.2.1` enthalten. RC-Nummern 1–98
werden für Vorabversionen reserviert; die finale `2.2.1` erhält Code `2020199`
und kann danach als Update installiert werden. Eine Vorabversion wird mit
dem Release-Keystore signiert.

Der separate **Nightly build** erstellt bei Pushes auf den Branch `nightly`
und täglich um 02:00 UTC Test-Artefakte. Pull Requests in `nightly` durchlaufen
zusätzlich den Android-Debug-Build. Die Windows-Pakete und eine Debug-APK stehen
in den Nightly-Läufen für 14 Tage zum Download bereit. Die Nightly-APK ist nicht
mit dem Google-Play-Release-Schlüssel signiert und dient nicht als Update für
eine installierte Play-Store-Version.

Die Android-APK muss weiterhin mit demselben Keystore, Schlüsselalias und
Passwort wie die bisherige Release-App signiert werden. Dafür müssen die
Repository-Secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`,
`ANDROID_KEY_ALIAS` und `ANDROID_KEY_PASSWORD` eingerichtet sein. Ein lokaler
`assembleRelease`-Build ist ohne entsprechende Signierkonfiguration nicht als
installierbares Release-Update verwendbar.

Die APK darf ausschließlich von folgender Release-Adresse heruntergeladen werden:

<https://github.com/qztq/LeprendiX/releases/latest/download/LeprendiX_Mobile.apk>

## Verträge und Offline-Betrieb

- Vertrags-JSON-Dateien werden im Desktop-Installationsassistenten ausgewählt und
  unter `%LOCALAPPDATA%\LeprendiX\contracts` gespeichert, nicht im Repository.
- Die Companion-App erhält die Verträge bei einer Verbindung zum Praxis-PC über
  den QR-Code. Alternativ können die JSON-Dateien beim ersten Start direkt in der
  App importiert werden.
- Verträge und Patientendaten werden lokal auf dem Tablet gespeichert. Sie bleiben
  für die Offline-Nutzung verfügbar und werden erst nach ausdrücklichem Monats-Sync
  an die Hauptanwendung übertragen.
- Über **Admin → DGKP-Stammdaten** lassen sich Telefonnummer und handgezeichnete
  Materialbestellungs-Unterschrift direkt auf dem Tablet erfassen. Dafür muss das
  Tablet mit dem Praxis-PC verbunden sein. Die Einstellungen werden dort gespeichert;
  sie können weiterhin auch in der Desktop-Anwendung geändert werden.
- Bereits synchronisierte Patienten in der Dashboard-Liste können über das
  Drei-Punkte-Menü einzeln erneut an den Praxis-PC übertragen werden. Dabei wird
  der Stammdaten-Assistent nicht erneut geöffnet.
- Die E-Mail-Adresse ist optional und wird beim Sync in den Patientenstammdaten
  gespeichert. Bei Hausbesuchen wird das Kilometergeld stets auf den nächsten
  vollen Euro aufgerundet.
- Im Patienten-Assistenten kann die SV-Nummer übersprungen werden. Bei Auswahl
  der ÖGK ist zusätzlich das Gebiet Wien oder NÖ anzugeben; die E-Mail-Eingabe
  verwendet die Companion-Bildschirmtastatur statt der Android-Systemtastatur.
- APK-Updates werden höchstens monatlich geprüft. Android verlangt eine Bestätigung
  der Installation. Die App muss als Update über die vorhandene App installiert
  werden; nicht vorher deinstallieren. Android erhält die App-Daten beim Update,
  sofern Paket-ID und Signaturschlüssel gleich bleiben.

## Widget „Patienten erstellen“

Nach der Installation der Android-APK können Sie das Widget auf dem Samsung-
Startbildschirm hinzufügen: Startbildschirm gedrückt halten, **Widgets** öffnen,
**LeprendiX Companion** auswählen und das große Widget **Patienten erstellen**
auf den Startbildschirm ziehen. Ein Tippen darauf öffnet direkt den
Patienten-Assistenten. Das Widget ist Teil der Android-App und ist nicht in der
installierbaren Web-/PWA-Version verfügbar.
