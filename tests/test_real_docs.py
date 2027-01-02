"""Docs and code as people write them: right links called broken, numbers read in part and differences passed over."""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_docs_drift as drift  # noqa: E402
import test_false_all_clear as links  # noqa: E402

ROUTE = "app.get('/users/:id', f)\napp.delete('/users/:id', f)\n"


def test_anchor_of_a_heading_with_code_or_an_underscore():
    text = "## The `API_KEY` variable\n\n## max_items and _more_\n\n## `__init__`\n\n"
    good = "[a](#the-api_key-variable) [b](#max_items-and-more) [c](#__init__)"
    code, out = links.run({"a.md": text + good}, "links", "@a.md")
    assert code == 0, out
    code, out = links.run({"a.md": text + "[a](#the--variable) [b](#maxitems-and-more)"}, "links", "@a.md")
    assert code == 1 and "2 problem(s)" in out, out


def test_anchor_of_an_underlined_heading_and_a_set_one():
    code, out = links.run({"a.md": "First part\n==========\n\nNext\n---\n\n## Long name {#short}\n\n[a](#first-part) [b](#next) [c](#short)"}, "links", "@a.md")
    assert code == 0, out
    code, out = links.run({"a.md": "- item\n---\n\n| a |\n|---|\n\n---\n[a](#item) [b](#a)"}, "links", "@a.md")
    assert code == 1 and "2 problem(s)" in out, out


def blocks(text):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d)
        (p / "a.md").write_text(text, encoding="utf-8")
        code = links.dc.main(["extract", str(p / "a.md"), "--out", str(p / "o")], out=links.io.StringIO())
        return code, [x.read_text(encoding="utf-8") for x in sorted((p / "o").glob("*"))]


def test_runnable_block_in_a_list_loses_the_indent():
    assert blocks("1. Run\n\n   ```python runnable\n   if 1:\n       print(1)\n   ```\n") == (0, ["if 1:\n    print(1)\n"])


def test_an_example_of_a_runnable_block_is_not_run():
    assert blocks("````md\n```bash runnable\nexit 1\n```\n````\n\n```bash runnable\ntrue\n```\n") == (0, ["true\n"])


def test_a_table_with_wide_columns():
    docs = "| Verb   | Path         |\n|--------|--------------|\n| DELETE | `/users/:id` |\n| GET    | `/users/:id` |\n| GET    | `/gone`      |\n"
    code, out = drift.run({"a.js": ROUTE}, {"r.md": docs})
    assert "GET /gone" in out and "1 difference(s)" in out, out


def test_a_default_that_is_a_sum_is_read_whole():
    for code in ("const t = process.env.APP_WAIT || 60 * 1000\n", "const t = Number(process.env.APP_WAIT ?? 60*1000);\n", "t = int(os.getenv('APP_WAIT', 60 * 1000))\n"):
        got, out = drift.run({"a.js": code}, {"r.md": "`APP_WAIT`: default 60000\n"})
        assert got == 0, (code, out)
        got, out = drift.run({"a.js": code}, {"r.md": "`APP_WAIT`: default 60\n"})
        assert got == 1 and "APP_WAIT is 60,000" in out, (code, out)
    for code in ("p.add_argument('--wait', default=60 * 1000)\n", "y.option('wait', {default: 60 * 1000})\n"):
        got, out = drift.run({"a.py": code}, {"r.md": "`--wait`: default 60000\n"})
        assert got == 0, (code, out)
        assert "--wait is 60,000" in drift.run({"a.py": code}, {"r.md": "`--wait`: default 60\n"})[1], code


def test_a_default_that_can_not_be_read_whole_is_no_number():
    for tail in ("60 * MINUTE", "1e6", "0x10", "60 / 2", "5 - 1"):
        got, out = drift.run({"a.js": "const t = process.env.APP_WAIT || %s;\n" % tail}, {"r.md": "`APP_WAIT`: default 7\n"})
        assert got == 0, (tail, out)
        got, out = drift.run({"a.py": "p.add_argument('--wait', default=%s)\n" % tail}, {"r.md": "`--wait`: default 7\n"})
        assert got == 0, (tail, out)


def test_an_example_id_in_the_docs_is_the_route():
    docs = "```bash\ncurl https://x.example.com/users/123\ncurl -X DELETE https://x.example.com/users/usr_9f2\n```\n"
    code, out = drift.run({"a.js": ROUTE}, {"r.md": docs})
    assert code == 0, out
    code, out = drift.run({"a.js": ROUTE}, {"r.md": docs + "`GET /users/export` and `GET /teams/123`\n"})
    assert "GET /users/export" in out and "GET /teams/123" in out and "2 difference(s)" in out, out


def test_a_docs_page_named_like_a_test_is_read():
    code, out = drift.run({"a.js": ROUTE}, {"test_mode.md": "`GET /gone`\n", "r.md": "`GET /users/:id` `DELETE /users/:id`\n"})
    assert code == 1 and "GET /gone" in out, out


def test_flags_in_commands_need_the_name_of_the_command():
    files = {"a.py": "p.add_argument('--fast')\n"}, {"r.md": "`--fast`\n\n```bash\nacme run --gone\n```\n"}
    code, out = drift.run(*files)
    assert "--cli" in out, out
    code, out = drift.run(*files, "--cli", "acme")
    assert code == 1 and "--gone" in out and "--cli" not in out, out


def test_a_default_named_in_the_help_text_is_not_the_default():
    code = {"a.py": "p.add_argument('--wait', help='seconds (default: 30)', default=60)\n"}
    got, out = drift.run(code, {"r.md": "`--wait`: default 30\n"})
    assert got == 1 and "--wait is 60" in out, out
