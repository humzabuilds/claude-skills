#!/usr/bin/env python3
"""Claude Code Wrapped: read-only stats from your local Claude Code history.
Reads ~/.claude/projects/**/*.jsonl. Changes nothing, sends nothing. Writes wrapped-data.json + wrapped-data.js to the output folder."""
import os, sys, json, re, glob, collections, datetime as dt, argparse
ap = argparse.ArgumentParser()
ap.add_argument('--root', default=os.path.expanduser('~/.claude/projects'))
ap.add_argument('--out', default=os.path.expanduser('~/claude-code-wrapped'))
ap.add_argument('--year', default=str(dt.date.today().year))
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
LOCAL = dt.datetime.now().astimezone().tzinfo

AUTO = re.compile(r"^\s*(<[a-z_-]+[ >/]|EMPLOYEE-SHIFT|Caveat:|\[SYSTEM|This session is being continued|You are (a|an|the) |Base directory for this skill|Background \(from|Recording is done|Saved \d+ clips|Do exactly these steps)", re.I)
INTERRUPT = re.compile(r"^\[Request interrupted by user")
SWEAR = re.compile(r"\b(fuck\w*|shit\w*|damn\w*|wtf|bullshit|crap|hell no|goddamn\w*|ass(hole)?|bitch\w*)\b", re.I)
MSGID = re.compile(r'"id":"(msg_[^"]+)"')
USE = {k: re.compile(r'"%s":(\d+)' % k) for k in ('input_tokens','output_tokens','cache_creation_input_tokens','cache_read_input_tokens')}
tok = {}  # message id -> (sid, total, output); a reply is logged once per content block, so dedupe by id
TOOL = re.compile(r'"type":"tool_use","id":"([^"]+)","name":"([^"]+)"')
STOP = set("""a an the and or but if then so to of in on at for with from by is are was were be been it its this that these those i me my you your we our they them he she
do does did done not no yes ok okay just know right good sure even yeah going because think saying gonna everything thing things really actually
something anything want wanna gotta look still back more most much very only other into then them because make sure fucking fuck shit damn work working way time can could would should will what why how when where which who there here as up out about into than too also all any some
have has had get got make made let lets please now go like one two need want see use using im dont its thats youre ive ill""".split())
TOPICS = {  # generic buckets; the skill can rename them
 'Building features': r'\b(build|add|feature|create|implement|new page|component|endpoint)\b',
 'Fixing bugs': r'\b(bug|fix|broken|error|crash|failing|doesn.?t work|not working|issue)\b',
 'Tests': r'\b(test|tests|spec|pytest|jest|coverage)\b',
 'Shipping': r'\b(deploy|ship|merge|release|push|pr\b|pull request|vercel|prod)\b',
 'Design and UI': r'\b(design|ui|css|layout|style|color|font|mobile|screenshot)\b',
 'Data': r'\b(data|sql|database|query|csv|table|schema|migration)\b',
 'Writing': r'\b(write|draft|email|copy|post|script|doc|docs|readme|blog)\b',
 'Research': r'\b(research|find|search|look up|compare|analy[sz]e|investigate)\b',
 'AI agents': r'\b(agent|agents|subagent|skill|skills|prompt|mcp|workflow|automation)\b',
 'Refactoring': r'\b(refactor|clean ?up|rename|simplify|restructure)\b',
}
TOPICS = {k: re.compile(v, re.I) for k, v in TOPICS.items()}

seen_text = set(); tools = {}; tool_sid = {}; sess_msgs = collections.defaultdict(list)
days = collections.Counter(); hours = collections.Counter(); wd_hour = collections.Counter(); months = collections.Counter()
proj = collections.Counter(); topic = collections.Counter(); topic_month = collections.defaultdict(collections.Counter)
words = collections.Counter(); openers = collections.Counter(); opener_eg = {}
n = 0; dup = 0; interrupts = 0; swear_msgs = 0; night = 0; total_words = 0; first = last = None

