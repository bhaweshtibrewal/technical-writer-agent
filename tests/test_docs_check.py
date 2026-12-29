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
