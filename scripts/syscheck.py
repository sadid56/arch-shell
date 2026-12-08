"""Read-only Arch health overview for interactive use."""
import argparse
import csv
import datetime as dt
import io
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

parser = argparse.ArgumentParser(prog="syscheck", description=__doc__, epilog=(
    "Exit 0: selected checks completed without warnings. 1: review findings. "
    "2: incomplete coverage or invocation error. 3: urgent finding. "
    "In mixed reports urgent takes precedence, then warnings, then unknowns."))
parser.add_argument("--online", action="store_true", help="query current updates, advisories, mirror and news; helpers may write metadata caches")
parser.add_argument("--deep", action="store_true", help="also verify package file presence (can take minutes)")
parser.add_argument("--all", action="store_true", help="show all collected detail lines instead of a short preview")
parser.add_argument("--backup-stamp", type=Path, metavar="FILE", help="existing regular file whose mtime records the last successful off-device backup")
parser.add_argument("--backup-days", type=int, default=7, metavar="DAYS", help="warn when backup evidence is older than this (default 7)")
args = parser.parse_args()
if args.backup_days < 1:
    parser.error("--backup-days must be positive")
helper_env = dict(os.environ, LC_ALL="C", SYSTEMD_COLORS="0", SYSTEMD_PAGER="cat", NO_COLOR="1")
findings = []
section = ""

def report(level, label, message, details=()):
    findings.append((section, level, label, message, list(details)))

def one_line(value):
    return " ".join("".join(c if c.isprintable() else " " for c in str(value)).split())

class Unavailable(Exception):
    pass

def run(*cmd, seconds=12):
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, errors="replace",
                                start_new_session=True, env=helper_env)
    except OSError as exc:
        raise Unavailable(f"{cmd[0]}: {exc.strerror}") from exc
    try:
        out, err = proc.communicate(timeout=seconds)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.communicate()
        raise Unavailable(f"{cmd[0]} timed out after {seconds}s")
    return proc.returncode, out.strip(), err.strip()

def query(*cmd, seconds=12):
    rc, out, err = run(*cmd, seconds=seconds)
    if rc or err:
        raise Unavailable(err or f"{cmd[0]} exited {rc}")
    return out

def check(label, function, *params):
    try:
        function(*params)
    except (Unavailable, OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, csv.Error, ET.ParseError) as exc:
        report("UNKNOWN", label, str(exc) or "unrecognized response")

def lines(label, cmd, empty, level="WARN", accepted_empty=(0,), seconds=12, optional=False, empty_level="OK"):
    if optional and not shutil.which(cmd[0]):
        report("SKIP", label, f"{cmd[0]} is not installed")
        return
    rc, out, err = run(*cmd, seconds=seconds)
    if err or (rc and (out or rc not in accepted_empty)):
        if out:
            report(level, label, "partial output; check incomplete", out.splitlines())
        raise Unavailable(err or f"{cmd[0]} exited {rc}")
    rows = out.splitlines()
    report(level if rows else empty_level, label, f"{len(rows)} listed" if rows else empty, rows)

def resources():
    mem = {s.split(":")[0]: int(s.split()[1]) for s in Path("/proc/meminfo").read_text().splitlines() if ":" in s}
    free = mem["MemAvailable"] / mem["MemTotal"]
    swap = (mem["SwapTotal"] - mem["SwapFree"]) / 1048576
    report("WARN" if free < .10 else "OK", "Memory", f'{free:.0%} available ({mem["MemAvailable"]/1048576:.1f} GiB); {swap:.1f}/{mem["SwapTotal"]/1048576:.1f} GiB swap used')
    load = os.getloadavg()
    report("INFO", "CPU demand", f"load 1/5/15 min: {load[0]:.2f} / {load[1]:.2f} / {load[2]:.2f}; {os.cpu_count()} logical CPUs")

def pressure(resource):
    raw = Path("/proc/pressure", resource).read_text()
    m = re.search(r"^some avg10=([\d.]+) avg60=([\d.]+)", raw, re.M)
    if not m:
        raise Unavailable("kernel PSI values unavailable")
    pct = float(m[2])
    report("WARN" if pct >= 20 else "OK", resource.upper() + " pressure",
           f"60s average: at least one task stalled {pct:.2f}% of the time (review at 20%)")

