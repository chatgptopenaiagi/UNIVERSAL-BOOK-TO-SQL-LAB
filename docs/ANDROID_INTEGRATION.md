# Android build and acceptance

The test APK is `artifacts/android-test/Free-Bible-Reader-0.4.2-rc.1-Complete-UBSL-Test.apk`. Its package is `com.freebiblereader.complete.regenesis`, version code 404, minimum API 26 and target API 36. It carries arm64-v8a and x86_64 libraries and a verified APK v2 development signature. The build used the rights-cleared project's offline Gradle setup, staged application sources and prepared native Piper inputs. The native voice libraries were reused. The development signature can differ from an existing reader installation. [Upstream build](https://github.com/chatgptopenaiagi/Free-Bible-Reader/blob/regenesis/rights-cleared/docs/ANDROID-BUILD.md)

The independent acceptance APK lives alongside the app. Its Java instrumentation invokes the installed reader and the actual document picker. Python assertions run with the app's own database environment. Source is under `tests/android`. The staging/build procedure is in `scripts/Build-ReaderAcceptance.ps1`. The emulator ran API 37 x86_64, with Wi-Fi and mobile data disabled. After a process restart the entire ordered verse digest matched. Local TTS returned playback completion. [Device measurements](../reports/android-runtime.json)

## Vivo V50 Lite 5G manual acceptance

1. Use a separate test profile or spare device with sufficient free storage for the APK, selected database and its imported copy. Record Android release, ABI, reader build and signing identity. Preserve the existing installation and profile.
2. Transfer the verified reader SQLite file through USB. Compare its SHA-256 with checksums.sha256 in the desktop edition folder. Disconnect the network and enable airplane mode.
3. In the rights-cleared reader open Import Bible. Select the file with the system picker, choose engwebp, inspect the English title and public-domain notice, and confirm the preview. Record the displayed counts and import outcome.
4. Open Genesis 1, Psalm 23, Matthew 1, John 3 and Revelation 22. Compare their first and last displayed passages against the same publisher snapshot. Search for beginning. Change edition and return.
5. Bookmark a verse, add a test highlight and note, then reopen the app. Verify that the edition, search and test annotations persist independently of another installed edition. Repeat a guided import to examine the duplicate handling before confirming.
6. Select an installed offline voice and play a passage. Test pause, resume, stop and speed. Record the provider, voice, audible result and any missing controls. Repeat for installed Romanian or German models if present.

Physical ARM64 execution, human listening and the phone-specific duplicate/update and low-storage paths await a real test. The supplied APK and emulator result identify exactly which build to compare.
