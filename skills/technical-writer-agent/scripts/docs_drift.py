#!/usr/bin/env python3
"""Compare the docs with the code: what one of them has and the other has not. Standard library only, read-only, no network.

  python3 -I docs_drift.py --code src --docs docs README.md
  python3 -I docs_drift.py --code . --docs docs --cli mytool --ignore /internal --ignore DEBUG_SQL

Read from the code: routes, command flags, environment variables, error codes and the numbers behind limits and defaults.
Up to four lists come back, each with file and line:
  IN THE CODE, NOT IN THE DOCS     a reader cannot know that it exists
  IN THE DOCS, NOT IN THE CODE     a reader will try it and fail
  ANOTHER DEFAULT                  the docs line that names a flag or variable states another number than the code
  MAYBE ANOTHER LIMIT              a docs line speaks of a limit in the words of a constant and has another number. Read it

Known patterns: Express, Hono, Koa, Fastify, Next.js route files, Flask, FastAPI, Django path(), Go net/http, chi, gin, echo,
Laravel, Spring and Rails get/post lines. Flags: argparse, click, typer, commander, yargs, Go flag and cobra. A kind with 0
names found is said so: then the pattern is not known here and you check that kind by hand.
A real .env file is never opened. Only the names in .env.example, .env.sample or .env.template are read.
Exit codes: 0 no difference, 1 differences, 2 nothing was compared.
"""
import argparse
import ast
import bisect
import json
import operator
import os
import pathlib
import re
import sys
import unicodedata

CODE = {".py", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".tsx", ".go", ".rb", ".php", ".java", ".kt", ".rs", ".ex", ".exs", ".cs", ".vue", ".svelte"}
DOCS = {".md", ".markdown", ".mdx", ".rst", ".adoc", ".txt", ".html"}
SKIP = {".git", "node_modules", "vendor", "dist", "build", "out", ".next", ".nuxt", "__pycache__", ".venv", "venv", "target", "coverage",
        "test", "tests", "__tests__", "spec", "e2e", "fixtures", "examples", "migrations"}
TEST_FILE = re.compile(r"(^test_|_test\.|\.test\.|\.spec\.|_spec\.|\.d\.ts$|\.min\.js$)")
ENV_SAMPLE = {".env.example", ".env.sample", ".env.template"}
COMMON_ENV = {"NODE_ENV", "PATH", "HOME", "CI", "PWD", "USER", "TMPDIR", "TERM", "SHELL", "LANG", "PYTHONPATH", "TZ",
              "LD_LIBRARY_PATH", "PATHEXT", "APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "NO_COLOR", "FORCE_COLOR",
              "NODE_OPTIONS", "DEV", "PROD", "MODE", "SSR", "BASE_URL", "DISPLAY"}
VERBS = "get|post|put|patch|delete"
Q = "[\"'`]"
PATH = rf"{Q}(/[^\"'`\s]*){Q}"

