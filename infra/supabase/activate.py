"""One-time, interactive activation of FraudGuard's restricted Supabase login."""

import getpass
import os
import secrets
import sys
from pathlib import Path

import psycopg
from psycopg import sql
from sqlalchemy.engine import URL

HOST = "aws-1-ap-southeast-1.pooler.supabase.com"
REF = "psktumlfictptasqvewb"
CA = "/project/backend/app/certs/supabase.crt"
FILE = Path("/credentials/.env.hosted")


def activate(conn, password):
    state = conn.execute(
        """SELECT rolcanlogin, rolsuper, rolcreaterole, rolcreatedb,
        has_schema_privilege(rolname,'fraudguard','CREATE'),
        has_schema_privilege(rolname,'fraudguard','USAGE')
        FROM pg_roles WHERE rolname='fg_runtime'"""
    ).fetchone()
    if state != (False, False, False, False, False, True):
        raise SystemExit(
            "Expected the existing restricted NOLOGIN role. No changes made."
        )
    verifier = conn.pgconn.encrypt_password(
        password.encode(), b"fg_runtime", b"scram-sha-256"
    ).decode()
    conn.execute(
        sql.SQL("ALTER ROLE fg_runtime LOGIN PASSWORD {}").format(sql.Literal(verifier))
    )


def verify(conn):
    user, count = conn.execute(
        """SELECT current_user, count(*) FROM information_schema.tables
        WHERE table_schema='fraudguard'"""
    ).fetchone()
    if (user, count) != ("fg_runtime", 6):
        raise SystemExit("Unexpected runtime role or table count")
    conn.execute("SET LOCAL search_path=fraudguard")
    conn.execute("SELECT pg_advisory_xact_lock(421389)")
    conn.execute(
        "INSERT INTO guest_sessions(token_hash,expires_at) VALUES (%s,now())",
        (secrets.token_hex(32),),
    )
    conn.rollback()
    print("Verified runtime login, six tables and rolled-back guest write.")


def main():
    if not sys.stdin.isatty():
        raise SystemExit("Use an interactive terminal.")
    settings = dict(
        host=HOST,
        dbname="postgres",
        port=5432,
        sslmode="verify-full",
        sslrootcert=CA,
        connect_timeout=12,
    )
    if FILE.exists():
        from sqlalchemy.engine import make_url

        password = make_url(
            FILE.read_text().strip().removeprefix("DATABASE_URL=")
        ).password
    else:
        with psycopg.connect(
            **settings,
            user="postgres." + REF,
            password=getpass.getpass("Supabase database owner password (hidden): "),
        ) as conn:
            password = secrets.token_urlsafe(36)
            activate(conn, password)
            url = URL.create(
                "postgresql+psycopg",
                username="fg_runtime." + REF,
                password=password,
                host=HOST,
                port=5432,
                database="postgres",
                query={"sslmode": "verify-full", "sslrootcert": CA},
            )
            with open(
                os.open(FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
            ) as out:
                out.write(
                    "DATABASE_URL=" + url.render_as_string(hide_password=False) + "\n"
                )
                out.flush()
                os.fsync(out.fileno())
    with psycopg.connect(
        **settings, user="fg_runtime." + REF, password=password
    ) as conn:
        verify(conn)


if __name__ == "__main__":
    try:
        main()
    except psycopg.Error as exc:
        raise SystemExit(
            f"Database operation failed ({type(exc).__name__}). Check credentials and pooler status. Existing files are preserved."
        ) from None
