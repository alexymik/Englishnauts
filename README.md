# Englishnauts

Tools and research for an English translation of **Policenauts** (Konami, 1994) on the NEC PC-9821, and
for showing text at the same time as the voice acting.

The PC-98 version is voice *or* text: with voices on, many passages (voicemail, narration) show no text
at all, and ordinary lines only appear after the voice has finished. This project shows the text while
the voice plays, turns the pages to follow the voice, and reinserts translated text.

No game data is included. You need your own copy of the game.

## Status

| Area | State |
|---|---|
| Running the game in an emulator (RetroArch + NP2kai) | Works |
| Script extraction and decoding | Works for all scenes |
| Text during voices | Works with a patched NP2kai core |
| Page turns following the voice | Works, approximate timing |
| English text in game | Proof of concept: office scene, in memory only |
| Permanent patch to the CD image / game files | Not started |

## Repository layout

| Path | Contents |
|---|---|
| `tools/` | Python and shell tools: CD/disk image handling, script unpacking, text decoding, the in-memory translator and the debugger client |
| `play/` | RetroArch launchers and configs (`subs.sh` starts the game with subtitles enabled) |
| `patches/` | Changes to the NP2kai emulator: a command-file debugger and the voice/text hook |
| `docs/` | Technical notes; see [How the game chooses between voice and text](docs/voice-vs-text.md) |

## Requirements

- macOS or Linux, Python 3, RetroArch
- [NP2kai](https://github.com/AZO234/NP2kai) source (the patch is based on commit `5939e0c`)
- Your own PC-98 BIOS files, an NEC MS-DOS boot disk with CD-ROM drivers, and the Policenauts
  PC-98 CD-ROM and floppy

## Building the patched emulator core

```sh
git clone https://github.com/AZO234/NP2kai src/NP2kai
cd src/NP2kai && git checkout 5939e0c
git apply ../../patches/np2kai-np2trace.patch
cd sdl && make -f Makefile.libretro
```

## Playing with subtitles

```sh
play/subs.sh            # RetroArch with the patched core, voice + text enabled
```

Set the in-game option to voice. Voiced passages then show their text immediately, and pages turn
on their own as the voice plays. Clicking still advances the text at any time.

## Debugger

With `NP2TRACE_OUT` set (the launchers do this), the core reads commands from a file. `tools/dbg.sh`
sends them, for example `tools/dbg.sh "peek 37D3:4B18 2"`, `findx <hex>`, `subs`, or `pace 700 16`
to tune page timing.

## Legal

This is an unofficial fan project, not affiliated with Konami. It contains no game code, game
text, BIOS or operating system files.