files = glob.glob(a.root + '/**/*.jsonl', recursive=True)
for f in files:
    sub = '/subagents/' in f
    parts = os.path.relpath(f, a.root).split(os.sep)
    p = parts[0]
    sid = parts[1] if sub and len(parts) > 2 else os.path.basename(f)[:-6]
    try:
        fh = open(f, errors='ignore')
    except OSError:
        continue
    for line in fh:
        if '"tool_use"' in line:
            for tid, name in TOOL.findall(line): tools[tid] = name; tool_sid[tid] = sid
        if '"usage"' in line and '"type":"assistant"' in line:
            m = MSGID.search(line)
            if m:
                u = {k: int(r.search(line).group(1)) if r.search(line) else 0 for k, r in USE.items()}
                tok[m.group(1)] = (sid, sum(u.values()), u['output_tokens'], line.split('"timestamp":"',1)[1][:4] if '"timestamp":"' in line else '')
        if sub or '"type":"user"' not in line: continue
        try: d = json.loads(line)
        except Exception: continue
        if d.get('type') != 'user' or d.get('isMeta') or d.get('isSidechain'): continue
        if d.get('entrypoint') == 'sdk-cli': continue  # headless runs (claude -p) are scripts, not you
        o = d.get('origin')
        if isinstance(o, dict) and o.get('kind') != 'human': continue
        c = (d.get('message') or {}).get('content')
        if isinstance(c, list):
            c = ' '.join(x.get('text', '') for x in c if isinstance(x, dict) and x.get('type') == 'text')
        if not isinstance(c, str) or not c.strip(): continue
        ts = d.get('timestamp', '')
        if not ts.startswith(a.year): continue
        s = c.strip()
        if INTERRUPT.match(s): interrupts += 1; continue
        if AUTO.match(s): continue
        if s in seen_text: dup += 1; continue
        seen_text.add(s)
        t = dt.datetime.fromisoformat(ts.replace('Z', '+00:00')).astimezone(LOCAL)
        n += 1; first = min(first or t, t); last = max(last or t, t)
        days[t.date().isoformat()] += 1; hours[t.hour] += 1; wd_hour[(t.weekday(), t.hour)] += 1; months[t.strftime('%Y-%m')] += 1
        proj[p] += 1; sess_msgs[sid].append(t)
        if t.hour < 5: night += 1
        if SWEAR.search(s): swear_msgs += 1
        head = s[:600]
        for k, rx in TOPICS.items():
            if rx.search(head): topic[k] += 1; topic_month[k][t.strftime('%Y-%m')] += 1
        ws = re.findall(r"[a-z']+", head.lower()); total_words += len(s.split())
        for w in ws:
            w = w.replace("'", '')
            if len(w) > 2 and w not in STOP: words[w] += 1
        op = ' '.join(ws[:4])
        if len(ws) >= 3:
            openers[op] += 1; opener_eg.setdefault(op, s[:140])

# only tool calls from sessions where you typed at least one message (scheduled and automated runs left out)
tool_counts = collections.Counter(name for tid, name in tools.items() if tool_sid.get(tid) in sess_msgs)
bash = tool_counts.get('Bash', 0)
edits = sum(tool_counts.get(k, 0) for k in ('Edit', 'Write', 'MultiEdit', 'NotebookEdit'))
agents = sum(tool_counts.get(k, 0) for k in ('Agent', 'Task'))
web = sum(v for k, v in tool_counts.items() if 'Web' in k or 'navigate' in k)
sessions = len(sess_msgs)
def longest_run(ts):  # longest stretch with no gap over 45 minutes
    ts = sorted(ts); best = 0; start = ts[0]
    for x, y in zip(ts, ts[1:]):
        if (y - x).total_seconds() > 2700: start = y
        best = max(best, (y - start).total_seconds())
    return best / 3600
longest_h = round(max((longest_run(v) for v in sess_msgs.values()), default=0), 1)
# streak
ds = sorted(dt.date.fromisoformat(x) for x in days); best = cur = 1 if ds else 0
for i in range(1, len(ds)):
    cur = cur + 1 if (ds[i] - ds[i-1]).days == 1 else 1; best = max(best, cur)
