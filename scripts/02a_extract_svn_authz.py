#!/usr/bin/env python3
"""PHASE 1.1: Fetch the SVN authz file into migration/svn-authz-extracted.conf."""
import os, shutil, subprocess, sys
from pathlib import Path

def fail(msg):
    print(f"ERROR: {msg}", flush=True); sys.exit(1)

def need(name):
    v = os.environ.get(name)
    if not v: fail(f"{name} is not set")
    return v

dest = Path(need("SVN_AUTHZ_FILE"))
mode = os.environ.get("SVN_AUTHZ_SOURCE_MODE", "local")
src = need("SVN_AUTHZ_SOURCE")
dest.parent.mkdir(parents=True, exist_ok=True)

if mode == "local":
    if not Path(src).is_file(): fail(f"authz file not found: {src}")
    shutil.copyfile(src, dest)

elif mode == "ssh":
    host = need("SVN_AUTHZ_SSH_HOST")
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", host, "cat", src],
                       text=True, capture_output=True)
    if r.returncode: fail(f"ssh failed: {r.stderr.strip()}")
    dest.write_text(r.stdout)

elif mode == "repo":
    r = subprocess.run(["svn", "export", "--force", "--non-interactive", src, str(dest)],
                       text=True, capture_output=True)
    if r.returncode: fail(f"svn export failed: {r.stderr.strip()}")

else:
    fail(f"unknown SVN_AUTHZ_SOURCE_MODE: {mode}")

text = dest.read_text()
if "[groups]" not in text:
    fail(f"{dest} has no [groups] section; wrong file?")
dest.chmod(0o600)
print(f"OK: wrote {dest} ({len(text.splitlines())} lines)")
