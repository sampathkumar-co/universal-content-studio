"""Optional local cache for deterministic FFmpeg measurements."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
from runtime import executable
import sqlite3

# Increment after changing inspection filters or the returned evidence schema.
INSPECTION_VERSION = 1


def signature(path):
    stat = path.stat()
    if not path.is_file():
        raise ValueError("Expected a regular file")
    return stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino


def file_digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def cache_key(digest, scope=None):
    tool_signatures = []
    for name in ("ffmpeg", "ffprobe"):
        tool = executable(name)
        if tool is None:
            raise FileNotFoundError(name)
        path = Path(tool).resolve(strict=True)
        tool_signatures.append((str(path), signature(path)))
    parts = [INSPECTION_VERSION, digest, tool_signatures]
    if scope is not None:
        parts.append(scope)
    key = json.dumps(parts, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def inspect_cached(path, cache, inspect, *, scope=None):
    cache = Path(cache).resolve()
    if path == cache or (cache.exists() and cache.samefile(path)):
        raise ValueError("Cache must be separate from the source media")
    before = signature(path)
    digest = file_digest(path)
    if signature(path) != before:
        raise ValueError("Source changed during hashing")
    key = cache_key(digest, scope)
    with closing(sqlite3.connect(cache)) as connection, connection:
        connection.execute("""CREATE TABLE IF NOT EXISTS media_inspections(
            cache_key TEXT PRIMARY KEY, evidence TEXT NOT NULL)""")
        row = connection.execute("SELECT evidence FROM media_inspections WHERE cache_key=?",
                                 (key,)).fetchone()
        result = json.loads(row[0]) if row else inspect(path, digest)
        if signature(path) != before or cache_key(digest, scope) != key:
            raise ValueError("Source or FFmpeg installation changed during inspection")
        if row is None:
            connection.execute("INSERT OR IGNORE INTO media_inspections VALUES (?, ?)",
                               (key, json.dumps(result, allow_nan=False)))
    return result
