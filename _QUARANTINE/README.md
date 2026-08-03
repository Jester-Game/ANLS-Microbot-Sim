# _QUARANTINE — nothing here is deleted, everything here is MARKED

Files land here when the reachability audit (`tools/audit_reachability.py`) proves that **nothing in
the repo imports them and they are not a declared entry point**.

That is evidence of being unused, NOT proof of being worthless:
  - a standalone script that Sid runs by hand is imported by nothing, and that is correct
  - a superseded scene builder is genuinely dead
  - a file may hold a recipe we reimplemented elsewhere and still want to read

So every file keeps its full history (moved with `git mv`, never `rm`) and is listed below with the
reason it was quarantined and whether it holds anything worth salvaging.

Restoring is one command: `git mv _QUARANTINE/<path> <original path>`.
