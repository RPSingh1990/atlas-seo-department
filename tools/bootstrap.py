#!/usr/bin/env python3
"""Put Atlas to work on this machine.

Reads config/atlas.env (paths and public values, no secrets), renders the
template into a running copy, and places each part where the playbook and the
checkers expect it. Existing files are never overwritten unless --force is
given. The only file created with secrets in mind is an EMPTY secrets template.

Usage:
  python3 tools/bootstrap.py                 use config/atlas.env
  python3 tools/bootstrap.py --env FILE      use another values file
  python3 tools/bootstrap.py --force         also replace existing copies
"""
import argparse
import os
import pathlib
import secrets
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import render  # noqa: E402

SRC = pathlib.Path(__file__).resolve().parent.parent
LIVE_MEMORY = {  # template -> the file the playbook reads
    "LEDGER.md": "LEDGER.md", "PLAN.md": "PLAN.md", "TOPICS.md": "TOPICS.md",
    "EXPERIMENTS.md": "EXPERIMENTS.md", "QUEUE.md": "QUEUE.md", "POSTS.md": "POSTS.md",
    "heartbeat.json": "heartbeat.json", "voice.md": "voice.md",
}
SKILLS = ["publish-essay", "linkedin-post", "gsc-request-indexing"]
HOOK_TOOL_FILES = ["hook_check.py", "li_counts.py"]


def copy_if_absent(src: pathlib.Path, dst: pathlib.Path, force: bool, log: list) -> None:
    if dst.exists() and not force:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    log.append(f"  wrote {dst}")


def tree_if_absent(src: pathlib.Path, dst: pathlib.Path, force: bool, log: list) -> None:
    for p in sorted(src.rglob("*")):
        if p.is_file():
            copy_if_absent(p, dst / p.relative_to(src), force, log)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", default=str(SRC / "config" / "atlas.env"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    env_file = pathlib.Path(args.env).expanduser()
    if not env_file.exists():
        env_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SRC / "config" / "atlas.example.env", env_file)
        print(f"bootstrap: created {env_file} from the example. Edit the paths and domain, run again.")
        return 1
    values = render.load_env(env_file)
    home = pathlib.Path.home()
    values.setdefault("HOME", str(home))
    values.setdefault("ATLAS_HOME", str(home / "atlas"))
    values.setdefault("CONFIG_DIR", str(home / ".config" / "atlas"))
    values.setdefault("BRIDGE_DIR", str(home / "agent-bridge"))
    values.setdefault("TOOLS_DIR", str(home / "tools"))
    values.setdefault("SKILLS_DIR", str(home / ".zcode" / "skills"))
    values.setdefault("WORKSPACE", str(home))
    atlas_home = pathlib.Path(values["ATLAS_HOME"]).expanduser()
    site_dir = pathlib.Path(values.get("SITE_DIR") or atlas_home / "site-starter").expanduser()
    values["SITE_DIR"] = str(site_dir)
    config_dir = pathlib.Path(values["CONFIG_DIR"]).expanduser()
    bridge_dir = pathlib.Path(values["BRIDGE_DIR"]).expanduser()
    tools_dir = pathlib.Path(values["TOOLS_DIR"]).expanduser()
    skills_dir = pathlib.Path(values["SKILLS_DIR"]).expanduser()
    if not values.get("SITE_URL", "").startswith("https://"):
        print(f"bootstrap: SITE_URL must start with https:// (got '{values.get('SITE_URL', '')}')")
        return 1

    print(f"bootstrap: running copy -> {atlas_home}")
    count, missing = render.render(SRC, atlas_home, values, optional={"VISITOR_LOG_URL"})
    print(f"bootstrap: {count} files rendered")
    if missing:
        print("bootstrap: these keys are empty in atlas.env, so their tokens were left in place:")
        for token in sorted(missing):
            print(f"  {{{{{token}}}}}")
        return 1
    log = []

    # 1. secrets: a private directory and an EMPTY template. Values go in by hand.
    config_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(config_dir, 0o700)
    secrets_file = config_dir / "atlas.env"
    if not secrets_file.exists():
        shutil.copy2(SRC / "config" / "secrets.example.env", secrets_file)
        os.chmod(secrets_file, 0o600)
        print(f"bootstrap: empty secrets file created at {secrets_file} (fill values by hand, see ATLAS.md)")

    # 2. the department folder inside the site: law, live memory files, reports
    seo = site_dir / "seo"
    tree_if_absent(atlas_home / "law", seo, args.force, log)
    tree_if_absent(atlas_home / "reports", seo, args.force, log)
    for template, live in LIVE_MEMORY.items():
        copy_if_absent(atlas_home / "memory-templates" / template, seo / live, args.force, log)
    tree_if_absent(atlas_home / "personas", seo / "personas", args.force, log)
    git_dir = site_dir / ".git"
    if git_dir.exists():
        exclude = git_dir / "info" / "exclude"
        text = exclude.read_text(encoding="utf-8") if exclude.exists() else ""
        if "/seo/\n" not in text and "/seo/" not in text.split():
            exclude.parent.mkdir(parents=True, exist_ok=True)
            exclude.write_text(text + ("\n" if text and not text.endswith("\n") else "") + "/seo/\n", encoding="utf-8")
            print("bootstrap: seo/ added to .git/info/exclude (department files stay local, as the playbook requires)")
    (seo / "results").mkdir(exist_ok=True)

    # 3. checkers and makers into the site's scripts/ folder, where they find src/ and public/
    for script in sorted((atlas_home / "site-scripts").glob("*.py")):
        copy_if_absent(script, site_dir / "scripts" / script.name, args.force, log)

    # 4. IndexNow key: one random key per site, served at the root as IndexNow requires
    key_file = seo / "indexnow-key.txt"
    if not key_file.exists():
        key = secrets.token_hex(16)
        key_file.write_text(key + "\n", encoding="utf-8")
        os.chmod(key_file, 0o600)
        (site_dir / "public").mkdir(parents=True, exist_ok=True)
        (site_dir / "public" / f"{key}.txt").write_text(key + "\n", encoding="utf-8")
        print("bootstrap: IndexNow key created (seo/indexnow-key.txt, and a public copy at the site root)")

    # 5. hook checker, page speed tool, skills
    for name in HOOK_TOOL_FILES:
        copy_if_absent(atlas_home / "tools" / "hook-check" / name, tools_dir / "hook-check" / name, args.force, log)
    for name in SKILLS:
        tree_if_absent(atlas_home / "skills" / name, skills_dir / name, args.force, log)

    # 6. the bridge folders (another agent may write viewers into the first one)
    for folder in ["alfred-to-atlas", "atlas-to-alfred"]:
        (bridge_dir / folder).mkdir(parents=True, exist_ok=True)
        (bridge_dir / folder / ".gitignore").write_text("*\n", encoding="utf-8")
    copy_if_absent(atlas_home / "bridge" / "CONTRACT.md", bridge_dir / "CONTRACT.md", False, [])
    status = bridge_dir / "STATUS.json"
    if not status.exists():
        status.write_text('{"last_run": null, "last_success": null, "last_error": null}\n', encoding="utf-8")

    for line in log[:40]:
        print(line)
    print(f"""
bootstrap: done.
  running copy : {atlas_home}
  site         : {site_dir}
  department   : {seo}
  secrets      : {config_dir} (empty template, fill by hand)
Next: install-tools.sh for the borrowed tools, then run the proof commands in
ATLAS.md ("Prove it works").""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
