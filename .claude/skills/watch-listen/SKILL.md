---
name: watch-listen
description: Eyes and ears for creatives. Look at a static, watch a video (timed frames, cuts) and listen to it (speech transcript, silences, loudness) on this computer, offline. Use whenever the owner shares or asks about an image, Reel, Short, ad, voiceover or audio file, before QA of any video, and after rendering one ourselves.
---

# Watch and listen

Never judge a creative you have not opened. Nothing is uploaded; client files stay on this computer.

**Static or carousel:** open each image with Read at full size. No script needed.

**Video or audio file:**
```
python3 scripts/watch_listen.py FILE --out <scratchpad>/<name> --lang hi
```
1. `--lang`: `hi` for Hindi/Hinglish, `en` for English, other codes as needed. `auto` can guess wrong on mixed speech.
2. Read every `sheet_NN.jpg` it lists. Each frame's time is in the report.
3. Look closer where it matters: `--start 0 --end 3 --every 0.25 --no-speech` for the hook, and the same around any cut or text that looks wrong.
4. Compare the two transcripts (raw and cleaned audio). Trust words both agree on. Where they differ, or a line says CHECK or the pass has a loop WARNING, call it uncertain. A high % is not proof: the engine invents words over music and noise.
5. True peak above 0 dBFS means the sound can distort; say so. Read `waveform.png` if silences or loudness look odd.
6. Delete the output folder afterwards.

**Link (YouTube, Instagram and so on):** this script takes files only. Use the browser or the `video-analyzer` skill, and ask the owner before downloading.

**QA:** `qa-reviewer` cannot run commands. Run this first, then pass it the sheet paths and the transcript text.

## Say these limits when they matter
- Speech is heard. Music, tone of voice, accent, delivery and sound effects are not. Never claim a track "sounds good" or name a song.
- Speech times are approximate and can collapse on noisy audio (several lines at one time). Do not time captions from them without checking.
- Frames are samples. Something between two frames can be missed; go closer before saying a video is clean.
- Captions burned into the picture do not prove what was said. Compare them with the transcript.
- Do not feed the engine the words you expect. If it disagrees with another transcript, report the line as uncertain.

## Install
Once per computer. The script looks in `~/.local/share/watch-listen/` first (or the folder in `WATCH_LISTEN_DIR`), then for normally installed programs. Without whisper it still checks pictures, cuts, silences and loudness, and says speech was not checked.

- **Mac (Apple chip):** `brew install ffmpeg whisper-cpp`
- **Mac (Intel):** do not use brew, it pulls in LLVM and Rust. Take `ffmpeg` from the npm package `ffmpeg-static@5.3.0`, and build `whisper-cli` from github.com/ggml-org/whisper.cpp with `-DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DGGML_METAL=OFF`, target `whisper-cli`.
- **Windows:** `winget install Gyan.FFmpeg`, and `whisper-cli.exe` from the whisper.cpp releases page, on the PATH.
- **Linux or cloud:** `apt-get install ffmpeg`, and build `whisper-cli` as for Intel Mac.
- **Speech model, every computer:** put `ggml-large-v3-turbo-q5_0.bin` from huggingface.co/ggerganov/whisper.cpp in `~/.local/share/watch-listen/`.

Then run `python3 scripts/setup_check.py`.
