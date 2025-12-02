#!/usr/bin/env python3
import sys
import json
import time
import requests
from pathlib import Path
from datetime import datetime

# ------------------------------
# Base directories (P drive)
# ------------------------------
BASE = Path(r"P:\Brix")
CONFIG_DIR = BASE / "config"
PROJECTS_DIR = BASE / "projects"
MEMORY_DIR = BASE / "memory"
RULES_DIR = BASE / "rules"
WATCH_DIR = BASE / "watcher"
CONTEXT_DIR = BASE / "context"

PROJECTS_FILE = CONFIG_DIR / "projects.json"
MEMORY_FILE = MEMORY_DIR / "memory.json"
RULES_FILE = RULES_DIR / "default.json"
WATCH_INDEX = WATCH_DIR / "index.json"

# ------------------------------
# Helpers
# ------------------------------

def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        print(f"[brix] Warning: invalid JSON at {path}, using defaults.")
        return default

def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")

def guess_language(path):
    ext = path.suffix.lower()
    if ext == ".py": return "python"
    if ext == ".js": return "javascript"
    if ext == ".ts": return "typescript"
    if ext == ".tsx": return "tsx"
    if ext == ".css": return "css"
    if ext == ".html": return "html"
    if ext == ".json": return "json"
    if ext == ".md": return "markdown"
    return "unknown"

def find_project_for_path(path: Path):
    data = load_projects()
    for p in data.get("projects", []):
        try:
            root = Path(p.get("path")).expanduser().resolve()
            if path.resolve().is_relative_to(root):
                return p
        except Exception:
            pass
    return None

# ------------------------------
# Projects
# ------------------------------

def load_projects():
    return load_json(PROJECTS_FILE, {"projects": []})

def save_projects(data):
    save_json(PROJECTS_FILE, data)

def cmd_project_list():
    data = load_projects()
    projects = data.get("projects", [])
    if not projects:
        print("[brix] No projects registered.")
        return
    print("[brix] Projects:")
    for p in projects:
        print(f"- {p.get('name')}")

def detect_languages(root):
    exts = set(f.suffix.lower() for f in root.rglob("*") if f.is_file())
    langs = []
    if ".py" in exts: langs.append("python")
    if ".html" in exts: langs.append("html")
    if ".css" in exts: langs.append("css")
    if ".js" in exts: langs.append("javascript")
    if ".ts" in exts: langs.append("ts")
    if ".tsx" in exts: langs.append("tsx")
    if ".json" in exts: langs.append("json")
    if ".md" in exts: langs.append("markdown")
    return langs

def cmd_project_register(name, root_path, proj_type="app", languages=None):
    data = load_projects()
    projects = data.get("projects", [])

    for p in projects:
        if p.get("name") == name:
            print(f"[brix] '{name}' already exists.")
            return

    root = Path(root_path).expanduser()
    try:
        root = root.resolve()
    except:
        pass

    if not root.is_dir():
        print(f"[brix] Warning: {root} is not a directory.")
        detected = []
    else:
        detected = detect_languages(root)

    if not languages:
        languages = detected

    entry = {
        "name": name,
        "type": proj_type,
        "path": str(root),
        "languages": languages,
    }

    projects.append(entry)
    data["projects"] = projects
    save_projects(data)

    print(f"[brix] Registered '{name}' at {root}")
    if languages:
        print(f"[brix] Detected: {', '.join(languages)}")

def cmd_project_init(name, root_path, proj_type="app", languages=None):
    cmd_project_register(name, root_path, proj_type, languages)
    cmd_project_scan(name)
    cmd_project_full_context(name)

# ------------------------------
# A. Project Scan
# ------------------------------

def cmd_project_scan(project_name):
    data = load_projects()
    projects = data.get("projects", [])
    project = next((p for p in projects if p.get("name") == project_name), None)
    if not project:
        print(f"[brix] Project '{project_name}' not found.")
        return

    root = Path(project["path"])
    if not root.is_dir():
        print(f"[brix] Invalid root: {root}")
        return

    scan = {
        "project": project_name,
        "root": str(root),
        "scanned_at": datetime.utcnow().isoformat() + "Z",
        "files": []
    }

    for file in root.rglob("*"):
        if file.is_file():
            rel = file.relative_to(root)

            try:
                text = file.read_text(encoding="utf-8", errors="replace")
                line_count = len(text.splitlines())
            except:
                line_count = None

            try:
                mtime = datetime.utcfromtimestamp(file.stat().st_mtime).isoformat() + "Z"
            except:
                mtime = None

            scan["files"].append({
                "path": str(rel),
                "size_bytes": file.stat().st_size,
                "lines": line_count,
                "language": guess_language(file),
                "modified": mtime
            })

    out = PROJECTS_DIR / project_name / "scan.json"
    save_json(out, scan)
    print(f"[brix] Scan saved to: {out}")

# ------------------------------
# B. Project Summary
# ------------------------------

