"""Hard inputs that once gave a false "all good"."""
import contextlib
import importlib.util
import io
import pathlib
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("docs_check", ROOT / "skills/technical-writer-agent/scripts/docs_check.py")
dc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dc)


def run(files, *args):
    with tempfile.TemporaryDirectory() as d:
        for name, body in files.items():
            p = pathlib.Path(d, name)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
        out = io.StringIO()
        with contextlib.redirect_stderr(out):
            code = dc.main([a.replace("@", d + "/") for a in args], out=out)
        return code, out.getvalue()


def test_nothing_to_check_is_exit_2():
    for files, args in (({}, ("links", "@gone")), ({"a.md": "x"}, ("links", "@a.md", "@gone.md")), ({"a.txt": "x"}, ("links", "@")),
                        ({"a.txt": "x"}, ("links", "@a.txt")), ({"a.md": "text"}, ("extract", "@a.md", "--out", "@out")),
                        ({"e.md": "\n"}, ("guard", "@e.md", "--doc", "g", "--state", "@s.json", "--record")),
                        ({}, ("guard", "@gone.md", "--doc", "g", "--state", "@s.json"))):
        code, text = run(files, *args)
        assert code == 2 and "nothing was checked" in text, (args, code, text)


def test_every_kind_of_link_is_read():
    for body in ("[r][1]\n\n[1]: gone.md\n", '<img alt="x"\n  src="gone.md">', "<a href='gone.md'>x</a>", "[a](<gone.md>)",
                 "[a](gone.md 'title')", "[![img](https://e.org/i.png)](gone.md)", "[a\nb](gone.md)", "[a](gone.md?x=1)", "[a](gone(1).md)"):
        code, text = run({"a.md": body}, "links", "@a.md")
        assert code == 1 and "broken link gone" in text and "1 problem(s)" in text, (body, text)


def test_reference_without_definition():
    code, text = run({"a.md": "[x][one] [y][two]\n\n[one]: https://e.org\n"}, "links", "@a.md")
    assert code == 1 and "without a definition" in text, text


def test_a_longer_fence_does_not_hide_the_rest():
    code, text = run({"a.md": "````md\n```\ncode\n```\n````\n\n[a](gone.md)\n\n```x```\n\n[b](gone2.md)\n"}, "links", "@a.md")
    assert code == 1 and "2 problem(s)" in text, text


def test_good_links_pass():
    files = {"a.md": "# A\n\n## Set up\n\n## Set up\n\n<a id=\"here\"></a>[1](my%20file.md) [2](#set-up-1) [3](#here) [4](b.md?v=2#b) x[0][1]\n",
             "my file.md": "x", "b.md": "﻿# B\n"}
    code, text = run(files, "links", "@")
    assert code == 0 and "3 file(s), 0 problem(s)" in text, text


def test_a_parent_folder_named_like_a_skipped_one_is_read():
    code, text = run({"node_modules/docs/a.md": "[a](gone.md)", "node_modules/docs/.git/b.md": "[a](gone.md)"}, "links", "@node_modules/docs")
    assert code == 1 and "1 file(s), 1 problem(s)" in text, text


def test_other_doc_files_are_named():
    code, text = run({"a.md": "x", "b.mdx": "[a](gone.md)", "c.markdown": "[a](gone.md)"}, "links", "@")
    assert code == 1 and "NOT CHECKED: 1 file(s)" in text and "2 file(s), 1 problem(s)" in text, text


def test_runnable_tag_in_any_style():
    body = "```bash Runnable\necho 1\n```\n\n```python,runnable\nprint(2)\n```\n\n```bash not-runnable\necho 3\n```\n"
    code, text = run({"a.md": body}, "extract", "@a.md", "--out", "@out")
    assert code == 0 and "2 runnable block(s)" in text and ".sh" in text and ".py" in text, text
