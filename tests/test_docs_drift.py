"""Tests for docs_drift.py with invented projects. Standard library only."""
import importlib.util
import io
import pathlib
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("docs_drift", ROOT / "skills/technical-writer-agent/scripts/docs_drift.py")
dd = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dd)


def run(code, docs, *more):
    """code and docs are {file name: text}. Returns (exit code, printed text)."""
    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        for side, files in (("code", code), ("docs", docs)):
            (t / side).mkdir()
            for name, text in files.items():
                (t / side / name).parent.mkdir(parents=True, exist_ok=True)
                (t / side / name).write_text(text, encoding="utf-8")
        out = io.StringIO()
        got = dd.main(["--code", str(t / "code"), "--docs", str(t / "docs"), *more], out=out)
        return got, out.getvalue().replace(str(t) + "/", "")


def test_the_example_gives_its_eight_differences():
    out = io.StringIO()
    ex = ROOT / "examples/drift"
    assert dd.main(["--code", str(ex / "src"), "--docs", str(ex / "docs")], out=out) == 1
    text = out.getvalue()
    for want in ("DELETE /api/v1/exports/{id}", "--dry-run", "ACME_WEBHOOK_URL", "export_running", "POST /api/v1/exports/{id}/retry", "--quiet",
                 "--timeout is 30 in the code", "MAX_RANGE_DAYS is 366 days", "8 difference(s)"):
        assert want in text, (want, text)


def test_docs_that_match_are_clean():
    code, out = run({"a.js": "app.get('/users/:id', show)\napp.use(json())\nconst k = process.env.STRIPE_KEY\n"},
                    {"r.md": "### GET /users/{userId}\n\nSet `STRIPE_KEY`.\n"})
    assert code == 0 and "0 difference(s)" in out, out


def test_a_mounted_router_matches_the_full_path():
    code, out = run({"a.ts": "router.post('/users', create)\n"}, {"r.md": "`POST https://api.example.com/v1/users`\n"})
    assert code == 0, out


def test_route_styles():
    files = {"app/api/teams/[id]/route.ts": "export async function DELETE() {}\n", "m.go": 'mux.HandleFunc("GET /health", h)\nr.Get("/jobs/{id}", j)\n',
             "f.py": '@bp.route("/pay", methods=["POST"])\ndef pay(): ...\n', "S.java": '@GetMapping("/orders")\n', "r.php": "Route::put('/cart', X::class);\n"}
    out = run(files, {"r.md": "nothing"}, "--all")[1]
    for want in ("DELETE /api/teams/{id}", "GET /health", "GET /jobs/{id}", "POST /pay", "GET /orders", "PUT /cart"):
        assert want in out, (want, out)


def test_client_calls_and_comments_are_no_routes():
    code, out = run({"a.js": "axios.get('/users')\ncache.get('/x')\n// app.get('/old', f)\nprocess.env.A_KEY\n"}, {"r.md": "`A_KEY`"})
    assert code == 0 and "0 route(s)" in out, out


def test_curl_in_the_docs_is_a_route():
    code, out = run({"a.js": "app.get('/users', f)\n"}, {"r.md": "```bash\ncurl https://x.example.com/users \\\n  -d '{}'\n```\n"})
    assert code == 1 and "POST /users" in out, out


def test_flags_of_other_tools_are_left_alone():
    docs = {"r.md": "```bash\nnpm install --save-dev acme\nacme run --fast\n```\n"}
    code, out = run({"c.js": "program.option('-s, --slow', 'x')\n", "package.json": '{"name": "acme", "bin": "c.js"}'}, docs)
    assert code == 1 and "--fast" in out and "--save-dev" not in out and "--slow" in out, out


def test_defaults_of_flags_and_variables():
    code, out = run({"a.js": "const p = process.env.APP_PORT || 3000\n"}, {"r.md": "`APP_PORT`: the port, default 8080\n"})
    assert code == 1 and "APP_PORT is 3,000 in the code" in out and "say 8080" in out, out
    assert run({"a.js": "const p = process.env.APP_PORT || 3000\n"}, {"r.md": "`APP_PORT`: the port, default 3,000\n"})[0] == 0


def test_limits_in_other_units_are_equal():
    code = {"a.ts": "export const SESSION_TIMEOUT_MS = 30 * 60 * 1000\nprocess.env.A_KEY\n"}
    assert run(code, {"r.md": "`A_KEY`\n\nA session has a timeout of 30 minutes.\n"})[0] == 0
    got, out = run(code, {"r.md": "`A_KEY`\n\nA session has a timeout of 15 minutes.\n"})
    assert got == 1 and "MAYBE" in out and "15 minutes" in out, out


def test_an_env_file_is_never_opened_and_a_sample_counts_as_docs():
    code, out = run({"a.py": 'os.getenv("ONLY_IN_ENV")\nos.getenv("IN_SAMPLE")\n', ".env": "ONLY_IN_ENV=secret-value\n", ".env.example": "IN_SAMPLE=\n"}, {"r.md": "x"})
    assert code == 1 and "ONLY_IN_ENV" in out and "secret-value" not in out and "variable    IN_SAMPLE" not in out, out


def test_nothing_to_compare_is_never_all_good():
    assert run({}, {"r.md": "x"})[0] == 2
    assert run({"a.py": ""}, {"r.md": "x"})[0] == 2
    assert run({"a.py": 'os.getenv("A_KEY")\n'}, {})[0] == 2
    assert dd.main(["--code", "no-such-folder", "--docs", "."], out=io.StringIO()) == 2
    out = run({"a.py": 'os.getenv("A_KEY")\n'}, {"r.md": "`A_KEY`"})[1]
    assert "none recognised in the code: routes, flags, error codes" in out, out


def test_ignore_keeps_internal_names_out():
    assert run({"a.js": "app.get('/internal/ping', f)\n"}, {"r.md": "x"}, "--ignore", "/internal")[0] == 0
