"""The doit tasks that generate the site's posts, diagram renders and blog index."""

from __future__ import annotations

import os
import pathlib
import re
import shutil
import subprocess
import sys
import tomllib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator

# Define the base directory for all documentation
DOCS_DIR = pathlib.Path("docs")
POSTS_DIR = pathlib.Path("posts")


# THE RENDERER IS PINNED TO AN IMAGE THIS REPO BUILDS (Containerfile.render).
# A .dot does not determine its own picture: graphviz 2.38 and 14.1.2 lay the same
# source out with zero shared geometry, so the renderer is a source input, and
# leaving it to the host split this corpus into 29 files from 2014 and 10 from now.
# The host ALSO cannot render 12 of them at all: Ubuntu ships graphviz without
# libgvplugin-neato-layout, so circo/fdp/neato/osage/patchwork/twopi fail outright.
# Building the image answers both without sudo and without adopting a third version.
RENDER_IMAGE = "localhost/mikemol-render:14.1.2"


def _render_prefix() -> list[str]:
    """Return the argv prefix that runs `dot` inside the pinned image.

    Falls back to the host binary (an empty prefix) when podman or the image is
    unavailable, so a checkout without a built image still renders the
    `dot`-layout diagrams instead of failing: an unavailable tool must degrade,
    not block. CI sets REQUIRE_PINNED_RENDERER, where a silent fallback would
    publish pictures the pinned renderer never drew.
    """
    prefix = _pinned_prefix()
    if not prefix and os.environ.get("REQUIRE_PINNED_RENDERER"):
        message = f"the pinned renderer {RENDER_IMAGE} is not available"
        raise RuntimeError(message)
    return prefix


def _pinned_prefix() -> list[str]:
    """Return the podman argv prefix, or [] when the pinned image cannot run."""
    if not shutil.which("podman"):
        return []
    try:
        r = subprocess.run(
            ["podman", "image", "exists", RENDER_IMAGE], check=False, timeout=30
        )
        if r.returncode != 0:
            return []
    except OSError, subprocess.SubprocessError:
        return []
    return [
        "podman",
        "run",
        "--rm",
        "-v",
        f"{pathlib.Path.cwd()}:/work:z",
        "-w",
        "/work",
        RENDER_IMAGE,
    ]


_RENDER = _render_prefix()


