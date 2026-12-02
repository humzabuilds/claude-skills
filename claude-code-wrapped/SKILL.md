---
name: claude-code-wrapped
description: Build your Claude Code Wrapped from your real local history. Makes two things - a Spotify-Wrapped-style story to share (animated, 9:16, with a share card and an MP4) and a private report with real analytics, skills to build and a 2027 plan - then offers to post the share version for you. Use when the user says "claude code wrapped", "my wrapped", "year in review", or "recap my year with Claude".
---

# Claude Code Wrapped

Everything here runs on the user's Mac. Read only: never change, move or delete anything in `~/.claude`.

## 1. Count (script, not your context)
Run `python3 scripts/wrapped_stats.py --out ~/claude-code-wrapped` from this skill's folder. Never open the .jsonl files yourself; they can be gigabytes.
It counts only messages the user typed (scheduled tasks, headless `claude -p` runs, notifications and pasted system text are left out; repeats count once) and each tool call once by its id, subagents included. It writes `wrapped-data.json` and `wrapped-data.js` (private report) plus `wrapped-share.js` (share story: totals only, no projects, paths or message text).

Tell the user the date range it covered. If it starts recently, say why: Claude Code deletes chats older than `cleanupPeriodDays` (30 days by default). Offer to raise it in `~/.claude/settings.json` so next year's Wrapped has the whole year. Change it only on their yes.

## 2. Make it theirs (you write `~/claude-code-wrapped/wrapped-notes.js`)
Read `wrapped-data.json` (not the chats) plus the `repeated_asks` examples, then write:
```js
window.WRAPPED_NOTES = {
  top_asks: [["Plain name", count], ...],      // rename the script's topic buckets so they sound like this person; keep the counts
  prediction: "One line about their 2027, built from rising_topic and their numbers.",
  skill_ideas: [{title, why}, ...],             // 3 to 5, from repeated_asks: things they ask so often a skill should do it
  plan2027: [{title, why}, ...]                 // 3 to 5, each tied to one of their real numbers
};
```
Also write `~/claude-code-wrapped/wrapped-share-notes.js` for the share story: only `top_asks`, `prediction` and an optional one-line `roast`. Never copy skill_ideas, plan2027 or anything naming a project or person into it.
Rules: use only numbers from the data, never invent one; no percentiles or "top X%" (there is no data on other users); keep it warm and a little funny, never mean.

## 3. Render
- `bash scripts/render.sh ~/claude-code-wrapped`: slide PNGs, `share-card.png`, and the report.
- `python3 scripts/record_video.py ~/claude-code-wrapped`: `story-animated.mp4`, 1080x1920, ready for TikTok, Reels, Shorts and stories (needs `pip install playwright && playwright install chromium` and ffmpeg; skip it if they are missing and say so).
- Open `story.html` (share) and `report.html` (private) in their browser.

## 4. Two versions, never mixed
- **Share version** (`story.html`, `share-card.png`, `story-animated.mp4`): numbers, topics, personality, word of the year. No project names, file paths, message text or anything from the private report.
- **Private version** (`report.html`): projects, habits, repeated asks, skills to build, the 2027 plan. It never gets posted or uploaded.
Ask the user what they would rather keep off the share version, then put those slides in `hide` in `wrapped-share-notes.js` (ids: intro, totals, months, peak, busiest, word, asks, commands, roast, type, 2027, card). Suggest hiding `peak` if their working hours could say something about their job. For a video or screenshot of the private report, use `report.html?blur`: only the section titles stay readable.
Before sharing, look at every share slide yourself. If anything names a client, employer, person or private project, change it in `wrapped-notes.js` and render again.

## 5. Offer to post (only after asking)
1. Find how this user posts. Check your memory and CLAUDE.md for social accounts or a posting routine, your connected tools (MCP servers for X, LinkedIn, Instagram, Buffer and the like), and whether a browser you control is signed in to a social site.
2. If you found a route, show them the exact post: the file (`story-animated.mp4` or `share-card.png`), the account, and a caption you drafted, ending with #ClaudeCodeWrapped. Then ask: "Want me to post this now?"
3. Post only after a clear yes for that post on that account. One yes covers one post. Never post the private report.
4. If you found no route, open the folder with the files and give them the caption to copy.
