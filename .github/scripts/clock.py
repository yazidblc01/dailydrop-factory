"""The clock: stays awake on GitHub and starts each run at its exact minute (GitHub's own scheduler can be hours late or skip runs).
Runs about 5.5 hours, then starts the next clock. Any slot missed in the last 90 minutes is started late rather than skipped.
Each slot is started only once: before starting, it checks whether that workflow already has a run since the slot time."""
import json
import os
import subprocess
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Toronto")
# (Toronto time, workflow, inputs, weekdays Mon=0; None = every day)
# Dec 25 2026: 2 reels a day max on every platform (was 5): a 2-week test of fewer, better reels, judged Jan 9.
#   3:07 PM: GTA Evolution (engine/waited.py "afternoon"). 6:07 PM: A Vice City Story.
#   Saturday 4:07 PM: one stream clip, TikTok only (that day's GTA series skips TikTok).
SLOTS = [("15:07", "gta_waited.yml", {"format": "afternoon"}, None),
         ("16:07", "gta_waited.yml", {"format": "streamclip"}, {5}),
         ("18:07", "gta_waited.yml", {"format": "chat"}, None),
         ("18:47", "daily.yml", {"mode": "check"}, None)]
# the old 6:13 AM morning reel and the catch-up job are retired (nothing schedules them any more)
# one time only: (date, time, workflow, inputs)
ONCE = [("2026-12-30", "20:07", "gta_waited.yml", {"format": "afternoon"})]      # the 3:07 PM reel the stuck clock missed
PAUSE_UNTIL = datetime(2000, 1, 1, tzinfo=TZ)
PAUSED = set()
LATE_OK = timedelta(minutes=90)
SPIKES = False                             # Dec 25: off, an extra clip would break the 2 a day limit
SPIKE_EVERY = timedelta(minutes=20)        # the spike watch (.github/scripts/spike.py), 9 AM to 11:30 PM Toronto
SPIKE_FROM, SPIKE_TO = 9, 23.5
LIFE = timedelta(hours=5, minutes=30)


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True)


def runs_since(workflow, since):
    r = gh("run", "list", "--workflow", workflow, "--limit", "20", "--json", "createdAt,event")
    if r.returncode:
        print(r.stderr)
        return None
    out = []
    for x in json.loads(r.stdout):
        t = datetime.fromisoformat(x["createdAt"].replace("Z", "+00:00"))
        if t >= since:
            out.append(x)
    return out


def due(now):
    """Slots whose time passed less than LATE_OK ago (today or yesterday, for slots just after midnight)."""
    for day in (now.date() - timedelta(days=1), now.date()):
        for hm, wf, inputs, days in SLOTS:
            if days and day.weekday() not in days:
                continue
            h, m = map(int, hm.split(":"))
            at = datetime(day.year, day.month, day.day, h, m, tzinfo=TZ)
            if hm in PAUSED and at < PAUSE_UNTIL:
                continue
            if at <= now < at + LATE_OK:
                yield at, wf, inputs
    for day, hm, wf, inputs in ONCE:
        at = datetime.fromisoformat(f"{day}T{hm}").replace(tzinfo=TZ)
        if at <= now < at + LATE_OK:
            yield at, wf, inputs


def another_clock():
    """True when this clock is not needed: another one already runs. One started by hand or by the last clock gives that one a minute to end."""
    me, planned = int(os.environ.get("GITHUB_RUN_ID", 0)), os.environ.get("GITHUB_EVENT_NAME") == "schedule"
    if not planned:
        time.sleep(60)
    r = gh("run", "list", "--workflow", "clock.yml", "--limit", "15", "--json", "databaseId,status,createdAt")
    if r.returncode:
        print(r.stderr)
        return planned
    fresh = datetime.now(timezone.utc) - timedelta(minutes=10)
    for x in json.loads(r.stdout):
        if x["databaseId"] == me or x["status"] == "completed":
            continue
        new = datetime.fromisoformat(x["createdAt"].replace("Z", "+00:00")) > fresh
        if x["status"] == "in_progress" and (planned or x["databaseId"] < me):
            return True
        if x["status"] != "in_progress" and planned and new:      # one is about to start; an old waiting one is stuck and doesn't count
            return True
    return False


def fire(at, wf, inputs):
    since = at.astimezone(timezone.utc) - timedelta(minutes=2)
    have = runs_since(wf, since)
    if have is None:
        return False
    # a run started since the slot by the clock (workflow_dispatch) means this slot is done;
    # for daily.yml the check slots share the workflow, so only count runs started within 3 minutes of the slot
    if wf == "daily.yml":
        have = [x for x in have if datetime.fromisoformat(x["createdAt"].replace("Z", "+00:00")) < since + timedelta(minutes=5)
                and x["event"] == "workflow_dispatch"]
    else:
        have = [x for x in have if x["event"] == "workflow_dispatch"]
    if have:
        return True
    args = ["workflow", "run", wf]
    for k, v in inputs.items():
        args += ["-f", f"{k}={v}"]
    r = gh(*args)
    print(f"{datetime.now(TZ):%H:%M} start {wf} {inputs} for {at:%H:%M}: {'ok' if r.returncode == 0 else r.stderr.strip()}")
    return r.returncode == 0


def spike_watch(now):
    """A clip blowing up right now gets its own run (format=spike) instead of waiting for the next clip slot."""
    if not SPIKES or not SPIKE_FROM <= now.hour + now.minute / 60 <= SPIKE_TO:
        return
    try:
        import spike
        cid, why = spike.find(now)
    except Exception as e:
        print(f"{now:%H:%M} spike watch skipped: {str(e)[:160]}")
        return
    if not cid:
        print(f"{now:%H:%M} spike watch: {why}")
        return
    r = gh("workflow", "run", "gta_waited.yml", "-f", "format=spike", "-f", f"clip={cid}")
    print(f"{now:%H:%M} spike watch: started a run for {cid}: {'ok' if r.returncode == 0 else r.stderr.strip()}")


def main():
    start = datetime.now(TZ)
    print(f"clock up at {start:%Y-%m-%d %H:%M} Toronto")
    if another_clock():
        return print("another clock is already running, this one stops")
    done = set()
    last_spike = start - SPIKE_EVERY
    while datetime.now(TZ) - start < LIFE:
        now = datetime.now(TZ)
        if now - last_spike >= SPIKE_EVERY:
            last_spike = now
            spike_watch(now)
        for at, wf, inputs in due(now):
            key = (at.isoformat(), wf)
            if key not in done and fire(at, wf, inputs):
                done.add(key)
        time.sleep(30)
    r = gh("workflow", "run", "clock.yml")
    print("next clock started" if r.returncode == 0 else f"could not start the next clock: {r.stderr}")


if __name__ == "__main__":
    main()