def _find_oxipng() -> str | None:
    """Return the absolute path to oxipng, or None; mise owns it (see mise.toml).

    Resolved once, by path rather than by shell lookup, because doit's actions run
    under /bin/sh without mise's shims on PATH. `mise which` is the authority; a
    bare PATH hit is accepted as a fallback for a checkout that manages it another
    way. None is a supported state: the render still happens, unoptimized.
    """
    try:
        r = subprocess.run(
            ["mise", "which", "oxipng"],
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except OSError, subprocess.SubprocessError:
        pass
    return shutil.which("oxipng")


_OXIPNG = _find_oxipng()

# CI requires its pinned tools: without the optimizer it would publish PNGs that a
# local build would not have produced, and say nothing.
if not _OXIPNG and os.environ.get("REQUIRE_PINNED_RENDERER"):
    _MISSING = "oxipng is not available; see mise.toml"
    raise RuntimeError(_MISSING)


def _post_projects() -> list[tuple[pathlib.Path, pathlib.Path]]:
    """List (project_dir, published_path) for every posts/*/paper.toml.

    THE DESTINATION IS READ FROM THE PROJECT, NOT HARDCODED. `[blog].dest` is the
    same field scripts/build_posts.py:build_one reads; duplicating the path here
    would be a second roster that drifts from the one the seam actually writes.
    """
    out = []
    for cfg_path in sorted(POSTS_DIR.glob("*/paper.toml")):
        try:
            cfg = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
        except OSError, tomllib.TOMLDecodeError:
            continue
        dest = cfg.get("blog", {}).get("dest")
        if dest:
            out.append((cfg_path.parent, pathlib.Path(dest)))
    return out


def task_posts() -> Iterator[dict[str, object]]:
    """Project and gate each posts/*/ paperkit project, then publish it under docs/.

    WITHOUT THIS TASK THE SEAM NEVER RAN ON A REAL BUILD. mkdocs calls
    hooks.py:on_pre_build -> doit, and nothing else invokes build_posts.py.

    Yields:
        One doit subtask per post project.

    """
    for project, dest in _post_projects():
        deps = [
            p
            for p in sorted(project.rglob("*"))
            if p.is_file() and p.name != ".delta-cache.json"
        ]
        yield {
            "name": project.name,
            "file_dep": deps,
            "targets": [dest],
            # build_posts.py builds every project in one pass; running it per
            # project is idempotent and keeps each target attributable.
            "actions": [[sys.executable, "scripts/build_posts.py"]],
            "clean": True,
        }


def task_check_posts() -> dict[str, object]:
    """Fail if a published post is stale against its project: the drift gate.

    The seam owns this check (`build_posts.py --check`, exit 1 when stale). Run it
    explicitly: `doit check_posts`.

    Returns:
        The doit task.

    """
    return {
        "actions": [[sys.executable, "scripts/build_posts.py", "--check"]],
        "uptodate": [False],  # a gate answers every time it is asked
        "verbosity": 2,
    }


def task_assets() -> Iterator[dict[str, object]]:
    """Regenerate SVG and PNG assets from their source .dot files.

    Yields:
        One doit subtask per .dot file; it runs only when that file changed.

    """
    # A host with no renderer at all keeps the committed images, so the site still
    # builds there; Containerfile.render's `diagrams` stage redraws them. CI never
    # gets this far without its pinned renderer.
    drawable = bool(_RENDER) or shutil.which("dot") is not None
    if not drawable:
        sys.stderr.write("no diagram renderer here: keeping the committed images\n")
    for dot_file in sorted(DOCS_DIR.glob("**/*.dot")) if drawable else []:
        svg_file = dot_file.with_suffix(".svg")
        png_file = dot_file.with_suffix(".png")

        actions = [
            [*_RENDER, "dot", "-Tsvg", "-o", str(svg_file), str(dot_file)],
            [*_RENDER, "dot", "-Tpng", "-o", str(png_file), str(dot_file)],
        ]
        # OPTIMIZATION IS CONDITIONAL, AND ITS ABSENCE MUST NOT BLOCK A RENDER.
        # A mandatory optimizer that was not installed once stopped every asset
        # task at the first .dot, so no diagram could be re-rendered at all.
        #
        # oxipng is lossless and pinned in mise.toml. pngquant is NOT replaced: it
        # is lossy quantization, and correctness of the rendered colour outranks
        # file size in a repo that publishes a colorblind-safe palette.
        if _OXIPNG:
            actions.append(
                [
                    _OXIPNG,
                    "-o",
                    "4",
                    "--strip",
                    "safe",
                    "-q",
                    str(png_file),
                ]
            )

        yield {
            "name": str(dot_file.relative_to(DOCS_DIR)),
            "file_dep": [dot_file],
            "targets": [svg_file, png_file],
            "actions": actions,
            "clean": True,
        }


def task_index() -> dict[str, object]:
    """Generate the blog index: every post, newest first.

    Returns:
        The doit task.

    """
    blog_dir = DOCS_DIR / "blog"
    index_page = blog_dir / "index.md"

    # THE GLOB RUNS AT ACTION TIME, NOT AT IMPORT TIME. Evaluated at import, on a
    # clean checkout it runs before task_posts has published anything, and a
    # generated post is missing from the list. `task_dep` alone does not fix that.
    def _published_posts() -> list[pathlib.Path]:
        return sorted(p for p in blog_dir.glob("**/index.md") if p.parent != blog_dir)

    def generate_index() -> None:
        posts = []
        for post_file in _published_posts():
            # Extract date and slug from the path: blog/YYYY/MM/DD/slug/index.md
            match = re.search(r"(\d{4})/(\d{2})/(\d{2})/([^/]+)", str(post_file))
            if match:
                year, month, day, slug = match.groups()
                posts.append(
                    {
                        "year": year,
                        "date": f"{year}-{month}-{day}",
                        "title": slug.replace("-", " ").replace("_", " ").title(),
                        "path": str(post_file.relative_to(blog_dir)),
                    }
                )

        # SLUG IS THE TIE-BREAK, SO SAME-DATE POSTS DO NOT REORDER RUN TO RUN.
        # Keying on date alone left same-day posts in directory-walk order.
        posts.sort(key=lambda p: (p["date"], p["path"]), reverse=True)

        content = ["# Blog\n\n", "A collection of posts...\n\n"]
        current_year = None
        for post in posts:
            if post["year"] != current_year:
                current_year = post["year"]
                content.append(f"### {current_year}\n")
            content.append(f"* [{post['title']}]({post['path']})\n")

        index_page.write_text("".join(content), encoding="utf-8")

    published = {d for _, d in _post_projects()}
    return {
        # Legacy hand-authored posts are a static dependency; the generated ones are
        # covered by task_dep on `posts`, whose targets are the files this globs.
        "file_dep": [p for p in _published_posts() if p not in published],
        "task_dep": ["posts"],
        "targets": [index_page],
        "actions": [generate_index],
        "clean": True,
    }
