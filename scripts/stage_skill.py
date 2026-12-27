"""Stage the exact Skill in a new project-scoped directory.
No upload, account changes, global install, environment install, or activation claim.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys
from workflow import verify_package

ROOT = Path(__file__).resolve().parents[1]
DIRECTORIES = {"codex": ".agents", "claude-code": ".claude"}


def stage(source, project, target):
    source, project = Path(source).resolve(), Path(project).resolve()
    if not project.is_dir():
        raise ValueError("Choose an existing isolated test project directory")
    if project == source or source in project.parents or project in source.parents:
        raise ValueError("Project and source package must be separate")
    if target not in DIRECTORIES:
        raise ValueError("Unsupported local staging target")
    if verify_package(source)["status"] != "PASS":
        raise ValueError("Package manifest mismatch")
    # Never write through an existing symlink or replace an installed candidate.
    base = project / DIRECTORIES[target]
    skills = base / "skills"
    dest = skills / "personal-ppt-design"
    for p in (base, skills, dest):
        if p.is_symlink():
            raise ValueError("Refusing symlink in staging path")
    if dest.exists():
        raise FileExistsError("Existing Skill is protected; use a fresh project")
    if any(p.is_symlink() for p in source.rglob("*") if not {".git", ".venv"} & set(p.relative_to(source).parts)):
        raise ValueError("Refusing symlink in Skill package")
    skills.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git", ".venv", ".DS_Store"))
    result = verify_package(dest)
    if result["status"] != "PASS":
        raise RuntimeError("Staged candidate failed manifest verification; leave it isolated for inspection")
    return {"target": target, "location": str(dest), "manifest": result,
            "activation": "NOT RUN", "status": "STAGED"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target", required=True, choices=DIRECTORIES)
    p.add_argument("--project", required=True, type=Path)
    a = p.parse_args()
    try:
        print(json.dumps(stage(ROOT, a.project, a.target), ensure_ascii=False, indent=2))
    except (ValueError, OSError, RuntimeError) as e:
        print(f"Staging blocked: {e}", file=sys.stderr)
        sys.exit(1)
