# dodo.py
import pathlib
import re
import subprocess
import sys
import tomllib

# Define the base directory for all documentation
DOCS_DIR = pathlib.Path("docs")
POSTS_DIR = pathlib.Path("posts")


def _post_projects():
    """[(project_dir, published_path)] for every posts/*/paper.toml.

    ⚑ THE DESTINATION IS READ FROM THE PROJECT, NOT HARDCODED. `[blog].out` is the
    same field scripts/build_posts.py:build_one reads; duplicating the path here
    would be a second roster that drifts from the one the seam actually writes.
    """
    out = []
    for cfg_path in sorted(POSTS_DIR.glob("*/paper.toml")):
        try:
            cfg = tomllib.loads(cfg_path.read_text())
        except (OSError, tomllib.TOMLDecodeError):
            continue
        dest = cfg.get("blog", {}).get("out")
        if dest:
            out.append((cfg_path.parent, pathlib.Path(dest)))
    return out


def task_posts():
    """Project and gate each posts/*/ paperkit project, then publish it under docs/.

    ⚑ WITHOUT THIS TASK THE SEAM NEVER RAN ON A REAL BUILD. mkdocs calls
    hooks.py:on_pre_build -> doit, and nothing here invoked build_posts.py, so a
    published post was only ever as current as the last manual run.
    """
    for project, dest in _post_projects():
        deps = [
            p for p in sorted(project.rglob("*"))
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


def task_check_posts():
    """Fail if a published post is stale against its project — the drift gate.

    The seam owns this check (`build_posts.py --check`, exit 1 when stale); it just
    had no caller. Run it explicitly: `doit check_posts`.
    """
    return {
        "actions": [[sys.executable, "scripts/build_posts.py", "--check"]],
        "uptodate": [False],       # a gate answers every time it is asked
        "verbosity": 2,
    }

def task_assets():
    """
    Regenerate SVG and PNG assets from their source .dot files.
    This task will only run if a .dot file has been modified.
    """
    dot_files = list(DOCS_DIR.glob("**/*.dot"))
    for dot_file in dot_files:
        svg_file = dot_file.with_suffix(".svg")
        png_file = dot_file.with_suffix(".png")
        
        yield {
            "name": str(dot_file.relative_to(DOCS_DIR)),
            "file_dep": [dot_file],
            "targets": [svg_file, png_file],
            "actions": [
                f"dot -Tsvg -o {svg_file} {dot_file}",
                f"dot -Tpng -o {png_file} {dot_file}",
                # Add optimization commands for PNGs
                (
                    f"pngquant --force --ext .png --quality 95-100 {png_file} && "
                    f"pngcrush -ow -brute -l 9 -q {png_file}"
                ),
            ],
            "clean": True,
        }

def task_index():
    """
    Auto-generate the main blog index page with a reverse-chronological
    list of all posts.
    """
    blog_dir = DOCS_DIR / "blog"
    index_page = blog_dir / "index.md"

    # ⚑ THE GLOB RUNS AT ACTION TIME, NOT AT IMPORT TIME. It used to be evaluated
    # when doit imported this file — which on a clean checkout is BEFORE task_posts
    # has published anything, so a generated post was missing from the list and the
    # index was rewritten without it. `task_dep` alone does not fix that: it orders
    # the tasks but cannot un-capture a list already built at import.
    def _published_posts():
        return sorted(p for p in blog_dir.glob("**/index.md") if p.parent != blog_dir)

    def generate_index():
        """The actual Python function that builds the index content."""
        posts = []
        for post_file in _published_posts():
            # Extract date and slug from the path: blog/YYYY/MM/DD/slug/index.md
            match = re.search(r"(\d{4})/(\d{2})/(\d{2})/([^/]+)", str(post_file))
            if match:
                year, month, day, slug = match.groups()
                # Create a title from the slug
                title = slug.replace("-", " ").replace("_", " ").title()
                # Define the relative path for the link
                relative_path = post_file.relative_to(blog_dir)
                
                posts.append({
                    "year": year,
                    "date": f"{year}-{month}-{day}",
                    "title": title,
                    "path": str(relative_path),
                })

        # Sort posts by date in descending order.
        #
        # ⚑ SLUG IS THE TIE-BREAK, SO SAME-DATE POSTS DO NOT REORDER RUN TO RUN.
        # Keying on date alone left same-day posts (2018-01-05, 2022-08-31) in
        # whatever order the directory walk produced, so the generated index churned
        # against its own committed copy depending on the filesystem.
        posts.sort(key=lambda p: (p["date"], p["path"]), reverse=True)

        # Generate the Markdown content
        content = ["# Blog\n\n", "A collection of posts...\n\n"]
        current_year = None
        for post in posts:
            if post["year"] != current_year:
                current_year = post["year"]
                content.append(f"### {current_year}\n")
            content.append(f"* [{post['title']}]({post['path']})\n")
        
        index_page.write_text("".join(content))

    return {
        # Legacy hand-authored posts are a static dependency; the generated ones are
        # covered by task_dep on `posts`, whose targets are the files this globs.
        "file_dep": [p for p in _published_posts()
                     if p not in {d for _, d in _post_projects()}],
        "task_dep": ["posts"],
        "targets": [index_page],
        "actions": [generate_index],
        "clean": True,
    }
