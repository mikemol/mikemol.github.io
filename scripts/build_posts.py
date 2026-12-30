"""build_posts: the seam between paperkit (integrity) and mkdocs (chrome).

For each post project under posts/*/ (a directory with a paper.toml):

  1. PROJECT it: paperkit projects the claim-DAG to the project's paper.md.
  2. GATE it: paperkit verifies the projection, runs every claim's witness and
     checks coverage. A red gate aborts the build: an unverified post does not
     publish.
  3. PUBLISH it: read the [blog] table, prepend the YAML front matter mkdocs
     wants, and write the gated prose to its docs/ destination.

paperkit owns whether the post is TRUE; this seam owns the front-matter
metadata; mkdocs owns the site.

    uv run python scripts/build_posts.py            # build every post
    uv run python scripts/build_posts.py --check    # fail if a post is stale

The paperkit engine is this repo's own dependency, pinned to a commit in
uv.lock, so a post is certified by a recorded engine and never by a sibling
checkout's working tree.
"""

from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _capture(args: list[str], project: Path, what: str) -> str:
    """Run this interpreter with args in project and return what it printed."""
    out = subprocess.run(
        [sys.executable, *args],
        check=False,
        cwd=project,
        capture_output=True,
        text=True,
    )
    if out.returncode != 0:
        message = f"{what} failed for {project.name}: {out.stderr}"
        raise RuntimeError(message)
    return out.stdout


def web_body(project: Path) -> str:
    """Project the post for the web.

    The web rendering (intra-page anchors and woven fragment links) is the
    projector's `--target web` mode: it owns the claim-DAG topology, so it places
    the links. paper.md stays the pandoc-cited, gated artifact.

    A claim may link to another claim as `[words](@key)`. The engine copies that
    through unchanged, and a browser reads it as a file that does not exist, so it
    becomes the same in-page anchor the engine's own cross-references use.

    Returns:
        The Markdown body.

    """
    args = ["-m", "paperkit.project", "--target", "web", "-o", "-", "."]
    body = _capture(args, project, "web projection").replace("](@", "](#")
    _refuse_dangling_anchors(body, project)
    return body


def _refuse_dangling_anchors(body: str, project: Path) -> None:
    """Refuse an in-page link whose anchor is not in the body.

    Raises:
        RuntimeError: a link would go nowhere.

    """
    for link in body.split("](#")[1:]:
        key = link.partition(")")[0]
        if f'id="{key}"' not in body:
            message = f"{project.name}: a link points at no anchor: #{key}"
            raise RuntimeError(message)


def _witness(project: Path) -> str:
    """Name the script a project's claim command runs: `python3 <script> {target}`.

    Returns:
        The script's path inside the project.

    Raises:
        RuntimeError: the command does not have that shape.

    """
    cfg = tomllib.loads((project / "paper.toml").read_text(encoding="utf-8"))
    cmd = str(cfg.get("checks", {}).get("claim", {}).get("cmd", ""))
    words = cmd.split()
    if len(words) > 1 and words[1].endswith(".py"):
        return words[1]
    message = f"{project.name}: [checks.claim].cmd names no witness script: {cmd!r}"
    raise RuntimeError(message)


def compose_tables(body: str, project: Path, tables: dict[str, str]) -> str:
    """Insert each emitted table under its rubric section.

    THE TABLE IS A PROJECTION AND NEVER A SOURCE. `[tables]` in paper.toml maps a
    rubric section key to a `--emit-table` mode of the project's witness; the
    witness owns the rows and this composes them into the document. No cell is
    hand-typed anywhere.

    The tables are composed here rather than carried in a claim because paperkit
    rewrites a pipe table's separator row inside a claim field and destroys the
    table (friction-claim-table-separator-becomes-emdash). The raw-comment hatch
    would evade that rewrite and is deliberately unused: text outside the
    claim-DAG cannot be graded.

    Returns:
        The body with every declared table in place.

    Raises:
        RuntimeError: a declared section is missing from the rubric or the
            projection.

    """
    if not tables:
        return body
    headings = dict(_rubric(project))
    for key, mode in tables.items():
        title = headings.get(key)
        if title is None:
            message = f"[tables] names section {key!r}, absent from rubric.tsv"
            raise RuntimeError(message)
        args = [_witness(project), "--emit-table", mode]
        table = _capture(args, project, f"emit-table {mode}")
        marker = f"## {title}\n"
        if marker not in body:
            message = f"section heading {title!r} not in projection"
            raise RuntimeError(message)
        head, _, rest = body.partition(marker)
        # Drop the projector's empty-section placeholder; the table IS the content.
        rest = rest.replace(
            "<!-- structural section: connective prose, no required claim atom -->\n",
            "",
            1,
        )
        # A blank line must follow the table: without one, Markdown reads the next
        # heading or paragraph as another row.
        body = head + marker + "\n" + table.strip() + "\n\n" + rest.lstrip("\n")
    _refuse_unended_tables(body, project)
    return body