busiest = days.most_common(1)[0] if days else ('', 0)
peak = hours.most_common(1)[0][0] if hours else 0
WD = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
wd = collections.Counter(); [wd.update({WD[k[0]]: v}) for k, v in wd_hour.items()]
avg_words = round(total_words / n, 1) if n else 0
# archetype: highest score wins
r = lambda x, y: x / y if y else 0
scores = {
 'The Foreman': r(agents, n) * 4,                    # hands work to helper agents
 'The Night Shift': r(night, n) * 4,                  # works midnight to 5 AM
 'The Perfectionist': r(interrupts, n) * 12,           # stops Claude to correct it
 'The Novelist': min(avg_words / 120, 1.5),            # writes long briefs
 'The Speedrunner': (1.2 if avg_words < 15 else 0) + r(n, max(len(days), 1)) / 200,
 'The Commander': r(bash, n) / 40,                     # lots of commands per message
}
arche = max(scores, key=scores.get)
DESC = {
 'The Foreman': "You don't do the work. You run the crew, check it, and send it back until it's right.",
 'The Night Shift': "Your best ideas show up after midnight. So does Claude.",
 'The Perfectionist': "You hit stop the second it drifts. Close enough is never enough.",
 'The Novelist': "Your prompts have chapters. Claude never wonders what you meant.",
 'The Speedrunner': "Short orders, fast loops. You type less and ship more.",
 'The Commander': "Claude runs the terminal for you, hundreds of commands at a time.",
}
# rising topic: biggest share gain from first half to second half of the range
mkeys = sorted(m for m in months if months[m] >= 100); half = len(mkeys) // 2 or 1
def share(k, ms): tot = sum(months[m] for m in ms) or 1; return sum(topic_month[k][m] for m in ms) / tot
rising = max(topic, key=lambda k: share(k, mkeys[half:]) - share(k, mkeys[:half])) if topic else ''
repeats = [{'opener': k, 'times': v, 'example': opener_eg[k]} for k, v in openers.most_common(80) if v >= 4 and not k.startswith(('http','www'))][:15]
word = next((w for w, _ in words.most_common(50)), '')
data = dict(
 year=a.year, range=[first.date().isoformat() if first else '', last.date().isoformat() if last else ''],
 messages=n, duplicates_skipped=dup, sessions=sessions, active_days=len(days), streak=best,
 months=sorted(months.items()), busiest_day=list(busiest), peak_hour=peak,
 weekday=dict(wd), heat=[[wd_hour[(d_, h)] for h in range(24)] for d_ in range(7)],
 night_messages=night, longest_session_hours=longest_h, avg_words=avg_words,
 interrupts=interrupts, swear_messages=swear_msgs, word_of_year=word, top_words=words.most_common(15),
 tokens=sum(t for sd,t,o,y in tok.values() if sd in sess_msgs and y==a.year), tokens_output=sum(o for sd,t,o,y in tok.values() if sd in sess_msgs and y==a.year), tokens_all_sessions=sum(t for sd,t,o,y in tok.values() if y==a.year),
 tools=dict(tool_counts.most_common(12)), commands=bash, file_edits=edits, agents=agents, web=web, tool_calls=sum(tool_counts.values()), tool_calls_all_sessions=len(tools),
 topics=topic.most_common(6), rising_topic=rising,
 archetype=arche, archetype_line=DESC[arche], archetype_scores={k: round(v, 3) for k, v in scores.items()},
 projects=proj.most_common(8), repeated_asks=repeats, files_read=len(files),
)
json.dump(data, open(os.path.join(a.out, 'wrapped-data.json'), 'w'), indent=1, default=str)
open(os.path.join(a.out, 'wrapped-data.js'), 'w').write('window.WRAPPED=' + json.dumps(data, default=str) + ';')
SHARE = ('year','range','messages','sessions','active_days','streak','months','busiest_day','peak_hour','heat','longest_session_hours',
 'interrupts','swear_messages','word_of_year','commands','tokens','tokens_output','file_edits','agents','topics','rising_topic','archetype','archetype_line')
share = {k: data[k] for k in SHARE}; share['word_count'] = words[word] if word else 0
open(os.path.join(a.out, 'wrapped-share.js'), 'w').write('window.WRAPPED=' + json.dumps(share, default=str) + ';')
print(json.dumps({k: data[k] for k in ('range', 'messages', 'sessions', 'active_days', 'busiest_day', 'peak_hour', 'commands', 'tool_calls', 'archetype', 'word_of_year', 'rising_topic')}, default=str))