def cmd_project_summary(project_name):
    data = load_projects()
    projects = data.get("projects", [])
    project = next((p for p in projects if p.get("name") == project_name), None)
    if not project:
        print(f"[brix] Project '{project_name}' not found.")
        return

    root = Path(project["path"])
    if not root.is_dir():
        print(f"[brix] Invalid path: {root}")
        return

    file_count = 0
    total_lines = 0
    largest_file = None
    largest_size = 0

    for file in root.rglob("*"):
        if file.is_file():
            file_count += 1
            size = file.stat().st_size

            try:
                text = file.read_text(encoding="utf-8", errors="replace")
                total_lines += len(text.splitlines())
            except:
                pass

            if size > largest_size:
                largest_size = size
                largest_file = file

    print(f"=== Summary: {project_name} ===")
    print(f"Type: {project.get('type')}")
    print(f"Root: {root}")
    print(f"Languages: {', '.join(project.get('languages', []))}")
    print(f"Files: {file_count}")
    print(f"Total lines: {total_lines}")
    if largest_file:
        print(f"Largest: {largest_file.name} ({largest_size} bytes)")

# ------------------------------
# C. Full Context
# ------------------------------

def cmd_project_full_context(project_name):
    data = load_projects()
    projects = data.get("projects", [])
    project = next((p for p in projects if p.get("name") == project_name), None)
    if not project:
        print(f"[brix] '{project_name}' not found.")
        return

    prefs = load_json(CONFIG_DIR / "preferences.json", {})
    env = load_json(CONFIG_DIR / "environment.json", {})
    memory = load_json(MEMORY_FILE, {"entries": []})
    rules = load_json(RULES_FILE, {"rules": []})

    scan_path = PROJECTS_DIR / project_name / "scan.json"
    if not scan_path.exists():
        cmd_project_scan(project_name)
    scan = load_json(scan_path, {"files": []})

    full = {
        "project": project,
        "preferences": prefs,
        "environment": env,
        "memory": memory.get("entries", [])[-20:],
        "rules": rules.get("rules", []),
        "scan": scan,
        "generated_at": datetime.utcnow().isoformat() + "Z"
    }

    out = CONTEXT_DIR / f"{project_name}_full_context.json"
    save_json(out, full)
    print(f"[brix] Full context saved to: {out}")

# ------------------------------
# Memory system
# ------------------------------

def cmd_memory_add(text):
    data = load_json(MEMORY_FILE, {"entries": []})
    data["entries"].append({
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "text": text
    })
    save_json(MEMORY_FILE, data)
    print("[brix] Memory added.")

def cmd_memory_show():
    data = load_json(MEMORY_FILE, {"entries": []})
    entries = data.get("entries", [])
    if not entries:
        print("[brix] Memory empty.")
        return
    for e in entries[-20:]:
        print(f"- {e['timestamp']}: {e['text']}")

# ------------------------------
# Rules
# ------------------------------

def cmd_rules_show():
    rules = load_json(RULES_FILE, {"description": "", "rules": []})
    print(json.dumps(rules, indent=2))

# ------------------------------
# Basic explain
# ------------------------------

def cmd_explain(file_path):
    path = Path(file_path)
    if not path.is_file():
        print(f"[brix] File not found: {path}")
        return

    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except:
        print("[brix] Could not read file.")
        return

    lang = guess_language(path)
    lines = len(text.splitlines())

    print(f"[brix] File: {path}")
    print(f"Language: {lang}")
    print(f"Lines: {lines}")
    print()
    print(text[:800])

# ------------------------------
# Improve (static diff)
# ------------------------------

def cmd_improve(file_path):
    path = Path(file_path)
    if not path.is_file():
        print(f"[brix] File not found: {path}")
        return

    diff_path = path.parent / f"{path.name}.brix.diff"
    diff_path.write_text(
        f"# improvements for {path}\n"
        f"# (static mode placeholder)\n"
    )
    print(f"[brix] Diff written: {diff_path}")

# ------------------------------
# AI explain / improve
# ------------------------------

def get_llm_config():
    return "http://localhost:11434/api/chat", "llama3"

def cmd_explain_ai(file_path):
    path = Path(file_path)
    if not path.is_file():
        print(f"[brix] Not found: {path}")
        return

    content = path.read_text(encoding="utf-8", errors="replace")

    url, model = get_llm_config()

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Explain this code."},
            {"role": "user", "content": content}
        ]
    }

    try:
        resp = requests.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        msg = data["message"]["content"]
        print(msg)
    except Exception as e:
        print(f"[brix] LLM error: {e}")

def cmd_improve_ai(file_path):
    path = Path(file_path)
    if not path.is_file():
        print(f"[brix] Not found: {path}")
        return

    content = path.read_text(encoding="utf-8", errors="replace")
    url, model = get_llm_config()

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Suggest improvements."},
            {"role": "user", "content": content}
        ]
    }

    try:
        resp = requests.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        msg = data["message"]["content"]
    except Exception as e:
        print(f"[brix] LLM error: {e}")
        return

    diff_path = path.parent / f"{path.name}.brix.ai.diff"
    diff_path.write_text(msg)
    print(f"[brix] AI diff: {diff_path}")

