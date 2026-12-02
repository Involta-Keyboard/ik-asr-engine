# smoke-tts — synthetic smoke set (NOT the ТЗ v1 dataset)

Six phrases synthesised by macOS `say` (Milena ru_RU, Samantha en_US), 16 kHz mono PCM.
Proves the pipeline end to end; TTS speech is far cleaner than real dictation, so its
numbers say nothing about model quality. The ТЗ v1 set (20 real recordings, p.13) goes
into `../v1/` with the same manifest format.

Includes the ТЗ pair test «с Романом» / «прочитал роман» (001/002).
Regenerate: `python3 make.py` in this folder (macOS).
