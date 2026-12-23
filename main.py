#!/usr/bin/env python3
"""Copy the predicted.gg bind proof to /output for make.fun intake.

Stdlib only. PREDICTED.json sits beside this file in the repo root;
grading reads /output/PREDICTED.json. The copy is atomic: stage into a
temp file in the destination directory, fsync, chmod 0644, os.replace
into place, then verify size and sha256 against the source so a torn
or truncated proof can never be graded.
"""
import hashlib
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "PREDICTED.json")
DST_DIR = os.environ.get("OUTPUT_DIR", "/output")
DST = os.path.join(DST_DIR, "PREDICTED.json")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def copy_atomic(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(dst),
                               prefix=".PREDICTED.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as out, open(src, "rb") as inp:
            while True:
                chunk = inp.read(65536)
                if not chunk:
                    break
                out.write(chunk)
            out.flush()
            os.fsync(out.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, dst)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main():
    if not os.path.isfile(SRC):
        print("missing " + SRC, file=sys.stderr)
        return 1
    copy_atomic(SRC, DST)
    if os.path.getsize(SRC) != os.path.getsize(DST) or sha256(SRC) != sha256(DST):
        print("copy verification failed", file=sys.stderr)
        return 1
    print("copied to %s (%d bytes, sha256 %s)"
          % (DST, os.path.getsize(DST), sha256(DST)[:12]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