ROUTES = [
    re.compile(rf"@\w+(?:\.\w+)*\.(?P<v>{VERBS})\(\s*{PATH}"),
    re.compile(rf"@\w+(?:\.\w+)*\.route\(\s*{PATH}(?P<rest>[^)]*)"),
    re.compile(rf"(?<![@.\w])(?:\w*(?:app|router|routes?|api|server|fastify|mux|group)|[reg]|v\d)\.(?P<v>{VERBS})\(\s*{PATH}\s*,", re.I),
    re.compile(rf"\bHandle(?:Func)?\(\s*\"(?:(?P<v>[A-Z]+) )?(/[^\"\s]*)\""),
    re.compile(rf"\bRoute::(?P<v>{VERBS}|any)\(\s*{Q}(/?[^\"'`\s]*){Q}"),
    re.compile(rf"@(?P<v>Get|Post|Put|Patch|Delete|Request)Mapping\(\s*(?:value\s*=\s*|path\s*=\s*)?\"(/[^\"]*)\""),
    re.compile(rf"^[ \t]*(?P<v>{VERBS})\s+{PATH}", re.M),
    re.compile(rf"\bpath\(\s*{Q}((?:[\w<>:.-]+/)+){Q}\s*,"),
]
PREFIX = re.compile(rf"(?:APIRouter|Blueprint)\([^)]{{0,2000}}?(?:url_)?prefix\s*=\s*{PATH}")
NEXT_EXPORT = re.compile(r"export\s+(?:async\s+)?(?:function|const)\s+(GET|POST|PUT|PATCH|DELETE)\b")
ENV = re.compile(rf"(?:process\.env\.|import\.meta\.env\.|Bun\.env\.)([A-Z][A-Z0-9_]+)|(?:process\.env|import\.meta\.env|os\.environ|ENV)\[\s*{Q}([A-Z][A-Z0-9_]+){Q}"
                 rf"|(?:os\.environ\.get|os\.getenv|os\.Getenv|os\.LookupEnv|ENV\.fetch|Deno\.env\.get|System\.getenv|env::var|\bgetenv|\benv)\(\s*{Q}([A-Z][A-Z0-9_]+){Q}")
# A number or a plain sum such as 60 * 1000, up to where the value ends. "60 * MINUTE" is not read at all, never as 60.
SUM = r"(\d[\d_]*(?:\.\d+)?(?:\s*[*+]\s*\d[\d_]*(?:\.\d+)?)*)(?=[ \t]*(?:[,;)}\]:?\n]|//|#|$))"
ENV_DEFAULT = re.compile(rf"\]?\)?\s*(?:,|\|\||\?\?)\s*(?:{Q}(\d[\d_.]*)|{SUM})")
FLAG_DEFAULT = re.compile(rf"\bdefault\s*[=:]\s*(?:\"(\d[\d_.]*)\"|'(\d[\d_.]*)'|{SUM})")
LAST_DEFAULT = re.compile(rf",\s*(?:\"(\d[\d_.]*)\"|'(\d[\d_.]*)'|{SUM})\s*$")
SAMPLE_ID = re.compile(r"(?!v\d+$)(?=\D*\d)[\w.-]+")  # 123 or usr_9f2 in an example call
FLAG = re.compile(rf"(?:add_argument|\boption|\.requiredOption|\bOption|\bArgument)\((?P<args>(?:[^()]|\([^()]*\))*)\)", re.S)
YARGS = re.compile(rf"\.option\(\s*{Q}([a-z][\w-]+){Q}\s*,\s*\{{(?P<args>[^}}]{{0,5000}})\}}", re.S)
GO_FLAG = re.compile(r"\b(?:flag|[fF]lags\(\)|fs|flagSet)\.(?:String|Int|Bool|Duration|Float64|StringSlice)(?:Var)?P?\((?:&[\w.]+,\s*)?\"([a-z][\w-]*)\"(?:,\s*\"\w?\")?,\s*(?P<d>[^,]+),")
LONG = re.compile(r"(?<![\w-])--([a-zA-Z][\w-]*)")
CODE_NAME = r"([a-z][a-z0-9]*(?:[_-][a-z0-9]+)+|[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)"
ERROR = [re.compile(rf"\b(?:code|error_?[cC]ode|error|err)[\"']?\s*[:=]\s*{Q}{CODE_NAME}{Q}"),
         re.compile(rf"(?:raise|throw|new|return|abort)\b[^\n;]{{0,40}}?(?:Error|Exception|Problem|abort|fail)\w*\((?:[^\n]{{0,60}}?[,=:]\s*)?{Q}{CODE_NAME}{Q}")]
CONST = re.compile(r"^[ \t]*(?:(?:export|const|let|var|static|final|public|private|int|long)[ \t]+)*"
                   r"([A-Za-z_]\w*)(?:\s*:\s*\w+)?\s*[:=]\s*(\d[\d_]*(?:\.\d+)?(?:\s*[*+]\s*\d[\d_]*(?:\.\d+)?)*)[ \t]*(?:[,;][ \t]*)?(?:#.*|//.*)?$", re.M)
