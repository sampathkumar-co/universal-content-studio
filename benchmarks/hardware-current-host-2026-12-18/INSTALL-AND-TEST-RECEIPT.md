# Local install and test receipt

- The public GitHub branch `integration/creative-editing` points to commit `37a17a6240585013de68048aaf1520580980a362`, tree `98ad2b79afc3380a2d41cc489857644d761320c6`.
- Fresh **local/offline** clone used its local commit `f390eb7d4eb5fcafb0f3bda9e606ee4045f7533f` (same commit subject). Its tree SHA was also `98ad2b79afc3380a2d41cc489857644d761320c6`, matching the published commit exactly.
- Installer verified every file against `MANIFEST.json`, installed to isolated project `.agents/skills/universal-content-studio` and `.claude/skills/universal-content-studio`, then both passed `install.py --check`.
- `python -m unittest discover -s universal-content-studio -p test_*.py -v`: **31 tests passed**. Existing FFmpeg was added to only this process's PATH. The initial run without PATH had six `FileNotFoundError` errors and was discarded. No tracked skill source file changed.
- Live skill discovery was not checked by invoking another model; Claude Code CLI is absent. Project install passed; live discovery remains unverified.
