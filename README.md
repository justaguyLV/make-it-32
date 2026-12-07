# make-it-32

Take any Android app and produce a **32-bit (armeabi-v7a)** APK, using GitHub Actions only.

## Two modes

**1. Build from source** (`Build from source as 32-bit`) - works for any open-source Android project.
Give it a repo; it forces `armeabi-v7a` (Gradle ABI filters, `Application.mk`, `android.injected.build.abi`),
builds, strips any leftover 64-bit libs, signs and uploads the APK.

**2. Convert a prebuilt APK** (`Convert APK to 32-bit`) - strips 64-bit libs, aligns and re-signs.
Only works if the APK **already contains** `armeabi-v7a` libs (or has no native code at all).
If it only ships arm64 libs, a prebuilt APK can't be converted - use mode 1.

## Usage
Actions tab -> pick a workflow -> *Run workflow* -> fill the inputs -> download `apk-32bit` from the run
(or tick *publish_release*).

## Limits
- Re-signed with a throwaway key, so it can't update over the original app; uninstall the original first.
- Native code that assumes 64-bit pointers may fail to compile for 32-bit; the build log will show it.
- Only convert/redistribute apps you have the right to.
