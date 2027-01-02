#!/usr/bin/env python3
"""Check Markdown docs: broken relative links, missing anchors and runnable code blocks. Standard library only.

  python3 -I docs_check.py links PATH [PATH ...]            exit 1 on a broken relative link or anchor
  python3 -I docs_check.py extract PATH [...] --out DIR     write each runnable block to DIR for CI to execute
  python3 -I docs_check.py guard EXPORT --doc ID --state F  exit 1 if the shared doc changed since our last publish
  python3 -I docs_check.py guard EXPORT --doc ID --state F --record   store the fingerprint right after a publish

A runnable block is a fenced block whose info string has the word runnable, for example ```bash runnable.
Inline links, reference links ([text][id] with [id]: target) and src or href in HTML tags are read.
External links (http, https, mailto) are not fetched. Exit codes: 0 clean, 1 problems, 2 usage error or nothing to
check (a missing path, no Markdown file, no runnable block, an empty export).
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys
import unicodedata
import urllib.parse

TARGET = r"(<[^<>\n]*>|(?:[^()\s]|\([^()\s]*\))+)"
LINK = re.compile(r"\]\(\s*" + TARGET + r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)")
DEFINITION = re.compile(r"^ {0,3}\[([^\]^][^\]]*)\]:[ \t]*" + TARGET, re.M)
REFERENCE = re.compile(r"(?<![\w\]\\])\[[^\[\]]+\]\[([^\[\]]+)\]")
HTML_LINK = re.compile(r"<[a-z][^<>]*?\s(?:src|href)\s*=\s*(?:\"([^\"]*)\"|'([^']*)')", re.I)
HTML_ID = re.compile(r"<[a-z][^<>]*?\s(?:id|name)\s*=\s*[\"']([^\"']+)[\"']", re.I)
FENCE = re.compile(r"^(`{3,}(?=[^`]*$)|~{3,})\s*([^\n]*)$")
# "# Title", or a line of its own with === or --- under it
HEADING = re.compile(r"^#{1,6}[ \t]+(\S.*)$|(?:\A|(?<=\n\n)) {0,3}(?![-*+>#|]|\d+[.)])(\S.*)\n {0,3}(?:=+|-+)[ \t]*$", re.M)
EMPHASIS = re.compile(r"(?<!\w)(_{1,2})(?=[^\s_])(.{1,200}?)(?<=[^\s_])\1(?!\w)")
RUNNABLE = re.compile(r"(?<![\w-])runnable(?![\w-])", re.I)
MD = (".md", ".markdown")
EXT = {"bash": "sh", "sh": "sh", "shell": "sh", "python": "py", "py": "py", "js": "js", "javascript": "js",
       "ts": "ts", "typescript": "ts", "json": "json", "yaml": "yaml", "yml": "yaml"}


class Stop(Exception):
    """Nothing could be checked: exit 2 and one line that says why."""


def read_text(path):
    """UTF-8 with or without a byte order mark, or UTF-16 with one. Unix line ends."""
    raw = pathlib.Path(path).read_bytes()
    text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def md_files(paths, skipped=None):
    """Markdown files at or below each path. A path that does not exist stops the run."""
    for p in map(pathlib.Path, paths):
        if not p.exists():
            raise Stop(f"{p} does not exist")
        for x in sorted(p.rglob("*")) if p.is_dir() else [p]:
            if {".git", "node_modules"} & set(x.relative_to(p).parts) or not x.is_file():
                continue
            if x.suffix.lower() in MD:
                yield x
            elif skipped is not None and (x == p or x.suffix.lower() in (".mdx", ".rst", ".adoc")):
                skipped.append(str(x))


def slug(heading: str) -> str:
    """The anchor GitHub gives a heading: the underscores of names stay, those of _emphasis_ go."""
    parts = re.split(r"(`+[^`]*`+)", heading.strip().lower())
    parts[::2] = [EMPHASIS.sub(r"\2", re.sub(r"<[^<>]*>|\*", "", p)) for p in parts[::2]]
    text = "".join(parts).replace("`", "").strip()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def closes(line, fence):
    """A fence closes on the same mark, at least as long, with nothing after it."""
    text = line.strip()
    return len(text) >= len(fence) and set(text) == {fence[0]}


def strip_code(text: str, inline=True) -> str:
    """Blank out fenced blocks (and inline code) so links inside them are ignored."""
    out, fence = [], None
    for line in text.splitlines():
        m = FENCE.match(line.strip())
        if fence is None and m:
            fence = m.group(1)
            out.append("")
        elif fence is not None and closes(line, fence):
            fence = None
            out.append("")
        else:
            out.append("" if fence else line if not inline else re.sub(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", "", line))
    return "\n".join(out)


def anchors(text: str):
    """Heading anchors (a repeated heading gets -1 or -2 at the end) plus the ids set in HTML."""
    body, seen, out = strip_code(text), {}, set()
    for m in HEADING.finditer(strip_code(text, inline=False)):
        title = (m.group(1) or m.group(2)).rstrip().rstrip("#").rstrip()
        own = re.search(r"\{#([\w.:-]+)(?:\s[^{}]*)?\}$", title)
        if own:  # the id is written behind the heading
            out.add(own.group(1).lower())
            continue
        name = slug(re.sub(r"\[([^\[\]]*)\]\([^()]*\)", r"\1", title))
        out.add(f"{name}-{seen[name]}" if name in seen else name)
        seen[name] = seen.get(name, 0) + 1
    return out | {m.group(1).lower() for m in HTML_ID.finditer(body)}


def targets(body):
    """(offset, target) of every link in the text, in order. A reference without a definition gives target None."""
    found = [(m.start(), m.group(1)) for rx in (LINK,) for m in rx.finditer(body)]
    found += [(m.start(), m.group(2)) for m in DEFINITION.finditer(body)]
    found += [(m.start(), m.group(1) if m.group(1) is not None else m.group(2)) for m in HTML_LINK.finditer(body)]
    known = {" ".join(m.group(1).lower().split()) for m in DEFINITION.finditer(body)}
    for m in REFERENCE.finditer(body):
        if known and " ".join(m.group(1).lower().split()) not in known:
            found.append((m.start(), None))
    return sorted(found, key=lambda f: f[0])


def check_links(files, count=None):
    problems = []
    cache = {}
    for f in files:
        body = strip_code(read_text(f))
        for at, target in targets(body):
            no = body.count("\n", 0, at) + 1
            if target is None:
                problems.append(f"{f}:{no}: reference link without a definition")
                continue
            target = target.strip("<>").strip()
            if re.match(r"^(?:[a-z][a-z0-9+.-]*:|//)", target, re.I) or not target:
                continue
            if count is not None:
                count.append(target)
            path, _, anchor = target.partition("#")
            path = path.partition("?")[0]
            dest = f if not path else (f.parent / path).resolve()
            if path and not dest.exists():
                dest = (f.parent / urllib.parse.unquote(path)).resolve()
            if path and not dest.exists():
                problems.append(f"{f}:{no}: broken link {target}")
                continue
            if anchor and dest.suffix.lower() in MD and dest.is_file():
                if dest not in cache:
                    cache[dest] = anchors(read_text(dest))
                if urllib.parse.unquote(anchor).lower() not in cache[dest]:
                    problems.append(f"{f}:{no}: missing anchor #{anchor} in {dest.name}")
    return problems


def runnable_blocks(text: str):
    """Yield (start line, language, code) for each fenced block tagged runnable."""
    lines, i = text.splitlines(), 0
    while i < len(lines):
        m = FENCE.match(lines[i].strip())
        if m and RUNNABLE.search(m.group(2)):
            fence, lang, start, body = m.group(1), (re.split(r"[\s,{]+", m.group(2)) or ["txt"])[0], i + 1, []
            i += 1
            indent = lines[start - 1][:len(lines[start - 1]) - len(lines[start - 1].lstrip())]  # a block in a list
            while i < len(lines) and not closes(lines[i], fence):
                body.append(lines[i][len(indent):] if lines[i].startswith(indent) else lines[i].lstrip())
                i += 1
            yield start, lang, "\n".join(body) + "\n"
        elif m:  # a block inside another block is an example, not a block to run
            i += 1
            while i < len(lines) and not closes(lines[i], m.group(1)):
                i += 1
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
    data = json.loads(read_text(state)) if state.exists() else {}
    text = read_text(export)
    if not normalise(text):
        raise Stop(f"{export} is empty: export the doc again")
    now = fingerprint(text)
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
    try:
        return run(argv, out)
    except (Stop, OSError, ValueError) as e:
        print(f"docs_check: nothing was checked: {e}", file=sys.stderr)
        return 2


def run(argv=None, out=sys.stdout) -> int:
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
    skipped = []
    files = list(md_files(args.paths, skipped))
    if skipped:
        print(f"NOT CHECKED: {len(skipped)} file(s) that are not .md: {', '.join(skipped[:5])}", file=out)
    if not files:
        raise Stop(f"no Markdown file in {', '.join(args.paths)}")
    if args.cmd == "links":
        count = []
        problems = check_links(files, count)
        if not count:
            print("note: these files hold no relative link or anchor", file=out)
        for p in problems:
            print("".join(c for c in p if unicodedata.category(c) not in ("Cc", "Cf")), file=out)
        print(f"{len(files)} file(s), {len(problems)} problem(s)", file=out)
        return 1 if problems else 0
    if not args.out:
        print("docs_check: extract needs --out DIR", file=sys.stderr)
        return 2
    dest = pathlib.Path(args.out)
    if dest.is_symlink() or dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise Stop(f"{dest} is there already and not empty. Old blocks in it would still be run. Give a new folder or empty this one yourself")
    dest.mkdir(parents=True, exist_ok=True)
    count = 0
    for f in files:
        for start, lang, code in runnable_blocks(read_text(f)):
            count += 1
            name = f"{count:03d}-{f.stem}-L{start}.{EXT.get(lang.lower(), 'txt')}"
            (dest / name).write_text(code, encoding="utf-8")
            print(f"{dest / name}  <- {f}:{start} ({lang})", file=out)
    print(f"{count} runnable block(s) written to {dest}", file=out)
    if not count:
        raise Stop("no block is tagged runnable, so there is nothing to execute")
    return 0


if __name__ == "__main__":
    sys.exit(main())