# ------------------------------
# Watcher (manual snapshot)
# ------------------------------

def cmd_watch_snapshot(project, file_path):
    path = Path(file_path)
    if not path.is_file():
        print(f"[brix] File not found: {path}")
        return

    content = path.read_text(encoding="utf-8", errors="replace")

    data = load_json(WATCH_INDEX, {"files": []})
    entry = next((e for e in data["files"] if e["project"] == project and e["path"] == str(path)), None)

    if not entry:
        entry = {"project": project, "path": str(path), "history": []}
        data["files"].append(entry)

    ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    snap_dir = WATCH_DIR / project
    snap_dir.mkdir(parents=True, exist_ok=True)

    snap_path = snap_dir / f"{ts}__{path.name}"
    snap_path.write_text(content, encoding="utf-8")

    entry["history"].append({"timestamp": ts, "snapshot": str(snap_path)})

    entry["history"] = entry["history"][-10:]  # keep last 10

    save_json(WATCH_INDEX, data)

    print(f"[brix] Snapshot: {snap_path}")

def cmd_watch_show(project, file_path):
    path = Path(file_path)
    data = load_json(WATCH_INDEX, {"files": []})

    entry = next((e for e in data["files"] if e["project"] == project and e["path"] == str(path)), None)
    if not entry:
        print("[brix] No snapshots.")
        return

    for h in entry["history"]:
        print(f"{h['timestamp']} -> {h['snapshot']}")

# ------------------------------
# MAIN
# ------------------------------

def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  brix settings")
        print("  brix project list")
        print("  brix project register <name> <path> [type]")
        print("  brix project init <name> <path> [type]")
        print("  brix project scan <name>")
        print("  brix project summary <name>")
        print("  brix project full-context <name>")
        print("  brix memory add \"text\"")
        print("  brix memory show")
        print("  brix rules show")
        print("  brix explain <file>")
        print("  brix improve <file>")
        print("  brix explain-ai <file>")
        print("  brix improve-ai <file>")
        print("  brix watch snapshot <project> <file>")
        print("  brix watch show <project> <file>")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "project":
        if len(sys.argv) < 3:
            print("Usage: brix project <subcommand>")
            return
        sub = sys.argv[2]

        if sub == "list":
            cmd_project_list()

        elif sub == "register":
            if len(sys.argv) >= 5:
                cmd_project_register(sys.argv[3], sys.argv[4])
            else:
                print("Usage: brix project register <name> <path>")

        elif sub == "init":
            if len(sys.argv) >= 5:
                cmd_project_init(sys.argv[3], sys.argv[4])
            else:
                print("Usage: brix project init <name> <path>")

        elif sub == "scan":
            if len(sys.argv) >= 4:
                cmd_project_scan(sys.argv[3])
            else:
                print("Usage: brix project scan <name>")

        elif sub == "summary":
            if len(sys.argv) >= 4:
                cmd_project_summary(sys.argv[3])
            else:
                print("Usage: brix project summary <name>")

        elif sub == "full-context":
            if len(sys.argv) >= 4:
                cmd_project_full_context(sys.argv[3])
            else:
                print("Usage: brix project full-context <name>")

        else:
            print("Unknown project subcommand.")

    elif cmd == "memory":
        if len(sys.argv) >= 3 and sys.argv[2] == "add":
            cmd_memory_add(" ".join(sys.argv[3:]))
        elif len(sys.argv) >= 3 and sys.argv[2] == "show":
            cmd_memory_show()
        else:
            print("Usage: brix memory add|show")

    elif cmd == "rules":
        cmd_rules_show()

    elif cmd == "explain":
        if len(sys.argv) >= 3:
            cmd_explain(" ".join(sys.argv[2:]))
        else:
            print("Usage: brix explain <file>")

    elif cmd == "improve":
        if len(sys.argv) >= 3:
            cmd_improve(" ".join(sys.argv[2:]))
        else:
            print("Usage: brix improve <file>")

    elif cmd == "explain-ai":
        if len(sys.argv) >= 3:
            cmd_explain_ai(" ".join(sys.argv[2:]))
        else:
            print("Usage: brix explain-ai <file>")

    elif cmd == "improve-ai":
        if len(sys.argv) >= 3:
            cmd_improve_ai(" ".join(sys.argv[2:]))
        else:
            print("Usage: brix improve-ai <file>")

    elif cmd == "watch":
        if len(sys.argv) >= 3:
            sub = sys.argv[2]

            if sub == "snapshot" and len(sys.argv) >= 5:
                cmd_watch_snapshot(sys.argv[3], " ".join(sys.argv[4:]))
            elif sub == "show" and len(sys.argv) >= 5:
                cmd_watch_show(sys.argv[3], " ".join(sys.argv[4:]))
            else:
                print("Usage: brix watch snapshot/show <project> <file>")
        else:
            print("Usage: brix watch snapshot/show <project> <file>")

    else:
        print("[brix] Unknown command.")

# ------------------------------
# ENTRY
# ------------------------------

if __name__ == "__main__":
    main()