def thermals():
    samples = []
    for sensor in sorted(Path("/sys/class/hwmon").glob("hwmon*/temp*_input")):
        try:
            temp = int(sensor.read_text()) / 1000
            base = str(sensor)[:-5]
            namefile = Path(base + "label")
            name = (namefile if namefile.exists() else sensor.parent / "name").read_text().strip()
            critfile = Path(base + "crit")
            crit = int(critfile.read_text()) / 1000 if critfile.is_file() else None
            samples.append((temp, name, crit))
        except (OSError, ValueError) as exc:
            report("UNKNOWN", sensor.name, str(exc))
    if not samples:
        report("SKIP", "Temperatures", "no readable hwmon temperature sensors exposed")
        return
    hot = any(crit is not None and crit > 0 and temp >= crit for temp, _, crit in samples)
    report("WARN" if hot else "INFO", "Temperatures", "current readings; limits supplied by each sensor",
           [f"{name}: {temp:.1f} C" + (f" (critical {crit:.1f} C)" if crit and crit > 0 else "") for temp, name, crit in sorted(samples, key=lambda sample: sample[0], reverse=True)])

def df_check(inodes):
    cmd = ["df", "-lP", "-T", "-i" if inodes else "-k"]
    for fs in ("tmpfs", "devtmpfs", "squashfs", "efivarfs", "iso9660"):
        cmd += ["-x", fs]
    rows = query(*cmd).splitlines()[1:]
    if not rows:
        raise Unavailable("df returned no local filesystems")
    for row in rows:
        fields = row.split(None, 6)
        pct = fields[5]
        target = fields[6]
        label = ("Inodes " if inodes else "Space ") + target
        if pct == "-" and inodes:
            report("SKIP", label, f"{fields[1]} has no reported inode limit")
            continue
        if not re.fullmatch(r"[0-9]+%", pct):
            raise Unavailable(f"unexpected capacity value: {pct}")
        n = int(pct[:-1])
        available = fields[4] + " free" if inodes else f"{int(fields[4])*1024/2**30:.2f} GiB available"
        report("ALERT" if n >= 98 else "WARN" if n >= 85 else "OK", label, f"{pct} used; {available} ({fields[1]})")

def mounts():
    entries = []
    for row in Path("/proc/self/mountinfo").read_text().splitlines():
        left, right = row.split(" - ", 1)
        fields = left.split()
        name = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), fields[4])
        entries.append((name, right.split()[1], fields[5].split(","), right.split()[0]))
    root = next((m for m in reversed(entries) if m[0] == "/"), None)
    if not root:
        raise Unavailable("root mount not found")
    report("WARN" if "ro" in root[2] else "INFO", "Root mount", f'{root[3]}, {"read-only" if "ro" in root[2] else "read-write"}')
    for line in Path("/etc/fstab").read_text().splitlines():
        parts = line.split("#", 1)[0].split()
        if len(parts) < 4 or parts[1] not in ("/boot", "/efi", "/boot/efi"):
            continue
        mounted = any(m[0] == parts[1] and m[3] != "autofs" for m in entries)
        optional = {"noauto", "x-systemd.automount"}.intersection(parts[3].split(","))
        report("OK" if mounted else "INFO" if optional else "WARN", f"{parts[1]} (fstab)",
               "mounted" if mounted else "unmounted; on-demand in fstab" if optional else "configured but unmounted")
    seen = set()
    for path, dev, opts, fs in entries:
        if fs == "btrfs" and dev not in seen:
            seen.add(dev)
            check("Btrfs " + path, btrfs, path)

def btrfs(path):
    raw = query("btrfs", "device", "stats", path)
    if not raw:
        raise Unavailable("empty device statistics")
    counters = [(s, int(s.rsplit(None, 1)[1])) for s in raw.splitlines()]
    bad = [s for s, n in counters if n > 0]
    report("WARN" if bad else "OK", "Btrfs " + path, "recorded device errors (cumulative)" if bad else "device error counters zero", bad)

def raid():
    devices = sorted(Path("/sys/block").glob("md*/md"))
    if not devices:
        report("SKIP", "Linux MD RAID", "no active MD arrays visible")
    for dev in devices:
        level = (dev / "level").read_text().strip()
        if not (dev / "degraded").exists():
            report("INFO", dev.parent.name, level + "; no degradation counter exposed")
            continue
        degraded = int((dev / "degraded").read_text())
        action = (dev / "sync_action").read_text().strip()
        report("ALERT" if degraded else "INFO", dev.parent.name, f"{level}; {degraded} degraded member(s); sync: {action}")

