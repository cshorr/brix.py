# Brix-CLI

Brix is a personal developer toolkit designed to help Me work faster, stay organized,
and build future AI-assisted workflows.

This is a local-first command-line tool that manages:
Brix is my personal command-line system for organizing projects, generating context for AI coding tools, and automating repetitive developer tasks. It runs fully on my machine — no cloud dependencies, no tracking, no accounts.

Brix currently supports:

Project registration & indexing

Context packet generation (for offline/local AI assistants)

Memory logging (quick notes and decisions)

Rule storage

File explainers (static and AI-assisted)

Code improvement diffs

Snapshot-based file history

Optional file-watch daemon

Fully local storage on P:/ drive

I designed Brix so my development tools become smarter and faster over time.


Simple, lightweight, and ready to run.

🔧 Core Features
## 1. Project Management
   python brix.py project list
   python brix.py project register <name> <path> [type]
   python brix.py project init <name> <path> [type]
   python brix.py project scan <name>
   python brix.py project summary <name>
   python brix.py project full-context <name>

## 2. Memory Log
   python brix.py memory add "Some note"
   python brix.py memory show

## 3. File Explanation

Static:

python brix.py explain <file>


AI-assisted:

python brix.py explain-ai <file>

## 4. Code Improvement

   python brix.py improve <file>
   python brix.py improve-ai <file>


Produces diff files such as:

app.js.brix.diff

## 5. Snapshots & Watcher
   python brix.py watch snapshot <project> <file>
   python brix.py watch show <project> <file>
   python brix.py watch daemon

📂 Storage Layout
P:\Brix\
│
├── config/
├── memory/
├── rules/
├── projects/
├── context/
└── watcher/


Fully local. Easy to back up. Easy to migrate.

🧭 Why I Built This

I wanted a personal developer toolkit that:

reduces repetitive work

organizes project data cleanly

supports offline AI workflows

helps me code faster and more efficiently

Brix is an evolving toolset designed around one principle:

Make development faster, not harder.

🛠 Roadmap

Sleep/wake commands

Node.js backend integration

Offline AI pipelines

Auto-fix mode

Multi-project analysis

## 📜 License

This repository is part of my personal developer portfolio.  
You’re welcome to explore the code, but redistribution or commercial use  
is not allowed without my permission.



