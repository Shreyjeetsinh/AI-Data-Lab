"""Create or restore an SQLite snapshot to a new file without overwriting a database."""
from pathlib import Path
from contextlib import closing
import argparse
import os
import sqlite3


def snapshot(source,dest):
    src=Path(source).resolve(strict=True)
    path=Path(dest)
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    os.close(fd)
    try:
        with closing(sqlite3.connect(src.as_uri()+"?mode=ro",uri=True)) as db,closing(sqlite3.connect(path)) as out:
            db.backup(out)
            if out.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
                raise RuntimeError("SQLite integrity check failed")
    except Exception:
        path.unlink(missing_ok=True)
        raise


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("source")
    args.add_argument("destination")
    data=args.parse_args()
    snapshot(data.source,data.destination)
    print("Snapshot verified")
