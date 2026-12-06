---
name: yt-edit
description: >-
  Turn a raw recording's transcript into an edit decision list - dead air,
  filler cues and retakes, with timecodes. Use for "edit this", "cut the
  dead space", "tighten this video", "I rambled", or any request to shorten
  footage from a transcript.
---

# yt-edit

An edit decision list from a timestamped transcript. It prints the cuts. You apply them.

```bash
python3 deadair.py transcript.srt              # srt, vtt or whisper json
python3 deadair.py transcript.srt --floor 0.35 --json
```

No transcript yet? Ask for one, or produce one first - `whisper`, `faster-whisper`, or the caption
track YouTube generates on an unlisted upload all work. Do not guess at timings.

## What it finds

- **DEAD** - gaps longer than the floor, trimmed from the MIDDLE so both sides keep a breath.
  Cutting flush against speech is what makes a tightened take sound gasping.
- **FILLER** - cues that are nothing but "um", "so yeah", "basically".
- **REPEAT** - a sentence restarted. Compared against the last cue that was actually speech, not
  the literal previous cue, because most retakes have an "um" between the two attempts.

## What it will not do

It does not touch media. It has no opinion about your B-roll. A 40% cut on the report is a 40% cut
of SPEECH, and if the video has a long silent demo in it that number is wrong - check the report
against the footage before you trust the runtime at the bottom.

## Getting the transcript

Dead air can only be measured on a transcript with start AND end times: an `.srt`, `.vtt` or whisper
`.json` of the raw recording. Ask for that first.

For a video that is already published, `vidiq_video_transcript` returns `[m:ss] text` lines. Save
its output as `.txt` (or the whole result as `.json`) and `deadair.py` reads it, but those lines have
start times only: the report covers FILLER and REPEAT and says DEAD was skipped. Tell the user that
limit plainly instead of presenting a partial report as complete.

These tools belong to the vidIQ connector. Each call spends the user's vidIQ credits, so fetch what the task needs and say what you fetched. If no `vidiq_*` tools are available, ask the user to paste or export the data instead, as before.

## Language

Work in the language the video is spoken in, and reply to the user in the language they write in.
For an Arabic channel, write in Arabic, in the dialect the voice file shows (Egyptian, Gulf,
Levantine or Modern Standard); do not default to Modern Standard for a creator who speaks a dialect.
`deadair.py` recognises Arabic filler cues and restarts.

Run the tools from this skill's folder. Everything they need is in it.

## The gate

Nothing here publishes. This skill writes and you publish. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
