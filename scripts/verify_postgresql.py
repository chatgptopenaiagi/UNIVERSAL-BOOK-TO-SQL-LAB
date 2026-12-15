"""Import a UBSL SQL script in a fresh private cluster, dump, restore and compare rows.

Run with --help. Uses only client/server binaries under --bin. Never connects to
a pre-existing database. The script and SQLite file must be trusted lab outputs.
"""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import sqlite3
import subprocess
import tempfile
import time

TABLES = """languages licenses works authors work_authors editions sources checksums
books chapters paragraphs verses footnotes cross_references audio_mapping corrections
source_members source_blocks verse_blocks source_notes""".split()


def fingerprint(rows):
    digest = hashlib.sha256()
    count = 0
    for row in rows:
        digest.update((json.dumps(list(row), ensure_ascii=False, separators=(",", ":")) + "\n").encode())
        count += 1
    return {"rows": count, "sha256": digest.hexdigest()}


def run(args):
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = str(reservation.getsockname()[1])
    password = secrets.token_urlsafe(36)
    env = {**os.environ, "PGPASSWORD": password, "PGCLIENTENCODING": "UTF8",
           "PGHOST": "127.0.0.1", "PGPORT": port, "PGUSER": "ubsl", "PGCONNECT_TIMEOUT": "3"}
    for key in ("PGSERVICE", "PGSERVICEFILE", "PGOPTIONS", "PGDATABASE"):
        env.pop(key, None)

    def invoke(tool, *options, data=None):
        exe = args.bin / (tool + (".exe" if os.name == "nt" else ""))
        result = subprocess.run([exe, *options], input=data, capture_output=True, env=env, timeout=300)
        if result.returncode:
            raise RuntimeError(f"{tool} exited {result.returncode}: " +
                               result.stderr.decode("utf-8", "replace")[-1400:].replace(password, "[redacted]"))
        return result.stdout.decode("utf-8")

    def snapshot(database, cols):
        result = {}
        for table, names in cols.items():
            projection = ",".join('"' + name + '"' for name in names)
            sql = f'SELECT row_to_json(t) FROM (SELECT {projection} FROM "{table}" ORDER BY id) t'
            lines = invoke("psql", "-XAt", "-v", "ON_ERROR_STOP=1", "-d", database, "-c", sql).rstrip("\r\n").split("\n")
            result[table] = fingerprint(json.loads(line).values() for line in lines if line)
        return result

    args.output.mkdir(parents=True, exist_ok=True)
    backup = args.output / "book.postgresql.dump"
    if backup.exists():
        raise FileExistsError("Choose a fresh output directory to preserve the existing backup")
    with closing(sqlite3.connect(args.sqlite.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        cols = {table: [r[1] for r in db.execute(f'PRAGMA table_info("{table}")')] for table in TABLES}
        expected = {table: fingerprint(db.execute(f'SELECT * FROM "{table}" ORDER BY id')) for table in TABLES}
    with tempfile.TemporaryDirectory(prefix="ubsl-pg-", dir=args.temp) as directory:
        root = Path(directory).resolve()
        data = root / "data"
        pw = root / "init-pass"
        pw.write_text(password + "\n", encoding="ascii")
        invoke("initdb", "-D", data, "-U", "ubsl", "-A", "scram-sha-256", "--pwfile", pw, "-E", "UTF8", "--locale=C")
        pw.unlink()
        log = (root / "postgres.log").open("wb")
        server = subprocess.Popen([args.bin / ("postgres.exe" if os.name == "nt" else "postgres"),
            "-D", data, "-p", port, "-h", "127.0.0.1", "-c", "shared_buffers=16MB",
            "-c", "max_connections=12"], stdout=log, stderr=log, env=env)
        try:
            for attempt in range(50):
                if server.poll() is not None:
                    raise RuntimeError((root / "postgres.log").read_text(errors="replace")[-1400:])
                try:
                    location = invoke("psql", "-XAtw", "-d", "postgres", "-c", "SHOW data_directory").strip()
                    if Path(location).resolve() != data:
                        raise RuntimeError("Port belongs to a different cluster")
                    break
                except RuntimeError:
                    time.sleep(0.2)
            else:
                raise TimeoutError("Isolated cluster did not become ready")
            invoke("createdb", "ubsl_import")
            invoke("createdb", "ubsl_restore")
            version = invoke("psql", "-XAt", "-d", "ubsl_import", "-c", "SHOW server_version").strip()
            invoke("psql", "-Xq", "-v", "ON_ERROR_STOP=1", "-d", "ubsl_import", "-f", args.sql.resolve())
            staged = root / "native.dump"
            invoke("pg_dump", "--format=c", "-d", "ubsl_import", "-f", staged)
            invoke("pg_restore", "--exit-on-error", "--single-transaction", "-d", "ubsl_restore", staged)
            before, restored = snapshot("ubsl_import", cols), snapshot("ubsl_restore", cols)
            result = {"version": version, "sqlite": expected, "import": before, "restore": restored,
                      "equivalent": expected == before == restored}
            if getattr(args,"odbc_python",None):
                invoke("createdb","ubsl_bound")
                loader=Path(__file__).with_name("load_postgres_odbc.py")
                proc=subprocess.run([args.odbc_python,"-I","-B",loader,args.sqlite.resolve(),data],
                                    capture_output=True,env=env,timeout=300)
                if proc.returncode:
                    raise RuntimeError(proc.stderr.decode("utf-8","replace")[-1200:].replace(password,"[redacted]"))
                result["odbc_driver"]=proc.stdout.decode("utf-8").strip()
                result["parameterized_load"]=snapshot("ubsl_bound",cols)
                result["equivalent"] &= result["parameterized_load"]==expected
            if result["equivalent"]:
                with staged.open("rb") as src, backup.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
            return result
        finally:
            try:
                if server.poll() is None:
                    invoke("pg_ctl", "-D", data, "-w", "-m", "fast", "stop")
                    server.wait(timeout=15)
            finally:
                log.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("bin", "sqlite", "sql", "output"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--temp", type=Path)
    p.add_argument("--odbc-python",type=Path,help="Optional interpreter with pyodbc for a second bound-parameter load")
    opts = p.parse_args()
    evidence = run(opts)
    print(json.dumps(evidence, indent=2))
    raise SystemExit(0 if evidence["equivalent"] else 1)
