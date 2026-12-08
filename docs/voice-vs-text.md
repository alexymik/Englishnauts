# How Policenauts (PC-98) chooses between voice and text

This document describes the game's own logic. It covers how the scripts decide whether a passage is
spoken or shown as text, and the engine routines involved. The last section summarizes what the
`NP2_SUBS` emulator hook changes.

Addresses are `segment:offset` as seen at runtime in ITP.EXE. ITP.EXE is a Borland program with
VROOMM overlays, loaded at segment 1D6D; its data segment (DGROUP) is 37D3. Overlay segments can
change when overlays are swapped, so the hook matches code signatures instead of fixed segments.

## 1. The switch: system variable 0x804D, bit 4

| Item | Value |
|---|---|
| Variable | Script system variable `0x804D` (ids with bit 15 set are system variables) |
| Bit | Bit 4 (mask `0x10`): set = voice mode, clear = text mode |
| Live copy | Byte at `2EC8:00CD` (linear `0x2ED4D`); holds `0x10` in voice mode |
| Master copy | In EMS. `1D6D:4B45` copies it back over the live copy (`rep movsw` from the page frame), so a poke to the live byte alone gets reverted. |
| Effect of clearing both | The game runs in text mode: text is shown and no voices play. |

In voice mode the text is skipped, and in text mode the voices are skipped. The game has no mode
that does both.

## 2. Script encoding (the files under work/scripts)

- Bytecode and text are stored on disk with bits 3 and 7 of every byte swapped:
  `ram = (b & 0x77) | (b & 0x08) << 4 | (b & 0x80) >> 4` (the same transform undoes it).
- Statements are separated by `0x34`.
- A variable reference is a 16-bit id plus one byte: the low nibble is the bit width and the high
  nibble is the bit shift. So `4D 80 41` means "variable 0x804D, 1 bit, shifted by 4", which is the
  voice flag.
- Each scene has a bytecode block (`scNN_0_a001.bin`) and a text block (`scNN_1_2002.bin`). The
  text block is a run of zero-terminated Shift-JIS strings preceded by the header `78 56 34 12`.
  Print statements refer to strings by their offset in the text block.

## 3. How the scripts are written

The scripts test the voice flag 1190 times. 1108 of those tests use opcode `04` (if/else), in one
of two patterns:

**Ordinary dialogue: the voice goes in the "then" part, the else part is empty, and the text
follows the if.**

```
04 00 00 <else-label>  4D 80 41          if (voice mode)
   53 5E 78 75 <clip16> 00 F0 34           play voice clip <clip> (blocks until done)
<else-label>:                            else: (nothing)
0F 42 05 00 19 00 <textoff16> 34         print page 1   (always runs)
0F 42 05 00 19 00 <textoff16> 34         print page 2
...
```

Here the text is always printed. In voice mode the voice plays first, and the text appears only
after the clip has finished (see section 5).

**Voicemail, narration and similar: the text is in the else part.**

```
04 00 00 <else-label>  4D 80 41          if (voice mode)
   <play voice>
<else-label>:
   <print page 1> <print page 2> ...     else: text only
```

Here voice mode never shows the text at all. That's why the voicemail had no subtitles.

One clip usually covers several printed pages: the opening monologue and the Lorraine photo each
have 4–5 pages for one clip. Some pages are conditional (`27 <var> 0F 42 ...`, "if flag, print").

Opcode `04` is also used with other conditions that have real else parts. A patch therefore has to
check for the `4D 80 41` condition, not for opcode `04` alone.

## 4. Interpreter routines (overlay segment 49D3)

| Address | Role |
|---|---|
| `49D3:00DF` | Dispatcher: reads the opcode, looks it up in the table at `DS:01FE + op*10` (a far pointer plus 3 argument-spec words) and calls the handler. Handlers take an exec flag; 0 means parse only (skip). |
| `49D3:15AF` | Handler for if/else (ops `04`, `0A`, `1A`, `51`). |
| `49D3:1616` | Inside 15AF, just after the condition is evaluated (`AX`/`SI` hold the result). The caller's frame (`SS:BP+6/+8`) holds a far pointer to the script pc. |
| `49D3:1665` | Inside 15AF, where it computes whether the else part runs (`DI`). |
| `49D3:221A` | Handler for op `53` (system command or variable set). Argument `0x7578` with a type-6 value plays a voice clip through `2B0:2A`, which ends in the voice player. |
| `49D3:2013` | Handler for print (ops `0F`/`16`): `0F 42 <id16> 19 00 <textoff16>`. Id `0005` is a normal line; `0120`/`0168`/`01E0` are phone callers; `055D` is an event label. |

## 5. Voice playback

