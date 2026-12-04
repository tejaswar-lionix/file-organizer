#!/usr/bin/env python3
"""Sort files into category folders by extension."""
import hashlib
import os
import shutil
from datetime import datetime

CATEGORIES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp"},
    "Documents": {".pdf", ".docx", ".txt", ".md"},
    "Audio": {".mp3", ".wav", ".flac"},
    "Video": {".mp4", ".mkv", ".mov"},
    "Archives": {".zip", ".tar", ".gz"},
}


def category_for(filename, mapping=None):
    mapping = mapping or CATEGORIES
    extension = os.path.splitext(filename)[1].lower()
    for category, extensions in mapping.items():
        if extension in extensions:
            return category
    return "Other"


def plan_organize(filenames, mapping=None):
    return [(name, category_for(name, mapping)) for name in filenames]


def organize(directory, dry_run=True, mapping=None):
    moved = []
    for name in sorted(os.listdir(directory)):
        source = os.path.join(directory, name)
        if not os.path.isfile(source):
            continue
        category = category_for(name, mapping)
        destination_dir = os.path.join(directory, category)
        destination = os.path.join(destination_dir, name)
        if not dry_run:
            os.makedirs(destination_dir, exist_ok=True)
            shutil.move(source, destination)
        moved.append((name, category))
    return moved


def largest_files(directory, limit=10):
    if limit < 1:
        raise ValueError("limit must be at least 1")
    files = []
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if not os.path.isfile(path):
            continue
        files.append((name, os.path.getsize(path)))
    files.sort(key=lambda item: (-item[1], item[0]))
    return files[:limit]


def total_size(directory):
    total = 0
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if not os.path.isfile(path):
            continue
        total += os.path.getsize(path)
    return total


def undo_moves(moves, directory):
    restored = []
    for name, category in moves:
        source = os.path.join(directory, category, name)
        destination = os.path.join(directory, name)
        if not os.path.exists(source):
            continue
        if os.path.exists(destination):
            raise FileExistsError(destination)
        shutil.move(source, destination)
        restored.append(name)
    return restored


def find_duplicates(directory):
    groups = {}
    for name in sorted(os.listdir(directory)):
        path = os.path.join(directory, name)
        if not os.path.isfile(path):
            continue
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(65536), b""):
                digest.update(chunk)
        groups.setdefault(digest.hexdigest(), []).append(name)
    return {
        hexdigest: sorted(names)
        for hexdigest, names in groups.items()
        if len(names) > 1
    }


def load_mapping(path):
    """Load a JSON extension map formatted as {"Category": [".ext"]}."""
    import json

    with open(path, encoding="utf-8") as handle:
        raw = json.load(handle)
    return {
        category: {ext.lower() for ext in extensions}
        for category, extensions in raw.items()
    }


def find_old_files(directory, days=30, now=None):
    """Return regular files at least days old, oldest first."""
    if days < 1:
        raise ValueError("days must be at least 1")
    now = now or datetime.now()
    cutoff = days * 86400
    files = []
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if not os.path.isfile(path):
            continue
        seconds = (now - datetime.fromtimestamp(os.path.getmtime(path))).total_seconds()
        if seconds >= cutoff:
            files.append({"name": name, "age_days": round(seconds / 86400, 1)})
    files.sort(key=lambda item: (-item["age_days"], item["name"]))
    return files


def category_summary(directory):
    """Count files and total bytes per category in a directory."""
    summary = {}
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if not os.path.isfile(path):
            continue
        category = category_for(name)
        entry = summary.setdefault(category, {"files": 0, "bytes": 0})
        entry["files"] += 1
        entry["bytes"] += os.path.getsize(path)
    return summary
