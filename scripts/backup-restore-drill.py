"""Backup and restore drill for the one table this app owns.

Dumps the live database, restores it into a scratch database, compares row counts and drops the
scratch database. A dump that has never been restored is not a backup.

    DRILL_TABLES=retail_notes python scripts/backup-restore-drill.py
"""
import json
import os
import subprocess
import sys
import tempfile
import time

TABLES = [t.strip() for t in os.environ.get("DRILL_TABLES", "").split(",") if t.strip()]
if not TABLES:
    print("DRILL_TABLES is empty: name the tables to compare", file=sys.stderr)
    sys.exit(2)

url = os.environ.get("DATABASE_URL", "")
if not url:
    print("DATABASE_URL is not set", file=sys.stderr)
    sys.exit(2)

scratch = "restore_drill_{}".format(int(time.time()))
report = {"ok": False, "tables": {}, "startedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout.strip()


def psql(dsn, sql):
    return run(["psql", dsn, "-tAc", sql])


def with_db(dsn, name):
    """The same connection string pointed at another database."""
    base, _, _ = dsn.rpartition("/")
    return base + "/" + name


tmp = tempfile.mkdtemp()
dump = os.path.join(tmp, "backup.dump")
try:
    run(["pg_dump", url, "-Fc", "-f", dump])
    report["dumpBytes"] = os.path.getsize(dump)
    admin = with_db(url, "postgres")
    psql(admin, "create database {}".format(scratch))
    run(["pg_restore", "--no-owner", "-d", with_db(url, scratch), dump])
    for table in TABLES:
        src = int(psql(url, "select count(*) from {}".format(table)))
        dst = int(psql(with_db(url, scratch), "select count(*) from {}".format(table)))
        report["tables"][table] = {"source": src, "restored": dst, "match": src == dst}
    report["ok"] = all(t["match"] for t in report["tables"].values())
except Exception as exc:  # noqa: BLE001
    report["error"] = str(exc)[:500]
finally:
    try:
        psql(with_db(url, "postgres"), "drop database if exists {}".format(scratch))
    except Exception:  # noqa: BLE001
        pass
    report["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    print(json.dumps(report, indent=2))
    if os.environ.get("DRILL_OUT"):
        with open(os.environ["DRILL_OUT"], "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
    sys.exit(0 if report["ok"] else 1)
