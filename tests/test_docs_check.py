"""Tests for docs_check.py. Standard library only."""
import importlib.util
import io
import pathlib
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("docs_check", ROOT / "skills/technical-writer-agent/scripts/docs_check.py")
dc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dc)


def _docs():
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "guide.md").write_text("# Guide\n\n## Set up the client\n\nText.\n", encoding="utf-8")
    (d / "index.md").write_text(
        "# Home\n\n[ok](guide.md) [anchor ok](guide.md#set-up-the-client) [ext](https://example.com)\n"
        "[bad](missing.md) [bad anchor](guide.md#nope)\n\n"
        "```bash runnable\necho hello\n```\n\n```bash\necho skipped\n```\n\n`[inline](ignored.md)`\n",
        encoding="utf-8")
    return d


def test_links_found_and_anchors_checked():
    buf = io.StringIO()
    assert dc.main(["links", str(_docs())], out=buf) == 1
    text = buf.getvalue()
    assert "broken link missing.md" in text and "missing anchor #nope" in text
    assert "ignored.md" not in text and "2 problem(s)" in text


def test_extract_only_runnable_blocks():
    d = _docs()
    out = d / "out"
    buf = io.StringIO()
    assert dc.main(["extract", str(d / "index.md"), "--out", str(out)], out=buf) == 0
    files = list(out.iterdir())
    assert len(files) == 1 and files[0].suffix == ".sh"
    assert files[0].read_text() == "echo hello\n"


def test_slug_matches_github_style():
    assert dc.slug("Set up the `client`!") == "set-up-the-client"


def test_guard_record_then_check_unchanged_and_changed():
    with tempfile.TemporaryDirectory() as d:
        exp, state = pathlib.Path(d, "export.md"), pathlib.Path(d, "state.json")
        exp.write_text("# Setup\r\nInstall it.  \n\n")
        out = io.StringIO()
        assert dc.main(["guard", str(exp), "--doc", "guide", "--state", str(state)], out=out) == 1  # nothing recorded
        assert dc.main(["guard", str(exp), "--doc", "guide", "--state", str(state), "--record"], out=out) == 0
        exp.write_text("\ufeff# Setup\nInstall it.\n")  # same text after normalising
        assert dc.main(["guard", str(exp), "--doc", "guide", "--state", str(state)], out=out) == 0
        exp.write_text("# Setup\nInstall it.\nA reviewer added this line.\n")
        out = io.StringIO()
        assert dc.main(["guard", str(exp), "--doc", "guide", "--state", str(state)], out=out) == 1
        assert "CHANGED" in out.getvalue()


def test_guard_usage_error():
    import contextlib
    with tempfile.TemporaryDirectory() as d:
        exp = pathlib.Path(d, "e.md"); exp.write_text("x")
        with contextlib.redirect_stderr(io.StringIO()):
            assert dc.main(["guard", str(exp)]) == 2


def _in_empty_dir(body):
    import os
    import tempfile
    old = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            assert not os.path.exists(".crew")
            body(tmp)
        finally:
            os.chdir(old)


def test_scripts_run_with_no_crew_folder():
    import os
    import subprocess
    import sys as _sys
    scripts = sorted((pathlib.Path(__file__).resolve().parents[1] / "skills").glob("*/scripts/*.py"))
    assert scripts
    def body(tmp):
        for s in scripts:
            r = subprocess.run([_sys.executable, "-I", str(s), "--help"], capture_output=True, text=True, cwd=tmp,
                               timeout=60)
            assert r.returncode == 0, (s.name, r.stderr)
        assert not os.path.exists(".crew")
    _in_empty_dir(body)


# From an independent review on 31 December 2026.
def test_extract_never_writes_into_a_folder_that_holds_something():
    d = _docs()
    (d / "ex").mkdir()
    (d / "ex/001-index-L6.sh").write_text("mine", encoding="utf-8")
    assert dc.main(["extract", str(d), "--out", str(d / "ex")], out=io.StringIO()) == 2
    assert (d / "ex/001-index-L6.sh").read_text() == "mine"
    (d / "empty").mkdir()
    for name in ("empty", "new"):
        assert dc.main(["extract", str(d), "--out", str(d / name)], out=io.StringIO()) == 0 and len(list((d / name).iterdir())) == 1


def test_long_lines_take_no_time_and_headings_stay_the_same():
    import time
    assert dc.anchors("# A b ##\n## C# and F#\n### [Set up](x.md) now   \n#\ntext\n") == {"a-b", "c-and-f", "set-up-now"}
    start = time.time()
    dc.anchors("# a" + " " * 60000 + "b\n# " + "[" * 60000 + "\n" + "".join("`" * (i % 300 + 1) + "a" for i in range(900)))
    assert time.time() - start < 10


def test_no_control_codes_on_the_screen():
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "a.md").write_text("[x](no\x1b[2Jp​e)\n", encoding="utf-8")
    buf = io.StringIO()
    assert dc.main(["links", str(d)], out=buf) == 1
    assert "broken link no" in buf.getvalue() and "\x1b" not in buf.getvalue() and "​" not in buf.getvalue()