| Address | Role |
|---|---|
| `5153:0CE0` | Sends `clip \| F000` to the sound driver (`36F4:20`), then calls the player. |
| `5153:0D55` | Voice and lip-sync animation player. It starts the clip with driver commands (`0xFF00`, 3/4), then loops (around `0E6A`–`0EBE`) until the driver reports the end. A click can cut the clip short. At `0F88`/`0F94` it stops the stream with (-1, -2) and returns. |
| `36F4:52` → `4475:1071` | "Voice busy" check. Returns 1 while any of the DGROUP words `4A2E`, `4A30`, `4A32`, `4A34`, `559F`, `55A1`, `55AF`, `55B1` is nonzero, or byte `551A` == 4. Music doesn't affect it. |
| `36F4:2F` → `4475:0DA0` | Stream service: refills the playback buffer from the CD. It has to be called regularly while a clip plays. |
| `36F4:48` → `4475:10A8` | "Stream still loading" check. |
| `DS:559B` | Stream record of the playing clip: `+0x0E` dword = total bytes, `+0x1E` dword = bytes left to play. It counts down at about 11.9 KB/s and reaches 0 when the clip ends. |
| `DS:4B18` | Number of the last voice clip played. |

On the PC-98 the clips come out of the WSS (CS4231) DAC. The DAC streams constantly, even during
silence, so the hardware can't tell you when a clip ends; the busy check above is the only reliable
signal.

## 6. Text display and the click wait (overlay segment 45C6)

| Address | Role |
|---|---|
| `45C6:0F39` | Draws one page. Arguments: `[bp+6]` = id, `[bp+8]`/`[bp+0A]` = far pointer to the string (a working copy, not the script's text block). |
| `45C6:0F56` → `45C6:2598` | Before drawing, it loops `36F4:2F` (service the stream) until `36F4:48` reports that loading is done (the loop is at `25AD`–`25B9`). If a voice is still streaming, the page doesn't appear until the whole clip has been read from the CD. |
| `45C6:10A5` | After drawing: `lcall 350E:39`. If that returns 0, the routine enters the click wait. |
| `45C6:10B3` → `182D` → `0E43` | Click wait. Its loop also calls the stream service (`45C6:0E60`), so a voice keeps playing while the game waits for a click. |
| Advancing | A left mouse click advances the text. Return does not. |
| Line width | 52 half-width columns per line. The engine draws one more half-width character, garbled, at column 53 before it wraps. `＃Ｎ` (`81 94 82 6D`) is a line-break code that jumps to the end of the line. |

## 7. Order of events in the unmodified game

**Voice mode, ordinary line:**

1. if (voice) → op 53 → `5153:0D55` starts the clip and **blocks** until it ends.
2. print → `45C6:0F39` → the stream wait returns at once (the clip has finished) → the page is
   drawn → the game waits for a click.
3. Each further page of the same passage waits for a click. No voice plays during them.

The voice plays first and the text appears afterwards.

**Voice mode, voicemail or narration:** step 1 only. The else part (the text) is skipped.

**Text mode:** the then part (the voice) is skipped. The pages are drawn and each waits for a click.

## 8. What the NP2_SUBS hook changes

The hook is the custom core in `patches/np2kai-np2trace.patch` (`subs_step` in `np2trace.c`); the
game files are unchanged.

| Point | Change |
|---|---|
| `49D3:1616` | If the condition bytes are `4D 80 41` and true, the hook remembers the if/else frame. |
| `5153:0E68` | While such a frame is pending, the hook jumps to the player's cleanup (`0F94`, `SI = [2F2E]`). The clip keeps playing in the background, without blocking and without the stop command. |
| `49D3:1665` | For that frame the hook clears `DI`, so the else part (the text) runs as well. |
| `45C6:25B2` | While the hook's voice is playing, it skips the "stream still loading" wait, so the page appears immediately. The click wait keeps servicing the stream. |
| Page pacing | At voice start the hook searches physical memory for `53 5E 78 75 <clip> 00 F0 34 0F 42` and lists the prints that follow (conditional pages are skipped). It finds the text block via the next `78 56 34 12` header, measures the page lengths (Japanese character = 2, ASCII = 1, `＃x` codes = 0, +16 per page), and sends a left click when `1 − left/total` (plus a lead of 700 ms) passes the end of each page's share. |
| End of clip | When the busy check goes idle, the hook sends one more click. |
| Tuning | Debugger command `pace LEAD_MS [ALLOWANCE]`; event log in `trace/live/subs.log`. |

Known limits:

- Page timing is estimated from text length, not from the audio, so it can drift.
- After the English translation is loaded, the lengths are measured on the English text.
- Clips split into several lip-sync segments may play only their first segment.
