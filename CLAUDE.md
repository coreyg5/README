# CLAUDE.md: working notes (read at the start of every session)

Lessons learned from past sessions. At the end of each session, propose additions and add them only after the user approves.

## How the user likes to work
- Take no action without the user's confirmation, including commits, pushes, renders, installs and environment changes.
- No pop-up question menus (AskUserQuestion). Ask questions in plain text.
- Ask before using paid services (ElevenLabs, Higgsfield). Default to free, local tools.
- Workflow: script, then approval, then a low-res draft with contact sheets, then fixes, then the final render only after approval.
- Point out known weak spots honestly when delivering a draft.
- Make ONLY the changes the user asks for. Don't "improve" or move anything else on your own; suggest it instead.
- Send a push notification (PushNotification) whenever a task is done or you need the user's answer.

## Storytelling lessons
- Stories need real setups and payoffs. v1 of "The Last Fare" was rejected because the scenes didn't connect.
  Every twist must go back to something shown earlier (trunk loading, then the witness; radio off, then the radio back on).
- Write in second person. Label fiction on screen. Source every real statistic on screen.
- Default length is about 2 minutes: hook, stakes, escalation, twist, a viewer choice, then "Comment X or Y".

## Voices (Kokoro, local)
- Narrator: am_michael (speed 1.02). Characters: am_onyx (0.88, pitch 0.93).
- Broadcast or radio: am_adam with filter "radio". The user prefers male voices.

## Visual lessons
- Check that labels, stamps and counters never overlap characters, vehicles or the HUD. Use a dark backing panel if needed.
- Small story actions ("he looks away") must be exaggerated or labeled to read on a phone screen.
- Keep the text clear of the HUD (top) and the captions (y≈1395).
- Style: dark teal/navy noir, warm orange and red neon, rain, white round-faced characters.
- Keep every video authentic. The HUD (FARE/MILES/RISK counters) and the "FICTIONAL STORY" tag stay at the top
  of the screen (HUD y=118) for the whole video. Don't move them for platform safe zones: it looks fake.
- Platform safe zones only apply to the ending choice screen (title y=560, cards y=650, comment pill y=1210).

## Technical notes
- Pipeline: copy stories/last_fare/, edit script.json, then
  `python -m stories.last_fare.make voice | audio | previews | draft | final`.
- Check sheets: `python -m engine.contact <story module> <out.png> t1,t2,...`
- Final videos over 100 MB exceed GitHub's limit (ignored in .gitignore). Remind the user to download them.
- QA: confirm duration, loudness ≈ -14 LUFS, and run Whisper over the mix to check the dialogue is intelligible.
