# Offline narration

Authored Romanian, German and English samples were rendered with Mihai, Thorsten and eSpeak respectively. The Windows workbench can open a WAV and play, pause, resume or stop it. Native transport calls passed on this workstation. [Voice configuration and waveform measurements](../reports/multilingual-narration.json)

The reader supplies Android TTS, offline voice selection and Piper support. The laboratory can render a selected paragraph, verse or chapter to WAV with an explicit Piper or eSpeak executable. Piper requires a model and matching ONNX JSON configuration. The lab records exact WAV frame ranges, rate, source-text hash, engine, model/configuration hashes and audio checksum in audio.sqlite. It generates output in a new private folder. Use python -m booklab.narration --help.

This workspace has Romanian Mihai and German Thorsten models. Voice identity and licensing depend on the exact model card. Raluca was not verified. Desktop testing rendered one verse with Thorsten at 22,050 Hz. Android native English TTS completed offline. The acoustic quality, pronunciation and real-device buffering await listening. A prospective distributor must check each voice card, training data terms and source edition permissions. [Piper runtime](https://github.com/OHF-Voice/piper1-gpl) · [Voice cards](https://huggingface.co/rhasspy/piper-voices)
