#!/usr/bin/env python3
"""build_posts — the hybrid seam between paperkit (integrity) and mkdocs (chrome).

For each post project under posts/*/ (a directory with a paper.toml):

  1. PROJECT it   — paperkit projects the claim-DAG to the project's paper.md.
  2. GATE it      — paperkit verifies the projection, runs every claim's witness,
                    checks coverage.  A red gate aborts the build: an unverified
                    post does not publish.
  3. PUBLISH it   — read the [blog] table, prepend the YAML front-matter mkdocs
                    wants, and write the gated prose to its docs/ destination.

paperkit owns whether the post is TRUE; this seam owns the front-matter metadata;
mkdocs owns the site.  Run from anywhere:

    python3 scripts/build_posts.py            # build every post
    python3 scripts/build_posts.py --check    # fail if any published file is stale

The paperkit engine is found via $PAPERKIT_ENGINE, defaulting to a sibling clone.
Use the same interpreter paperkit needs (mise's Python 3.14).
"""
from __future__ import annotations

import os
import subprocess
import sys
import tomllib
from pathlib import Path

# The web rendering — intra-page anchors and woven fragment links — is the projector's
# `--target web` mode (it owns the claim-DAG topology, so it places the links).  The seam
# just asks for it; paper.md stays the pandoc-cited, gated artifact.
def web_body(project: Path) -> str:
    out = subprocess.run([sys.executable, str(ENGINE / "project.py"), "--target", "web", "-o", "-", "."],
                         cwd=project, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"web projection failed for {project.name}: {out.stderr}")
    return out.stdout

ROOT = Path(__file__).resolve().parents[1]
POSTS = ROOT / "posts"
ENGINE = Path(os.environ.get("PAPERKIT_ENGINE", Path.home() / "github" / "paperkit" / "paperkit"))


def front_matter(paper: dict, blog: dict) -> str:
    """The YAML header mkdocs reads — title/date/categories from the project's config."""
    lines = ["---", f'title: "{paper.get("title", "Untitled")}"']
    if blog.get("date"):
        lines.append(f'date: {blog["date"]}')
    if blog.get("categories"):
        lines.append("categories:")
        lines += [f"  - {c}" for c in blog["categories"]]
    lines += ["---", ""]
    return "\n".join(lines)


def run(args: list[str], cwd: Path) -> int:
    return subprocess.run([sys.executable, *args], cwd=cwd).returncode


def build_one(project: Path, check: bool) -> bool:
    cfg = tomllib.loads((project / "paper.toml").read_text())
    paper, blog = cfg.get("paper", {}), cfg.get("blog", {})
    if not blog.get("out"):
        print(f"  skip {project.name}: no [blog].out destination", file=sys.stderr)
        return True

    # 1 + 2: project, then gate.  A red gate stops this post from publishing.
    if run([str(ENGINE / "project.py"), "."], project) != 0:
        print(f"  FAIL {project.name}: projection failed", file=sys.stderr)
        return False
    if run([str(ENGINE / "gate.py"), "."], project) != 0:
        print(f"  FAIL {project.name}: gate is red — not publishing", file=sys.stderr)
        return False

    # 3: publish front-matter + the gated prose to the docs/ destination.
    published = front_matter(paper, blog) + web_body(project)
    dest = ROOT / blog["out"]

    if check:
        current = dest.read_text() if dest.exists() else None
        if current != published:
            print(f"  STALE {blog['out']} — re-run build_posts.py", file=sys.stderr)
            return False
        print(f"  ok {blog['out']} (up to date)")
        return True

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(published)
    print(f"  wrote {blog['out']}")
    return True


def main(argv: list[str]) -> int:
    check = "--check" in argv
    projects = sorted(p.parent for p in POSTS.glob("*/paper.toml"))
    if not projects:
        print("build_posts: no posts/*/paper.toml found", file=sys.stderr)
        return 1
    ok = all(build_one(p, check) for p in projects)
    print("build_posts: OK" if ok else "build_posts: FAIL", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