def drives():
    disks = json.loads(query("lsblk", "-J", "-d", "-p", "-o", "NAME,TYPE"))["blockdevices"]
    names = [d["name"] for d in disks if d["type"] == "disk" and not d["name"].startswith(("/dev/zram", "/dev/ram"))]
    if not names:
        raise Unavailable("no disk devices exposed to lsblk")
    for name in names:
        check("SMART " + name, smart, name)

def smart(name):
    rc, out, err = run("smartctl", "-n", "standby", "-j", "-H", "-A", name)
    if not out:
        raise Unavailable(err or f"smartctl exit {rc}")
    data = json.loads(out)
    messages = [m.get("string", "") for m in data.get("smartctl", {}).get("messages", [])]
    if rc < 0:
        raise Unavailable(f"smartctl terminated by signal {-rc}")
    passed = data.get("smart_status", {}).get("passed")
    nvme = data.get("nvme_smart_health_information_log", {})
    issues = []
    for key in ("critical_warning", "media_errors"):
        if nvme.get(key, 0):
            issues.append(f"{key}: {nvme[key]}")
    for a in data.get("ata_smart_attributes", {}).get("table", []):
        if a.get("id") in (197, 198) and a.get("raw", {}).get("value", 0) > 0:
            issues.append(f'{a["name"]}: {a["raw"]["value"]}')
    if rc & 7 or err:
        report("UNKNOWN", "SMART access " + name, err or "; ".join(messages) or f"SMART query incomplete, exit mask {rc}")
    if passed is False or rc & 8 or nvme.get("critical_warning", 0):
        report("ALERT", "SMART " + name, "drive reports a health warning", issues + messages)
    elif issues or rc & 240:
        report("WARN", "SMART " + name, f"drive counters or history need review (mask {rc})", issues + messages)
    elif passed is True and not (rc & 7 or err):
        report("OK", "SMART " + name, "drive reports passed")
    elif not (rc & 7 or err):
        raise Unavailable("drive did not return a health verdict")

def journal():
    # Check the unfiltered current-boot system journal for visibility before testing for absence.
    probe = query("journalctl", "--system", "-b", "-n", "1", "-o", "json", "--no-pager")
    if not probe or not json.loads(probe).get("__CURSOR"):
        raise Unavailable("cannot establish current-boot system journal access")
    raw = query("journalctl", "--system", "-b", "--quiet", "-p", "err", "-n", "20", "--no-pager", "-o", "json")
    records = [json.loads(s) for s in raw.splitlines()]
    samples = [f'{r.get("SYSLOG_IDENTIFIER", "system")}: {r.get("MESSAGE", "")}' for r in reversed(records)]
    report("WARN" if samples else "OK", "Boot journal", f"{len(samples)} visible error entries (latest 20, includes early boot)" if samples else "no visible system error entries this boot", samples)

def kernel_events(previous=False):
    boot = ["-b", "-1"] if previous else ["-b", "0"]
    label = "Previous boot kernel" if previous else "Kernel events"
    pattern = ("Out of memory:|oom-kill:|Killed process [0-9]+|I/O error|"
               "EXT4-fs error|BTRFS (error|critical)|XFS.*(corruption|shutdown)|"
               "Hardware Error|Machine check events logged|thermal shutdown|Kernel panic - not syncing|watchdog: BUG: soft lockup")
    # -g reports 1 when nothing matches. Establish kernel log visibility separately.
    visible = query("journalctl", "-k", *boot, "-o", "json", "-n", "1", "--no-pager")
    if not visible or not json.loads(visible).get("__CURSOR"):
        raise Unavailable("no readable kernel entries for the selected boot")
    rc, raw, err = run("journalctl", "-k", *boot, "-q", "-g", pattern, "--case-sensitive=no",
                       "-o", "json", "-n", "10", "--no-pager")
    if err or rc not in (0, 1) or (rc == 1 and raw):
        raise Unavailable(err or f"journalctl exit {rc}")
    messages = [json.loads(line)["MESSAGE"] for line in raw.splitlines()]
    report("WARN" if messages else "OK", label, "OOM, I/O, hardware or crash log matches (latest 10)" if messages else "no matching entries in the visible kernel log for this boot", messages)

def listeners():
    raw = query("ss", "-H", "-lntu")
    addresses = []
    for line in raw.splitlines():
        cols = line.split()
        address = cols[4]
        host = address.rsplit(":", 1)[0].strip("[]").split("%")[0]
        if host != "::1" and not host.startswith("127."):
            addresses.append(f"{cols[0]} {address}")
    report("INFO", "Listening sockets", f"{len(addresses)} non-loopback TCP/UDP binds in this network namespace", addresses)

