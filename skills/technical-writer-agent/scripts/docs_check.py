#!/usr/bin/env python3
"""Check Markdown docs: broken relative links, missing anchors and runnable code blocks. Standard library only.

  python3 -I docs_check.py links PATH [PATH ...]            exit 1 on a broken relative link or anchor
  python3 -I docs_check.py extract PATH [...] --out DIR     write each runnable block to DIR for CI to execute
  python3 -I docs_check.py guard EXPORT --doc ID --state F  exit 1 if the shared doc changed since our last publish
  python3 -I docs_check.py guard EXPORT --doc ID --state F --record   store the fingerprint right after a publish

A runnable block is a fenced block whose info string has the word runnable, for example ```bash runnable.
External links (http, https, mailto) are not fetched. Exit codes: 0 clean, 1 problems, 2 usage error.
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)|!\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^(`{3,}|~{3,})\s*([^\n]*)$")
EXT = {"bash": "sh", "sh": "sh", "shell": "sh", "python": "py", "py": "py", "js": "js", "javascript": "js",
       "ts": "ts", "typescript": "ts", "json": "json", "yaml": "yaml", "yml": "yaml"}


def md_files(paths):
    for p in map(pathlib.Path, paths):
        if p.is_dir():
            yield from sorted(x for x in p.rglob("*.md") if ".git" not in x.parts and "node_modules" not in x.parts)
        elif p.suffix.lower() in (".md", ".markdown"):
            yield p


def slug(heading: str) -> str:
    text = re.sub(r"[`*_]", "", heading.strip().lower())
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def strip_code(text: str) -> str:
    """Blank out fenced blocks and inline code so links inside them are ignored."""
    out, fence = [], None
    for line in text.splitlines():
        m = FENCE.match(line.strip())
        if fence is None and m:
            fence = m.group(1)[0]
            out.append("")
        elif fence is not None and line.strip().startswith(fence * 3):
            fence = None
            out.append("")
        else:
            out.append("" if fence else re.sub(r"`[^`]*`", "", line))
    return "\n".join(out)


def anchors(text: str):
    return {slug(m.group(1)) for m in re.finditer(r"^#{1,6}\s+(.+?)\s*#*$", strip_code(text), re.M)}


def check_links(files):
    problems = []
    cache = {}
    for f in files:
        text = f.read_text(encoding="utf-8", errors="ignore")
        body = strip_code(text)
        for no, line in enumerate(body.splitlines(), 1):
            for m in LINK.finditer(line):
                target = m.group(1) or m.group(2)
                if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                    continue
                path, _, anchor = target.partition("#")
                dest = f if not path else (f.parent / path).resolve()
                if path and not dest.exists():
                    problems.append(f"{f}:{no}: broken link {target}")
                    continue
                if anchor and dest.suffix.lower() in (".md", ".markdown") and dest.is_file():
                    if dest not in cache:
                        cache[dest] = anchors(dest.read_text(encoding="utf-8", errors="ignore"))
                    if anchor.lower() not in cache[dest]:
                        problems.append(f"{f}:{no}: missing anchor #{anchor} in {dest.name}")
    return problems


def runnable_blocks(text: str):
    """Yield (start line, language, code) for each fenced block tagged runnable."""
    lines, i = text.splitlines(), 0
    while i < len(lines):
        m = FENCE.match(lines[i].strip())
        if m and "runnable" in m.group(2).split():
            fence, lang, start, body = m.group(1), (m.group(2).split() or ["txt"])[0], i + 1, []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(fence):
                body.append(lines[i])
                i += 1
            yield start, lang, "\n".join(body) + "\n"
        i += 1


def normalise(text: str) -> str:
    """Text as a shared doc round-trips it: no BOM, Unix newlines, no trailing spaces, plain spaces, no edge blank lines."""
    text = text.replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    return "\n".join(line.rstrip() for line in text.split("\n")).strip("\n")


def fingerprint(text: str) -> str:
    digest = hashlib.sha256()
    digest.update(normalise(text).encode("utf-8"))
    return digest.hexdigest()


def guard(export: pathlib.Path, doc: str, state: pathlib.Path, record: bool, out) -> int:
    """Refuse to overwrite a shared doc that a person edited since our last publish."""
    data = json.loads(state.read_text(encoding="utf-8")) if state.exists() else {}
    now = fingerprint(export.read_text(encoding="utf-8", errors="ignore"))
    if record:
        data[doc] = now
        state.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"recorded {doc}: {now[:12]}", file=out)
        return 0
    known = data.get(doc)
    if known is None:
        print(f"{doc}: no fingerprint on record. Treat it as edited: read it and merge before you overwrite.", file=out)
        return 1
    if known != now:
        print(f"{doc}: CHANGED since our last publish. Read the doc, merge the edits into the source, publish with "
              f"your tool's force option, then export again and run --record.", file=out)
        return 1
    print(f"{doc}: unchanged since our last publish. Safe to overwrite.", file=out)
    return 0


def main(argv=None, out=sys.stdout) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["links", "extract", "guard"])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", help="folder for extracted blocks (extract only)")
    ap.add_argument("--doc", help="guard: the shared doc's id or name")
    ap.add_argument("--state", default=".publish-state.json", help="guard: fingerprint file kept next to the sources")
    ap.add_argument("--record", action="store_true", help="guard: store the fingerprint after a publish")
    args = ap.parse_args(argv)
    if args.cmd == "guard":
        if not args.doc or len(args.paths) != 1:
            print("docs_check: guard needs one EXPORT file and --doc ID", file=sys.stderr)
            return 2
        return guard(pathlib.Path(args.paths[0]), args.doc, pathlib.Path(args.state), args.record, out)
    files = list(md_files(args.paths))
    if args.cmd == "links":
        problems = check_links(files)
        for p in problems:
            print(p, file=out)
        print(f"{len(files)} file(s), {len(problems)} problem(s)", file=out)
        return 1 if problems else 0
    if not args.out:
        print("docs_check: extract needs --out DIR", file=sys.stderr)
        return 2
    dest = pathlib.Path(args.out)
    dest.mkdir(parents=True, exist_ok=True)
    count = 0
    for f in files:
        for start, lang, code in runnable_blocks(f.read_text(encoding="utf-8", errors="ignore")):
            count += 1
            name = f"{count:03d}-{f.stem}-L{start}.{EXT.get(lang.lower(), 'txt')}"
            (dest / name).write_text(code, encoding="utf-8")
            print(f"{dest / name}  <- {f}:{start} ({lang})", file=out)
    print(f"{count} runnable block(s) written to {dest}", file=out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
