"""Has Codex and Blender make HD units one after another, without supervision.

Run: python3 art/queue/run.py [--jobs 2] [unit ...]      all units of UNITS that are not finished
     python3 art/queue/run.py --revise [unit ...]          improve finished units as described in REVISE.md (buildings: REVISE_BUILDING.md)
                                                               and, if it exists, REVISE_<unit>.md
     python3 art/queue/run.py --status

`survivors` and `evolved` stand for all units of that side, `buildings` for the buildings of both, `fire` for explosions and debris,
`rest` for cursors, shots, screens and other leftovers.

Logs and reports: art/prototype/out/queue/<unit>.{log,report.txt}. A finished unit has a pack and a report ending in
"RESULT: OK"; to make it again, rename its report. Codex can only write to the folders of the units, not to src/ or
the original game files. The queue stops by itself when the Codex quota is used up; start it again later to continue.
"""
import os, re, shutil, signal, subprocess, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CODEX = "/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex"
OUT, HD = ROOT + "/art/prototype/out", ROOT + "/bin/HD"
LOGS, UNITS_PY = OUT + "/queue", ROOT + "/art/prototype/units"
TIMEOUT = 3 * 3600

UNITS = {   # pack name: MOBD number, kind
    "swat": (0x4C, "infantry"), "flamer": (0x19, "infantry"), "rpg_launcher": (0x3B, "infantry"),
    "sapper": (0x3F, "infantry"), "sniper": (0x47, "infantry"), "saboteur": (0x3E, "infantry"),
    "technician": (0x4E, "infantry"), "general": (0x15, "infantry"), "rifleman": (0x22, "infantry"),
    "atv": (0x01, "vehicle"), "atv_flamethrower": (0x18, "vehicle"), "autocannon_tank": (0x0B, "vehicle"),
    "anaconda_tank": (0x4D, "vehicle"), "barrage_craft": (0x02, "vehicle"), "oil_tanker": (0x49, "vehicle"),
    "mobile_derrick": (0x41, "vehicle"), "drillrig": (0x4B, "vehicle"), "mobile_outpost": (0x35, "vehicle"),
    "pickup": (0x36, "vehicle"), "dirtbike": (0x07, "vehicle"), "bomber": (0x53, "aircraft"),
}
EVOLVED = {
    "berserker": (0x05, "infantry"), "pyromaniac": (0x37, "infantry"), "shotgunner": (0x44, "infantry"),
    "rioter": (0x3A, "infantry"), "chieftan": (0x23, "infantry"), "vandal": (0x51, "infantry"),
    "mekanik": (0x29, "infantry"), "bazooka": (0x3C, "infantry"), "crazy_harry": (0x1F, "infantry"),
    "dire_wolf": (0x13, "beast"), "bike_sidecar": (0x46, "vehicle"), "monster_truck": (0x2F, "vehicle"),
    "giant_scorpion": (0x40, "beast"), "war_mastodon": (0x26, "beast"), "giant_beetle": (0x04, "beast"),
    "missile_crab": (0x10, "beast"), "mute_oil_tanker": (0x30, "vehicle"), "mute_mobile_derrick": (0x27, "vehicle"),
    "clanhall_wagon": (0x0E, "vehicle"), "mute_drillrig": (0x32, "vehicle"), "wasp": (0x52, "aircraft or beast"),
}
BUILDINGS = {   # pack name: MOBD number, side
    "outpost": (0x34, "Survivors"), "clanhall": (0x0D, "Evolved"), "machine_shop": (0x25, "Survivors"),
    "blacksmith": (0x08, "Evolved"), "power_station": (0x4A, "Survivors"), "mute_power_station": (0x31, "Evolved"),
    "beast_enclosure": (0x03, "Evolved"), "guard_tower": (0x43, "Survivors"), "machinegun_nest": (0x2B, "Evolved"),
    "cannon_tower": (0x0C, "Survivors"), "grapeshot_tower": (0x1D, "Evolved"), "missile_battery": (0x2C, "Survivors"),
    "rotary_cannon": (0x3D, "Evolved"), "research_lab": (0x39, "Survivors"), "alchemy_hall": (0x00, "Evolved"),
    "repair_bay": (0x38, "Survivors"), "menagerie": (0x2A, "Evolved"), "detention_center": (0x12, "Survivors"),
    "holding_pen": (0x20, "Evolved"), "tech_bunker": (0x09, "neutral"), "hut": (0x21, "neutral"),
}
EFFECTS = {"explosions": 0x16, "effects": 0x16, "debris": 0x45}   # what each pack holds is in BRIEF_EFFECTS.md
REST = {"cursors": (0x11, "interface"), "projectiles": (0x10, "effects"), "dire_wolf_death": (0x13, "beast"),     # BRIEF_REST.md
        "sidebar_extra": (0x0A, "interface"), "screens": (0x00, "interface")}