def firewall():
    if not shutil.which("nft"):
        raise Unavailable("nft not installed; packet filtering policy unverified")
    rc, out, err = run("nft", "-j", "list", "ruleset")
    notices = err.splitlines()
    ownership_note = r"# Warning: table \S+ \S+ is managed by iptables-nft, do not touch!"
    if rc or any(not re.fullmatch(ownership_note, line) for line in notices):
        raise Unavailable(err or f"nft exited {rc}")
    rules = json.loads(out)["nftables"]
    chains = [entry["chain"] for entry in rules if entry.get("chain", {}).get("hook") == "input"]
    report("INFO", "nftables input", f"{len(chains)} base input chain(s); rule effectiveness untested",
           [f'{c["family"]} {c["table"]}/{c["name"]}: default {c.get("policy", "unspecified")}' for c in chains] + notices)

def mitigations():
    files = sorted(Path("/sys/devices/system/cpu/vulnerabilities").glob("*"))
    if not files:
        raise Unavailable("kernel CPU mitigation status not exposed")
    bad = []
    for f in files:
        value = f.read_text().strip()
        if "vulnerable" in value.lower() and value.lower() != "not vulnerable":
            bad.append(f"{f.name}: {value}")
    report("WARN" if bad else "INFO", "CPU mitigations", f"{len(bad)} entries marked vulnerable by kernel, {len(files)} read", bad)

def config_files():
    if shutil.which("pacdiff"):
        lines("Package config files", ["pacdiff", "-o"], "no pending files reported by pacdiff")
    else:
        lines("Package config files", ["find", "/etc", "(", "-name", "*.pacnew", "-o", "-name", "*.pacsave", ")"], "none found under /etc")

def package_cache():
    locations = query("pacman-conf", "CacheDir").splitlines()
    if not locations:
        raise Unavailable("no configured cache paths")
    for location in locations:
        raw = query("du", "-sh", "--", location)
        report("INFO", "Package cache", raw)

def local_db():
    db = Path(query("pacman-conf", "DBPath"))
    if not db.is_absolute():
        raise Unavailable("unexpected pacman database path")
    lock = db / "db.lck"
    if lock.exists():
        report("INFO", "Pacman lock", f"{lock} present; a package manager may be running")
    repos = query("pacman-conf", "--repo-list").splitlines()
    if not repos:
        raise Unavailable("no configured repositories")
    ages = [(time.time() - (db / "sync" / (repo + ".db")).stat().st_mtime) / 86400 for repo in repos]
    report("INFO", "Sync database files", f"oldest local file mtime: {max(ages):.1f} days ago; mirror freshness unverified")
    lines("Repo updates (local DB)", ["pacman", "-Qu"], "none listed against cached repository data", "INFO", (0, 1))

def package_files():
    rc, out, err = run("pacman", "-Qkq", seconds=240)
    if out:
        report("WARN", "Package file presence", "paths reported missing or inaccessible; review permissions", out.splitlines())
    if err or (rc and not out):
        raise Unavailable(err or f"pacman exit {rc}")
    if not out:
        report("OK", "Package file presence", "all package-owned paths reported present")

def db_integrity():
    rc, out, err = run("pacman", "-Dkq", seconds=60)
    if rc or err or out:
        evidence = (err + "\n" + out).strip().splitlines()
        if rc and any("missing" in s.lower() or "conflict" in s.lower() for s in evidence):
            report("WARN", "Package database", "pacman reported inconsistencies", evidence)
        else:
            raise Unavailable("; ".join(evidence) or f"pacman exit {rc}")
    else:
        report("OK", "Package database", "pacman local consistency check passed")

def firmware():
    if not shutil.which("fwupdmgr"):
        report("SKIP", "Firmware", "fwupd is not installed")
        return
    rc, out, err = run("fwupdmgr", "--no-metadata-check", "--no-unreported-check", "--json", "get-updates")
    if rc == 2 and not err:
        report("INFO", "Firmware", "fwupd reports no action with local metadata")
        return
    if rc or err:
        raise Unavailable(err or out or f"fwupdmgr exit {rc}")
    devices = json.loads(out)["Devices"]
    if not isinstance(devices, list):
        raise Unavailable("unexpected firmware data")
    updates = [d.get("Name", "device") for d in devices if d.get("Releases")]
    report("INFO", "Firmware", f"{len(updates)} device(s) with releases in local metadata", updates)

