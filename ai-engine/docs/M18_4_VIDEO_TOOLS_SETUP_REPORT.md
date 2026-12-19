# NAZAR M18.4 – Video Production Tools Setup Report

**Date:** 2026-12-19
**Workspace:** `<repo>`
**Scope:** Isolated setup and verification of Lemo-Opuscar, librosa, and Video ShotCraft without modifying NAZAR backend, frontend, or AI engine environments.

---

## 1. Environment Summary

| Component | Status | Version / Details |
| :--- | :--- | :--- |
| Python | Available | `3.15.1` |
| Node.js | Available | `v22.23.4` |
| npm | Available | `10.9.9` |
| Git | Available | `2.45.1.windows.1` |
| FFmpeg | **Missing** | Not found on `PATH` |
| FFprobe | **Missing** | Not found on `PATH` |

---

## 2. Tool Status & Verification

| Tool | Final Status | Source | Location |
| :--- | :--- | :--- | :--- |
| **Lemo-Opuscar** | **PARTIAL** | `https://github.com/lemomo-ai/lemo-opuscar` | `C:\Users\rabit.mansuri\.gemini\antigravity\skills\lemo-opuscar\SKILL.md` |
| **librosa** | **INSTALLED** | `https://pypi.org/project/librosa/` | `<repo>\ai-engine\video-tools\.venv` |
| **Video ShotCraft** | **PARTIAL** | `https://github.com/Vincentwei1021/video-shotcraft` | `C:\Users\rabit.mansuri\.gemini\antigravity\skills\video-shotcraft\SKILL.md` |

---

### 2.1 Lemo-Opuscar — `PARTIAL`
- **Repository:** `lemomo-ai/lemo-opuscar`
- **Installed Files:** `SKILL.md` (3,608 bytes) downloaded from `plugin/skills/lemo-opuscar/SKILL.md` into `C:\Users\rabit.mansuri\.gemini\antigravity\skills\lemo-opuscar\SKILL.md`.
- **Compatibility & Limitations:**
  - Designed primarily as a Claude Code plugin (`.claude-plugin`).
  - `SKILL.md` is placed in Antigravity's global skills directory (`~/.gemini/antigravity/skills/`), so it will be discoverable on the next session start, but it is **not** a native Antigravity Marketplace plugin.
  - Full rendering workflows require **FFmpeg/FFprobe** (currently missing from `PATH`) and optional Python/Node dependencies from the repository.

### 2.2 librosa — `INSTALLED`
- **Environment:** Isolated Python virtual environment at `ai-engine/video-tools/.venv` (NAZAR's `ai-engine`, `backend`, and `frontend` environments were not modified).
- **Installed Packages:** `librosa==1.1.0`, `soundfile==0.14.0`, `numpy==2.5.5`, `scipy==1.18.1`, `numba==0.68.1`, `scikit-learn==1.10.0`, `soxr==1.2.0`.
- **Verification Evidence:**
  - Executed inline verification script using `ai-engine/video-tools/.venv/Scripts/python.exe` with a synthetic 2.50s WAV file (1.0s 440Hz tone + 0.5s silence + 1.0s 440Hz tone):
    - `librosa.load` & `librosa.get_duration`: `sr=22050, duration=2.50s`
    - `librosa.effects.split(y, top_db=30)`: `non_silent_intervals=2`
    - Waveform metrics: `rms=0.3162, peak=0.5000`

### 2.3 Video ShotCraft — `PARTIAL`
- **Repository:** `Vincentwei1021/video-shotcraft`
- **Installed Files:** `SKILL.md` (23,235 bytes) downloaded from `main/SKILL.md` into `C:\Users\rabit.mansuri\.gemini\antigravity\skills\video-shotcraft\SKILL.md`.
- **Compatibility & Limitations:**
  - Designed for Claude Code / Codex with Remotion (`package.json` / `template/` / `assets/`).
  - `SKILL.md` is installed globally for Antigravity skill discovery in new sessions, but Remotion project dependencies, shot templates, and **FFmpeg/FFprobe** are not yet installed.

---

## 3. Next Steps / Manual Prerequisites

1. **Install FFmpeg & FFprobe** and add them to Windows `PATH` (required by both Lemo-Opuscar and Video ShotCraft for video/audio rendering).
2. **Start a new Antigravity session** (or reload skills) so `~/.gemini/antigravity/skills/lemo-opuscar` and `~/.gemini/antigravity/skills/video-shotcraft` are indexed in the active `<skills>` context.
3. **Remotion setup (when ready to render):** Initialize an isolated Remotion project directory if using Video ShotCraft for final MP4 rendering.