PACKS = {"screens": ["wait.hdm", "briefing_1.hdm", "briefing_2.hdm", "mission_pictures.hdm"]}      # all others: <unit>.hds
GROUPS = {"survivors": list(UNITS), "evolved": list(EVOLVED), "buildings": list(BUILDINGS),
          "fire": list(EFFECTS), "rest": list(REST)}
UNITS.update(EVOLVED)
# from the tech bunkers, they belong to whoever opens one
UNITS.update({"plasma_tank": (0x24, "vehicle"), "sentinel_droid": (0x42, "robot"), "mech": (0x28, "robot"), "gort": (0x1C, "robot")})
UNITS.update((name, (mobd, "effects")) for name, mobd in EFFECTS.items())
UNITS.update(REST)
UNITS.update((name, (mobd, "building")) for name, (mobd, _) in BUILDINGS.items())
# art/prototype/rifleman.py is the first rifleman and a library of other units: a second module of that name would hide it
SCRIPTS = {"rifleman": "rifleman_unit"}
stop, running = threading.Event(), set()
revise = "--revise" in sys.argv


def report(unit):
    try:
        return open("%s/%s.report.txt" % (LOGS, unit)).read().strip()
    except OSError:
        return ""


def finished(unit):
    packs = PACKS.get(unit, [unit + ".hds"])
    return report(unit).endswith("RESULT: OK") and all(os.path.exists("%s/%s" % (HD, p)) for p in packs)


def keep_old(unit):
    """Before a revision: puts the pack, its picture and its report aside, once."""
    n = 1
    while os.path.exists("%s/%s-v%d.hds" % (LOGS, unit, n)):
        n += 1
    design = ROOT + "/art/design/" + unit
    shutil.copy2("%s/%s.hds" % (HD, unit), "%s/%s-v%d.hds" % (LOGS, unit, n))
    shutil.copy2("%s/%s.py" % (UNITS_PY, SCRIPTS.get(unit, unit)), "%s/%s-v%d.py" % (LOGS, unit, n))
    shutil.copy2(design + "/check.jpg", "%s/%s-v%d.jpg" % (LOGS, unit, n))
    os.rename("%s/%s.report.txt" % (LOGS, unit), "%s/%s-v%d.report.txt" % (LOGS, unit, n))