def snapshots():
    if not shutil.which("snapper"):
        report("SKIP", "Snapshots", "Snapper is not installed")
        return
    raw = query("snapper", "-c", "root", "--csvout", "--no-headers", "--separator", ",", "list", "--columns", "number,type,date,description")
    records = []
    for row in csv.reader(io.StringIO(raw), strict=True):
        if len(row) != 4 or not row[0].strip().isdecimal():
            raise Unavailable("unrecognized snapshot row; count unavailable")
        if int(row[0]) != 0:
            records.append(row)
    report("INFO", "Snapper root", f"{len(records)} snapshots; latest five shown", [" | ".join(r) for r in records[-5:]])

def backup():
    if not args.backup_stamp:
        report("SKIP", "Independent backup", "no success marker supplied; restore capability unverified")
        return
    if not args.backup_stamp.is_file():
        raise Unavailable(f"no readable regular file at {args.backup_stamp}")
    age = (time.time() - args.backup_stamp.stat().st_mtime) / 86400
    if age < 0:
        raise Unavailable("marker timestamp is in the future")
    report("WARN" if age > args.backup_days else "INFO", "Independent backup",
           f"supplied success marker age {age:.1f} days (limit {args.backup_days}); restore untested")

def online_updates():
    rc, out, err = run("checkupdates", "--nocolor", seconds=60)
    if rc == 2 and not (err or out):
        report("OK", "Repo updates (live)", "no updates reported by checkupdates")
    elif rc == 0 and out and not err:
        report("INFO", "Repo updates (live)", f"{len(out.splitlines())} update(s)", out.splitlines())
    else:
        raise Unavailable(err or f"unexpected checkupdates result (exit {rc})")

def mirror():
    urls = query("pacman-conf", "-r", "core", "Server").splitlines()
    if not urls:
        raise Unavailable("no core mirror configured")
    url = urls[0].rstrip("/") + "/core.db"
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https"):
        raise Unavailable("first core mirror is not HTTP(S)")
    query("curl", "-fsSLI", "--max-time", "6", url)
    report("INFO", "First core mirror", f"{parsed.hostname} answered HEAD for core.db")
    prefix, sep, _ = parsed.path.rpartition("/core/")
    if not sep:
        report("SKIP", "Mirror sync age", "mirror layout has no conventional lastsync path")
        return
    endpoint = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, prefix + "/lastsync", "", ""))
    stamp = query("curl", "-fsSL", "--max-time", "5", "--max-filesize", "128", endpoint)
    if not stamp.isdecimal() or not 0 < int(stamp) <= time.time() + 300:
        raise Unavailable("invalid lastsync timestamp; mirror sync age unknown")
    age = (time.time() - int(stamp)) / 3600
    report("WARN" if age > 24 else "INFO", "Mirror sync age", f"{age:.1f} hours since mirror timestamp")

def news():
    feed = query("curl", "-fsSL", "--max-time", "8", "https://archlinux.org/feeds/news/")
    items = ET.fromstring(feed).findall("./channel/item")[:2]
    if not items:
        raise Unavailable("empty Arch news feed")
    report("INFO", "Arch news", "latest announcements", [f'{i.findtext("pubDate")}: {i.findtext("title")}' for i in items])

def show():
    counts = Counter(row[1] for row in findings)
    ordered = ("ALERT", "WARN", "UNKNOWN", "OK", "INFO", "SKIP")
    colors = {"ALERT": 31, "WARN": 33, "UNKNOWN": 35, "OK": 32}
    use_color = sys.stdout.isatty() and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"
    def badge(level, width=0):
        text = level.ljust(width)
        if use_color and level in colors:
            return f"\033[{colors[level]}m{text}\033[0m"
        return text

    update_lists = {"Repo updates (local DB)", "Repo updates (live)", "AUR (yay)", "Flatpak", "Firmware"}
    print("\n" + "   ".join(f"{badge(k)} {counts[k]}" for k in ordered))
    for level in ordered[:3]:
        labels = [label for _, state, label, _, _ in findings if state == level]
        if labels:
            print(badge(level) + "  " + ", ".join(one_line(s) for s in labels))
    last = None
    for group, level, label, message, details in findings:
        if group != last:
            print("\n" + group)
            last = group
        print(f"  {badge(level, 7)} {one_line(label):24} {one_line(message)[:500]}")
        visible = details if args.all or label in update_lists else details[:5]
        for line in visible:
            print("            " + one_line(line)[:500])
        if len(visible) < len(details):
            print(f"            +{len(details)-len(visible)} more (--all)")
        if label == "Package config files" and any(path.endswith(".pacnew") for path in details):
            print('            Review with Neovim (requires pacdiff and nvim): sudo DIFFPROG="nvim -d" pacdiff')
    return 3 if counts["ALERT"] else 1 if counts["WARN"] else 2 if counts["UNKNOWN"] else 0

