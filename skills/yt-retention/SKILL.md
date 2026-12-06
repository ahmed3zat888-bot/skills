---
name: yt-retention
description: >-
  Read a YouTube Studio audience-retention export and find where viewers
  actually leave, then say what to change. Use for "why do people stop
  watching", "my retention is bad", a pasted retention chart or CSV, or "fix
  my pacing".
---

# yt-retention

The retention graph is the only honest feedback YouTube gives you. Almost nobody exports it.

```bash
python3 retention.py retention.csv --duration 600
python3 retention.py retention.csv --transcript transcript.srt
```

Getting the file: Studio -> a video -> Analytics -> Engagement -> the audience-retention chart ->
the download icon -> "Audience retention".

## Three different problems

- **HOOK LEAK** - what is lost in the first 30 seconds. Under 25% is healthy. This is always the
  first thing to fix and it is always the first fifteen seconds of script, never the edit.
- **CLIFFS** - single steep drops. A cliff is a moment: a topic change with no signposting, a
  sponsor read, a long setup. With `--transcript` the tool prints what was being said there, which
  is what makes the report actionable instead of interesting.
- **SLIDE** - the steady bleed across the middle. A flat slide is pacing. The fix is cutting, not
  rewriting.

## What to hand back

Name the single biggest leak and one change for it. Not a list of five. Then, only if asked, the
rest. And if the hook leak is healthy and the slide is flat, say the video is fine and the problem
is packaging - send them to `/yt-package`.

## Getting the curve through the connector

For the user's own video, the export step can be skipped:

1. `vidiq_user_channels` for the channel ID.
2. `vidiq_channel_analytics` with `report: "audience_retention"` and `filters: "video==VIDEO_ID"`.
   Save the rows as `retention.json`: a list of objects with `elapsedVideoTimeRatio` and
   `audienceWatchRatio`, or a list of `[position, watching]` pairs. Ratios on a 0-1 scale are
   converted to percent.
3. `vidiq_video_transcript` for the same video, saved as `transcript.txt`.
4. `python3 retention.py retention.json --transcript transcript.txt`

With a transcript and no `--duration`, the video length is taken from the end of the transcript, so
the cliffs are quoted without any extra input. Retention is private data: it only exists for a
channel the user has connected.

These tools belong to the vidIQ connector. Each call spends the user's vidIQ credits, so fetch what the task needs and say what you fetched. If no `vidiq_*` tools are available, ask the user to paste or export the data instead, as before.

## Language

Work in the language the video is spoken in, and reply to the user in the language they write in.
For an Arabic channel, write in Arabic, in the dialect the voice file shows (Egyptian, Gulf,
Levantine or Modern Standard); do not default to Modern Standard for a creator who speaks a dialect.
Arabic transcripts are quoted as written.

Run the tools from this skill's folder. Everything they need is in it.

## The gate

Nothing here publishes. This skill writes and you publish. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