def _refuse_unended_tables(body: str, project: Path) -> None:
    """Refuse a table whose next line is neither a row nor blank.

    Raises:
        RuntimeError: a line would be swallowed into the table above it.

    """
    above = ""
    for line in body.splitlines():
        if above.startswith("|") and line.strip() and not line.startswith("|"):
            message = f"{project.name}: a table swallows the line {line[:60]!r}"
            raise RuntimeError(message)
        above = line


def _rubric(project: Path) -> list[tuple[str, str]]:
    """Read the section roster the projector uses from rubric.tsv.

    Returns:
        (key, heading) pairs in file order.

    """
    rows = []
    for line in (project / "rubric.tsv").read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        key, _, title = line.partition("\t")
        if title:
            rows.append((key.strip(), title.strip()))
    return rows


def front_matter(paper: dict[str, str], blog: dict[str, object]) -> str:
    """Build the YAML header mkdocs reads from the project's config.

    Returns:
        The header, ending in a newline.

    """
    # A quote or backslash in a title would end or bend the YAML string.
    title = str(paper.get("title", "Untitled")).replace("\\", "\\\\")
    title = title.replace('"', '\\"')
    lines = ["---", f'title: "{title}"']
    if blog.get("date"):
        lines.append(f"date: {blog['date']}")
    categories = blog.get("categories")
    if isinstance(categories, list):
        lines.append("categories:")
        lines += [f"  - {c}" for c in categories]
    lines += ["---", ""]
    return "\n".join(lines)


def run(args: list[str], cwd: Path) -> int:
    """Run this interpreter with args in cwd, output passing through.

    Returns:
        The exit status.

    """
    return subprocess.run([sys.executable, *args], check=False, cwd=cwd).returncode


def build_one(project: Path, *, check: bool, root: Path = ROOT) -> bool:
    """Project, gate and publish one post into the site under root.

    Returns:
        True when the post was published, is up to date, or has no destination.

    """
    cfg = tomllib.loads((project / "paper.toml").read_text(encoding="utf-8"))
    blog = cfg.get("blog", {})
    target = blog.get("dest")
    if not target:
        sys.stderr.write(f"  skip {project.name}: no [blog].dest destination\n")
        return True

    # A check writes nothing: projecting first would repair a stale paper.md and
    # then find it current. The gate compares paper.md with the projection.
    if not check and run(["-m", "paperkit.project", "."], project) != 0:
        sys.stderr.write(f"  FAIL {project.name}: projection failed\n")
        return False
    if run(["-m", "paperkit.gate", "."], project) != 0:
        sys.stderr.write(f"  FAIL {project.name}: gate is red, not publishing\n")
        return False

    published = front_matter(cfg.get("paper", {}), blog) + compose_tables(
        web_body(project), project, cfg.get("tables", {})
    )
    dest = root / str(target)

    if check:
        current = dest.read_text(encoding="utf-8") if dest.exists() else None
        if current != published:
            sys.stderr.write(f"  STALE {target}: re-run build_posts.py\n")
            return False
        sys.stdout.write(f"  ok {target} (up to date)\n")
        return True

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(published, encoding="utf-8")
    sys.stdout.write(f"  wrote {target}\n")
    return True


def main(argv: list[str]) -> int:
    """Build or check every post project.

    Returns:
        0 when every post passed, 1 otherwise.

    """
    check = "--check" in argv
    # A copy of this script pinned elsewhere judges the tree it is pointed at.
    root = Path(argv[argv.index("--root") + 1]).resolve() if "--root" in argv else ROOT
    projects = sorted(p.parent for p in (root / "posts").glob("*/paper.toml"))
    if not projects:
        sys.stderr.write(f"build_posts: no posts/*/paper.toml under {root}\n")
        return 1
    ok = all(build_one(p, check=check, root=root) for p in projects)
    sys.stderr.write("build_posts: OK\n" if ok else "build_posts: FAIL\n")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
