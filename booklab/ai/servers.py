"""Fixed read-only catalog queries for human-selected, authenticated database servers."""

import csv
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
from ..storage import TABLES


def profile(driver, host, database):
    if driver not in ("postgresql", "sqlserver"):
        raise ValueError("Unsupported database adapter")
    if not re.fullmatch(
        r"[a-zA-Z0-9.][a-zA-Z0-9.\\,-]{0,127}", host
    ) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]{0,62}", database):
        raise ValueError(
            "Enter a host and database name. Credentials belong in the database client."
        )
    return dict(driver=driver, host=host, database=database)


def client(driver):
    name = "psql" if driver == "postgresql" else "sqlcmd"
    found = shutil.which(name)
    if not found and os.name == "nt" and driver == "postgresql":
        root = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "PostgreSQL"
        found = next(
            (str(p) for p in sorted(root.glob("*/bin/psql.exe"), reverse=True)), None
        )
    if not found:
        raise FileNotFoundError("Install or configure the " + name + " client")
    return found


def query(connection, table=None):
    """No provider-generated SQL is admitted at the server boundary."""
    c = profile(**connection)
    if table is not None and table not in TABLES:
        raise ValueError("Select a universal schema table")
    pg = c["driver"] == "postgresql"
    sql = (
        "SELECT table_schema,table_name FROM information_schema.tables WHERE table_type='BASE TABLE' AND table_schema="
        + ("'public'" if pg else "'dbo'")
        + " ORDER BY table_name"
    )
    if table:
        sql = "SELECT count(*) FROM " + (
            'public."' + table + '"' if pg else "dbo.[" + table + "]"
        )
    exe = client(c["driver"])
    if pg:
        env = {
            **os.environ,
            "PGOPTIONS": "-c default_transaction_read_only=on -c statement_timeout=5000",
            "PGCONNECT_TIMEOUT": "5",
        }
        cmd = [
            exe,
            "-X",
            "-q",
            "-w",
            "-A",
            "-t",
            "-F",
            "\t",
            "-v",
            "ON_ERROR_STOP=1",
            "-h",
            c["host"],
            "-d",
            c["database"],
            "-c",
            sql,
        ]
    else:
        env = os.environ.copy()
        cmd = [
            exe,
            "-E",
            "-b",
            "-X",
            "-l",
            "5",
            "-t",
            "5",
            "-h",
            "-1",
            "-W",
            "-s",
            "\t",
            "-S",
            c["host"],
            "-d",
            c["database"],
            "-Q",
            "SET NOCOUNT ON; " + sql,
        ]
    # Restrict catalog results at the server, including on very large servers.
    if not table:
        cmd[-1] = cmd[-1] + (
            " LIMIT 101" if pg else " OFFSET 0 ROWS FETCH NEXT 101 ROWS ONLY"
        )
    p = subprocess.run(
        cmd,
        env=env,
        capture_output=True,
        timeout=12,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if p.returncode:
        raise ValueError(
            "Database client could not execute the read-only request. Check connection, certificate and restricted role."
        )
    rows = list(
        csv.reader(
            io.StringIO(p.stdout.decode("utf-8", "replace").strip()), delimiter="\t"
        )
    )
    return dict(
        driver=c["driver"],
        columns=["records"] if table else ["schema", "table"],
        rows=rows[:100],
        limited=len(rows) > 100,
    )


def register_tools(register, project, ID):
    def execute(tool, args, cancel):
        connection = project.server()
        if not connection:
            raise ValueError("Select a database server in Ask your database first")
        return query(connection, args.get("table"))

    register(
        "server.list_tables",
        "Inspect the selected server's catalog using the local client.",
        {},
        [],
        execute,
    )
    register(
        "server.count_records",
        "Count a universal table using a fixed read-only server operation.",
        {"table": ID},
        ["table"],
        execute,
    )