def main():
    global section
    if platform.system() != "Linux" or not Path("/etc/arch-release").exists():
        print("syscheck needs an Arch Linux host with /etc/arch-release.", file=sys.stderr)
        return 2
    try:
        uptime = float(Path("/proc/uptime").read_text().split()[0])
    except (OSError, ValueError, IndexError) as exc:
        print(f"syscheck needs readable Linux /proc/uptime: {exc}", file=sys.stderr)
        return 2
    print(f"Arch Linux  |  {platform.release()}  |  up {uptime/86400:.1f} days  |  {dt.datetime.now().astimezone():%Y-%m-%d %H:%M %Z}", flush=True)
    section = "Runtime and hardware"
    check("Memory / CPU", resources)
    for resource in ("cpu", "memory", "io"):
        check(resource + " pressure", pressure, resource)
    check("Temperatures", thermals)
    kernel = platform.release()
    modules = Path("/usr/lib/modules", kernel)
    report("OK" if modules.is_dir() else "WARN", "Running kernel", "matching modules directory present" if modules.is_dir() else f"{modules} missing; check installed kernel and boot mount before reboot")
    for label, scope in (("System units", []), ("User units", ["--user"])):
        check(label, lines, label, ["systemctl", *scope, "--failed", "--no-legend", "--plain", "--no-pager"], "no failed units")
    check("Boot journal", journal)
    check("Kernel events", kernel_events)
    check("Previous boot kernel", kernel_events, True)
    section = "Storage and recovery"
    check("Filesystem capacity", df_check, False)
    check("Filesystem inodes", df_check, True)
    check("Mounts", mounts)
    check("Linux MD RAID", raid)
    check("Drive health", drives)
    check("Snapshots", snapshots)
    check("Independent backup", backup)
    section = "Packages and firmware"
    check("Package database", db_integrity)
    check("Cached repo updates", local_db)
    check("Package cache", package_cache)
    check("Orphans", lines, "Orphans", ["pacman", "-Qdtq"], "none listed", "INFO", (0, 1))
    check("Package config files", config_files)
    check("Firmware", firmware)
    if args.deep:
        check("Package file presence", package_files)
    else:
        report("SKIP", "Package file presence", "use --deep to check package-owned paths")
    section = "Security and connectivity"
    check("CPU mitigations", mitigations)
    check("Listening sockets", listeners)
    check("Firewall policy", firewall)
    check("Default routes", lines, "IPv4 default routes", ["ip", "-4", "route", "show", "default"], "none listed", "INFO")
    check("Default routes", lines, "IPv6 default routes", ["ip", "-6", "route", "show", "default"], "none listed", "INFO")
    check("Time sync", clock_sync)
    section = "Online sources"
    if args.online:
        check("Arch advisories", lines, "Arch advisories", ["arch-audit", "-c"], "no matches in Arch tracker data; completeness and freshness unverified", "WARN", (0,), 30, False, "INFO")
        check("Repo updates (live)", online_updates)
        check("AUR (yay)", lines, "AUR (yay)", ["yay", "-Qua"], "no AUR updates reported", "INFO", (0, 1), 30, True)
        check("Flatpak", lines, "Flatpak", ["flatpak", "remote-ls", "--updates", "--columns=application,branch"], "no updates listed by configured remotes", "INFO", (0,), 30, True)
        check("First core mirror", mirror)
        check("Arch news", news)
    else:
        report("SKIP", "Live updates / CVEs", "local mode; run syscheck --online for repo, AUR, Flatpak, Arch advisories, mirror and news")
    return show()

def clock_sync():
    value = query("timedatectl", "show", "-p", "NTPSynchronized", "--value")
    if value not in ("yes", "no"):
        raise Unavailable("time sync status unavailable")
    report("OK" if value == "yes" else "WARN", "Time sync", "kernel clock synchronized" if value == "yes" else "system clock reported unsynchronized")

if __name__ == "__main__":
    sys.exit(main())