def make(unit, attempt):
    mobd, kind = UNITS[unit]
    design = ROOT + "/art/design/" + unit
    os.makedirs(design, exist_ok=True)
    prompt = open(ROOT + "/art/queue/BRIEF.md").read() + (
        "\n## Your unit\n\nUnit: `%s` (%s, %s), MOBD 0x%02X. Repository: `%s`.\n" % (
            unit, "neutral" if unit in EFFECTS or unit in REST else BUILDINGS[unit][1] if unit in BUILDINGS else "Evolved" if unit in EVOLVED else "Survivors", kind, mobd, ROOT))
    if unit in BUILDINGS:
        prompt += "\n" + open(ROOT + "/art/queue/BRIEF_BUILDING.md").read()
    if unit in EFFECTS:
        prompt += "\n" + open(ROOT + "/art/queue/BRIEF_EFFECTS.md").read()
    if unit in REST:
        prompt += "\n" + open(ROOT + "/art/queue/BRIEF_REST.md").read()
    if revise:
        prompt += "\n" + open(ROOT + "/art/queue/REVISE%s.md" % ("_BUILDING" if unit in BUILDINGS else "")).read()
        if unit in EVOLVED and kind == "infantry":
            prompt += "\n" + open(ROOT + "/art/queue/WASTELAND_EVOLVED.md").read()
        elif unit in EVOLVED:
            prompt += "\n" + open(ROOT + "/art/queue/WASTELAND_EVOLVED_UNITS.md").read()
        elif unit in BUILDINGS and BUILDINGS[unit][1] == "Evolved":
            prompt += "\n" + open(ROOT + "/art/queue/WASTELAND_EVOLVED_BUILDINGS.md").read()
        own = ROOT + "/art/queue/REVISE_%s.md" % unit
        if os.path.exists(own):
            prompt += "\n" + open(own).read()
        if attempt:
            prompt += "\nAn earlier run of this revision did not finish. Continue from its files.\n"
    elif attempt or os.listdir(design):
        prompt += "An earlier run left files behind. Look at them first and continue from there instead of starting over.\n"
    path = "%s/%s.report.txt" % (LOGS, unit)
    if os.path.exists(path):
        os.replace(path, path + ".old")
    log_path = "%s/%s.log" % (LOGS, unit)
    with open(log_path, "a") as log:
        start = log.tell()
        p = subprocess.Popen([CODEX, "exec", "--ignore-user-config", "--skip-git-repo-check", "-s", "workspace-write",
                              "-C", design, "--add-dir", OUT, "--add-dir", HD, "--add-dir", UNITS_PY, "-o", path, "-"],
                             stdin=subprocess.PIPE, stdout=log, stderr=log, text=True, start_new_session=True)
        running.add(p)
        try:
            p.communicate(prompt, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGTERM)
            p.wait()
        running.discard(p)
    with open(log_path) as log:
        log.seek(start)
        tail = log.read()[-3000:]
    if not finished(unit) and re.search(r"usage limit|quota|rate limit", tail, re.I):
        print("Codex quota used up, stopping:", unit, flush=True)
        stop.set()


def worker(todo):
    while not stop.is_set():
        try:
            unit = todo.pop(0)
        except IndexError:
            return
        for attempt in range(2):
            t = time.time()
            print(time.strftime("%H:%M"), "start", unit, flush=True)
            make(unit, attempt)
            print(time.strftime("%H:%M"), "OK" if finished(unit) else "NOT FINISHED", unit,
                  "%d min" % ((time.time() - t) / 60), flush=True)
            if finished(unit) or stop.is_set():
                break


def quit_all(*_):
    for p in list(running):
        try:
            os.killpg(p.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    os._exit(1)


if __name__ == "__main__":
    args, jobs = sys.argv[1:], 1
    if "--status" in args:
        for u in UNITS:
            print("%-18s %s" % (u, "finished" if finished(u) else "not finished"))
        sys.exit()
    if "--jobs" in args:
        i = args.index("--jobs")
        jobs = int(args[i + 1])
        del args[i:i + 2]
    args = [u for a in args for u in GROUPS.get(a, [a])]
    os.makedirs(LOGS, exist_ok=True)
    os.makedirs(UNITS_PY, exist_ok=True)
    signal.signal(signal.SIGTERM, quit_all)
    signal.signal(signal.SIGINT, quit_all)
    if revise:
        args.remove("--revise")
        # a unit without a report is one whose revision was interrupted
        for u in args or UNITS:
            if finished(u):
                keep_old(u)
    todo = [u for u in (args or UNITS) if not finished(u)]
    threads = [threading.Thread(target=worker, args=(todo,)) for _ in range(jobs)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("finished:", sum(map(finished, UNITS)), "of", len(UNITS))