LIMIT_WORD = {"max", "min", "limit", "timeout", "retries", "retry", "ttl", "quota", "default", "expiry", "expires", "size", "rate", "maximum", "minimum", "interval", "days", "attempts"}
WEAK = {"max", "min", "limit", "default", "maximum", "minimum", "size", "the", "per", "num", "count", "value", "total"}
UNITS = {"ms": ("ms", 1), "millis": ("ms", 1), "milliseconds": ("ms", 1), "s": ("ms", 1000), "sec": ("ms", 1000), "secs": ("ms", 1000),
         "second": ("ms", 1000), "seconds": ("ms", 1000), "min": ("ms", 60000), "mins": ("ms", 60000), "minute": ("ms", 60000),
         "minutes": ("ms", 60000), "hour": ("ms", 3600000), "hours": ("ms", 3600000), "day": ("ms", 86400000), "days": ("ms", 86400000),
         "week": ("ms", 604800000), "weeks": ("ms", 604800000), "b": ("b", 1), "byte": ("b", 1), "bytes": ("b", 1), "kb": ("b", 1024),
         "mb": ("b", 1024 ** 2), "gb": ("b", 1024 ** 3)}
DOC_ROUTE = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE)\b[`*|\s]{1,40}(?:https?://([^/\s`|]+))?(/[^\s`|)\"'?,]*)")
CURL = re.compile(r"\bcurl\b[^\n]{0,2000}?https?://([^/\s\"'`]+)(/[^\s\"'`?\\]*)")
DOC_NUMBER = re.compile(r"(?<![\w.,/-])(\d{1,3}(?:[, ]\d{3})+|\d+(?:\.\d+)?)(?:[ -]?(ms|milliseconds?|seconds?|secs?|s|minutes?|mins?|hours?|days?|weeks?|bytes?|KB|MB|GB))?\b(?!\.\d)", re.I)
AT_COMMAND = r"(?:^\s*|[|&;$>(]\s*|\b(?:npx|bunx|uvx|pipx run|uv run|sudo|pnpm dlx|yarn dlx|python3? -m)\s+(?:-\S+\s+)*)"
LIMIT_SAID = re.compile(r"\b(?:at most|at least|max(?:imum)?|min(?:imum)?|up to|limit\w*|within|no more than|no longer than|longest|shortest|expir\w+|time[sd]? ?out|every)\b", re.I)
DEFAULT_WORD = re.compile(r"default|standard|défaut|defecto|predetermin|padr[ãa]o|predefinit", re.I)


class Stop(Exception):
    """Nothing could be compared: exit 2 and one line that says why."""


def read_text(path):
    raw = pathlib.Path(path).read_bytes()
    return raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", errors="replace").replace("\r\n", "\n")


def walk(roots, suffixes, skipped, skip_dirs):
    seen = set()
    for root in roots:
        root = pathlib.Path(root)
        if not root.exists():
            raise Stop(f"{root} does not exist")
        found = [root] if root.is_file() else sorted(pathlib.Path(d) / f for d, dirs, fs in os.walk(root)
                                                     if not dirs.sort() and not dirs.__setitem__(slice(None), [x for x in dirs if x not in skip_dirs and not x.startswith(".")]) for f in fs)
        for p in found:
            if p.resolve() in seen or p.name.startswith(".env") and p.name not in ENV_SAMPLE:
                continue
            seen.add(p.resolve())
            if p.name in ENV_SAMPLE or p.name in ("package.json", "pyproject.toml") or p.suffix.lower() in suffixes and not (suffixes is CODE and TEST_FILE.search(p.name)):
                if p.stat().st_size > 2_000_000:
                    skipped.append(f"{p} (over 2 MB)")
                else:
                    yield p


def norm_path(path):
    """/users/:id, /users/{id}, /users/<int:id> and /users/[id] are one route."""
    path = re.sub(r"\(\w[^/]*\)/", "", path.split("?")[0])
    path = re.sub(r":\w+|\{[^}/]*\}|<[^>/]*>|\[+[^\]/]*\]+|\$\{?\w+\}?", "{}", path)
    return "/" + path.strip("/")


def value_of(text):
    """The number of a plain sum such as 60 * 60 or 30_000. None for a number that no limit in a program has."""
    if len(text) > 200:
        return None
    ops = {ast.Mult: operator.mul, ast.Add: operator.add}

    def run(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            return ops[type(n.op)](run(n.left), run(n.right))
        raise ValueError
    try:
        value = run(ast.parse(re.sub(r"\b0+(?=\d)", "", text.strip()), mode="eval").body)
        return value if value <= 10 ** 18 else None
    except (ValueError, SyntaxError, RecursionError, OverflowError):
        return None


def split_name(name):
    return [w.lower() for w in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", name)]


def blank_comments(text):
    """Lines that are only a comment are emptied, so a route that is commented out does not count."""
    return re.sub(r"^[ \t]*(?://|#(?!\[)|\*|/\*|<!--).*$", "", text, flags=re.M)


class Code:
    def __init__(self):
        self.names = {k: {} for k in ("route", "flag", "variable", "error code")}  # name: "file:line"
        self.defaults, self.consts, self.clis, self.raw, self.files = {}, [], set(), [], 0

    def add(self, kind, name, where):
        self.names[kind].setdefault(name, where)

    def read(self, path, shown):
        text = read_text(path)
        if path.name in ENV_SAMPLE:
            return
        if path.name == "package.json":
            try:
                data = json.loads(text)
                b = data.get("bin")
                self.clis |= set(b) if isinstance(b, dict) else {data.get("name", "").split("/")[-1]} if b else set()
            except (ValueError, AttributeError):
                pass
            return
        if path.name == "pyproject.toml":
            block = re.search(r"^\[(?:project|tool\.poetry)\.scripts\]\n((?:[^\[\n].*\n?|\n)*)", text, re.M)
            self.clis |= set(re.findall(r"^\"?([\w-]+)\"?\s*=", block.group(1), re.M)) if block else set()
            return
        self.files += 1
        self.raw.append(text)
        text = blank_comments(text)

        ends = [m.start() for m in re.finditer("\n", text)]

        def at(m):
            return f"{shown}:{bisect.bisect_left(ends, m.start()) + 1 + (len(m.group(0)) - len(m.group(0).lstrip(chr(10))))}"
        self.routes(path, shown, text, at)
        for m in ENV.finditer(text):
            name = next(g for g in m.groups() if g)
            if name not in COMMON_ENV:
                self.add("variable", name, at(m))
                d = ENV_DEFAULT.match(text, m.end())
                d = d and value_of(d.group(1) or d.group(2))
                if d is not None:
                    self.defaults.setdefault(name, (d, at(m)))
                    if "per" in split_name(name) and set(split_name(name)) & LIMIT_WORD:
                        self.consts.append((name, split_name(name), d, at(m)))
        self.flags(text, at)
        for rx in ERROR:
            for m in rx.finditer(text):
                self.add("error code", m.group(1), at(m))
        for m in CONST.finditer(text):
            parts = split_name(m.group(1))
            v = value_of(m.group(2))
            if v is not None and set(parts) & LIMIT_WORD and len(parts) > 1:
                self.consts.append((m.group(1), parts, v, at(m)))

    def routes(self, path, shown, text, at):
        prefix = PREFIX.search(text)
        prefix = prefix.group(1).rstrip("/") if prefix else ""
        for i, rx in enumerate(ROUTES):
            for m in rx.finditer(text):
                verb = (m.groupdict().get("v") or "").upper()
                route = next(g for g in reversed(m.groups()) if g and "/" in g and (i != 1 or g.startswith("/")))
                verbs = [verb] if verb and verb not in ("ANY", "REQUEST") else re.findall(r"GET|POST|PUT|PATCH|DELETE", m.groupdict().get("rest") or "") or [""]
                for v in verbs:
                    self.add("route", (v, norm_path((prefix if i < 2 else "") + "/" + route.lstrip("/"))), at(m))
        parts = path.as_posix().split("/")
        if re.fullmatch(r"route\.[jt]sx?", path.name) and "app" in parts:
            route = "/" + "/".join(p for p in parts[len(parts) - 1 - parts[::-1].index("app") + 1:-1] if not p.startswith(("(", "@")))
            for m in NEXT_EXPORT.finditer(text):
                self.add("route", (m.group(1), norm_path(route)), at(m))
        elif "pages/api/" in path.as_posix() and path.suffix in (".js", ".ts"):
            route = "/api/" + path.as_posix().split("pages/api/")[1].rsplit(".", 1)[0]
            self.add("route", ("", norm_path(re.sub(r"/index$", "", route))), f"{shown}:1")

    def flags(self, text, at):
        for m in FLAG.finditer(text):
            names = re.findall(rf"{Q}[^\"'`\n]*?(?<![\w-])--([a-zA-Z][\w-]*)", m.group("args").split("help")[0])
            for n in names:
                n = n.replace("[no-]", "")
                self.add("flag", "--" + n, at(m))
            args = re.sub(r"\"[^\"\n]*\"|'[^'\n]*'", lambda s: '""' if " " in s.group(0) else s.group(0), m.group("args"))  # a help text may say "default: 5" too
            d = FLAG_DEFAULT.search(args) or LAST_DEFAULT.search(args)
            d = d and value_of(next(g for g in d.groups() if g))
            if names and d is not None:
                self.defaults.setdefault("--" + names[0], (d, at(m)))
        for m in list(YARGS.finditer(text)) + list(GO_FLAG.finditer(text)):
            name = "--" + m.group(1)
            self.add("flag", name, at(m))
            raw = m.groupdict().get("d") or (re.search(rf"default\s*:\s*{SUM}", m.groupdict().get("args") or "") or [None, ""])[1]
            if value_of(raw or "") is not None:
                self.defaults.setdefault(name, (value_of(raw), at(m)))


class Docs:
    def __init__(self):
        self.hosts = {}  # route: host it was written with
        self.lines, self.routes, self.flags, self.variables, self.codes, self.files = [], {}, {}, {}, {}, 0
        self.text = ""

    def route(self, verb, host, path, where):
        key = (verb, norm_path(path))
        if key[1] != "/":
            self.routes.setdefault(key, where)
            self.hosts.setdefault(key, host or "")

    def read(self, path, shown, clis):
        text = read_text(path)
        self.files += 1
        self.text += "\n" + text
        header, fence, curl = "", False, ""
        for no, line in enumerate(text.split("\n"), 1):
            where = f"{shown}:{no}"
            if re.match(r"\s*(```|~~~)", line):
                fence = not fence
            table = line.lstrip().startswith("|")
            if not table:
                header = ""
            elif not header:
                header = line
            self.lines.append((where, line, header if table and header != line else "", fence))
            for m in DOC_ROUTE.finditer(line):
                self.route(m.group(1), m.group(2), m.group(3).rstrip(".:*"), where)
            curl = line if re.search(r"\bcurl\b", line) else curl + " " + line if curl.rstrip().endswith("\\") else ""
            if curl and not curl.rstrip().endswith("\\"):
                m = CURL.search(curl.replace("\\", " "))
                if m:
                    verb = re.search(r"(?:-X|--request)\s*[\"']?(GET|POST|PUT|PATCH|DELETE)", curl)
                    verb = verb.group(1) if verb else "POST" if re.search(r"\s(?:-d|--data\S*|--json|-F|--form)\b", curl) else "GET"
                    self.route(verb, m.group(1), m.group(2), where)
            spans = [line] if fence or shown.endswith(tuple(ENV_SAMPLE)) else re.findall(r"`([^`]+)`", line)
            for span in spans:
                own = next((m for m in (re.search(rf"{AT_COMMAND}{re.escape(c)}(?![\w-])", span) for c in clis if c) if m), None)
                if own or not fence and re.match(r"\s*(?:-\w,?\s+)?--\w", span):
                    for f in LONG.findall(re.split(r"\s[|;&]|\s#", span[own.end() if own else 0:])[0]):
                        self.flags.setdefault("--" + f, where)
                for m in re.finditer(r"(?<![\w$-])(?<!\$\{)(?!YOUR_|MY_|REPLACE|EXAMPLE_)([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)\b", span):
                    self.variables.setdefault(m.group(1), where)
                if re.search(r"\b[45]\d\d\b", line) and re.fullmatch(CODE_NAME, span.strip()):
                    self.codes.setdefault(span.strip(), where)


def has_word(text, name):
    return re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text) is not None


def tail_match(a, b):
    """Is one route the end of the other? A router mounted under /api/v1 shows only its last part in the code."""
    a, b = (x.strip("/").split("/") for x in (a, b))
    short, long = sorted((a, b), key=len)
    return short != [""] and long[-len(short):] == short or a == b


def fits(route, said):
    """tail_match, and an example id in the docs (/users/123) stands for the id of the route in the code (/users/{id})."""
    pairs = list(zip(route.strip("/").split("/")[::-1], said.strip("/").split("/")[::-1]))
    return tail_match(route, said) or any(x == y != "{}" for x, y in pairs) and all(x == y or x == "{}" and SAMPLE_ID.fullmatch(y) for x, y in pairs)


def plain(value):
    return f"{value:,}" if value == int(value) else f"{value:g}"


def in_unit(value, unit):
    return (value * UNITS[unit][1], UNITS[unit][0]) if unit in UNITS else (value, "")


def numbers(line):
    return [(float(re.sub(r"[ ,]", "", m.group(1))), (m.group(2) or "").lower(), m.group(0).strip()) for m in DOC_NUMBER.finditer(line)]


def says_rate(parts, line):
    """Does the text speak of the rate a name such as RATE_LIMIT_PER_MINUTE means? Only one word such as "rate" or "max" may be missing."""
    line = re.sub(r"\s*/\s*(?=(?:min|sec|hour|day|s\b|h\b))|\b(?:an?|each|every)\s+(?=minute|second|hour|day)", " per ", line.lower())
    line = re.sub(r"\bper (?:1 |one )?(min|sec|hr|s|h)(?:ute|ond|our)?\b", lambda m: "per " + {"m": "minute", "s": "second", "h": "hour"}[m.group(1)[0]], line)
    said = {w[:5] for w in re.findall(r"[a-z]{3,}", line)}
    at = parts.index("per")
    period = {"min": "minute", "sec": "second", "hr": "hour"}.get("".join(parts[at + 1:at + 2]), "".join(parts[at + 1:at + 2]))
    rest = parts[:at] + parts[at + 2:]
    gone = [p for p in rest if p[:5] not in said]
    return f"per {period}" in line and len(rest) > 1 and len(gone) <= 1 and set(gone) <= LIMIT_WORD | WEAK


def compare(code, docs, ignore=()):
    raw = "\n".join(code.raw)

    def ignored(name):
        return any(name == i or i.startswith("/") and name.split(" ")[-1].startswith(i) for i in ignore)
    missing, gone, other, maybe = [], [], [], []
    doc_paths = {norm_path(p.rstrip(".,:")) for p in re.findall(r"(?<![\w.])(?:https?://[^/\s`|\"')]+)?(/[\w{}<>\[\]:/.$-]+)", docs.text)}
    for (verb, route), where in code.names["route"].items():
        shown = f"{verb} {route}".strip().replace("{}", "{id}")
        known = [v for v, r in docs.routes if fits(route, r)]
        if route != "/" and not ignored(shown) and not (verb in known or not verb and known or not known and any(fits(route, p) for p in doc_paths)):
            missing.append(("route", shown, where))

    def in_code(verb, route):
        return any(v in ("", verb) and fits(r, route) for v, r in code.names["route"])
    own_hosts = {""} | {h for (_, p), h in docs.hosts.items() if any(fits(r, p) for _, r in code.names["route"])}
    for (verb, route), where in docs.routes.items():
        shown = f"{verb} {route}".replace("{}", "{id}")
        if code.names["route"] and docs.hosts[(verb, route)] in own_hosts and not ignored(shown) and not in_code(verb, route):
            gone.append(("route", shown, where))
    for kind, seen in (("flag", docs.flags), ("variable", docs.variables), ("error code", docs.codes)):
        for name, where in code.names[kind].items():
            if not ignored(name) and not has_word(docs.text, name):
                missing.append((kind, name, where))
        for name, where in seen.items():
            bare = name.lstrip("-")
            camel = re.sub(r"[-_](\w)", lambda m: m.group(1).upper(), bare)
            if code.names[kind] and not ignored(name) and not any(has_word(raw, n) for n in {name, bare, bare.replace("-", "_"), camel, re.sub(r"^no-", "", bare)}):
                gone.append((kind, name, where))
    for name, (value, src) in code.defaults.items():
        for where, line, header, _ in docs.lines:
            if has_word(line, name) and DEFAULT_WORD.search(line + header) and not ignored(name):
                got = [(n, u, t) for n, u, t in numbers(line.replace(name, " "))]
                if got and not any(value in (n, in_unit(n, u)[0], in_unit(n, u)[0] / 1000) for n, u, _ in got):
                    other.append((name, plain(value), src, ", ".join(t for _, _, t in got[:3]), where))
    same_name = {}
    for name, parts, value, src in code.consts:
        same_name.setdefault(name, []).append((value, src, parts))
    for name, found in same_name.items():
        value, src, parts = found[0]
        rate = "per" in parts[:-1]
        unit = "" if rate else next((p for p in reversed(parts) if p in UNITS and p not in ("min", "s", "b")), "")
        strong = {p[:5] for p in parts if p not in WEAK and p not in UNITS and len(p) > 2}
        if len({v for v, _, _ in found}) > 1 or ignored(name):
            continue  # two limits with one name: nobody can tell which the docs mean
        rows = []
        for where, line, _, fence in docs.lines:
            if rate and not has_word(line, name):  # one sentence at a time: a long line holds numbers of other things
                line = next((s for s in re.split(r"(?<=[.!?;])\s+", line) if says_rate(parts, s)), "")
            named = has_word(line, name)
            stems = {w.lower()[:5] for w in re.findall(r"[A-Za-z]{3,}", line)}
            if fence or not named and not (says_rate(parts, line) if rate else unit and strong and strong <= stems and LIMIT_SAID.search(line)):
                continue
            if any(o[0] == name and o[-1] == where for o in other):
                continue  # already listed as another default
            got = [(n, u, t) for n, u, t in numbers(line.replace(name, " ")) if not unit or u in UNITS and UNITS[u][0] == UNITS[unit][0]]
            got = [g for g in got if not rate or UNITS.get(g[1], ("",))[0] != "ms"]  # in "100 requests per 1 minute" the 1 is not the limit
            if len(got) == 1 or (named or rate) and got:
                rows.append((where, got))
        goal = in_unit(value, unit)
        right = [w for w, got in rows if any(in_unit(n, u) == goal or not unit and value in (n, in_unit(n, u)[0], in_unit(n, u)[0] / 1000) for n, u, _ in got)]
        if len(rows) - len(right) <= 3:  # words found on many lines are too common to mean this constant
            maybe += [(name, plain(value) + (f" {unit}" if unit else ""), src, ", ".join(t for _, _, t in got[:3]), w) for w, got in rows if w not in right]
    return missing, gone, other, maybe


def main(argv=None, out=None) -> int:
    out = out or sys.stdout
    try:
        return run(argv, Clean(out))
    except (Stop, OSError, ValueError, OverflowError) as e:
        print(f"docs_drift: nothing was compared: {e}", file=sys.stderr)
        return 2


class Clean:
    """Names and paths go to the screen without control codes and invisible characters."""

    def __init__(self, out):
        self.out = out

    def write(self, text):
        return self.out.write("".join(c for c in text if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cf")))


def run(argv, out) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--code", nargs="+", required=True, help="folders or files with the code")
    ap.add_argument("--docs", nargs="+", required=True, help="folders or files with the docs")
    ap.add_argument("--cli", action="append", default=[], help="name of your command, when no package.json or pyproject.toml names it")
    ap.add_argument("--ignore", action="append", default=[], help="a name or a path start such as /internal that stays out of the docs on purpose")
    ap.add_argument("--all", action="store_true", help="list every name of a kind that the docs do not mention at all")
    a = ap.parse_args(argv)
    skipped, code, docs = [], Code(), Docs()
    samples = []
    for p in walk(a.code, CODE, skipped, SKIP):
        code.read(p, p.as_posix())
        samples += [p] if p.name in ENV_SAMPLE else []
    if not code.files:
        raise Stop(f"no code file this script knows in {', '.join(a.code)}")
    for p in walk(a.docs, DOCS, skipped, {".git", "node_modules"}):
        if p.name not in ("package.json", "pyproject.toml") and p not in samples:
            docs.read(p, p.as_posix(), code.clis | set(a.cli))
    if not docs.files:
        raise Stop(f"no docs file in {', '.join(a.docs)}")
    for p in samples:
        docs.read(p, p.as_posix(), set())
    if not any(code.names.values()):
        raise Stop("no route, flag, variable or error code was recognised in the code. See --help for the known patterns")
    missing, gone, other, maybe = compare(code, docs, a.ignore)
    for title, rows in (("ANOTHER DEFAULT", other), ("MAYBE ANOTHER LIMIT, READ THE LINE", maybe)):
        if rows:
            print(title, file=out)
        for name, value, src, said, where in rows:
            print(f"  {name} is {value} in the code ({src}), the docs say {said} ({where})", file=out)
    for title, rows in (("IN THE DOCS, NOT IN THE CODE", gone), ("IN THE CODE, NOT IN THE DOCS", missing)):
        if rows:
            print(title, file=out)
            for kind in dict.fromkeys(r[0] for r in rows):
                these = [r for r in rows if r[0] == kind]
                if rows is missing and len(these) > 5 and len(these) == len(code.names[kind]) and not a.all:
                    print(f"  all {len(these)} {kind}s, the docs name none: {', '.join(n for _, n, _ in these[:5])} ... (--all lists them)", file=out)
                    continue
                for _, name, where in these:
                    print(f"  {kind:<10}  {name}  ({where})", file=out)
    print(f"Read {code.files} code file(s) and {docs.files} docs file(s): "
          + ", ".join(f"{len(v)} {k}(s)" for k, v in code.names.items()) + f", {len(code.defaults) + len(code.consts)} number(s)", file=out)
    none = [k for k, v in code.names.items() if not v]
    if none:
        print(f"Not compared, none recognised in the code: {', '.join(k + 's' for k in none)}. Yours has some? Check those by hand", file=out)
    if code.names["flag"] and not any(code.clis) and not a.cli and any(fence and LONG.search(line) for _, line, _, fence in docs.lines):
        print("Not compared: the flags of commands in code blocks. Give the name of your command with --cli", file=out)
    for s in skipped:
        print(f"NOT READ: {s}", file=out)
    total = len(missing) + len(gone) + len(other) + len(maybe)
    print(f"{total} difference(s)", file=out)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
