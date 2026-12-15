import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "render_learning_page.py"
spec = importlib.util.spec_from_file_location("render_learning_page", SCRIPT)
page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(page)


def test_repo_relative_links_point_at_github_and_others_are_kept():
    body = (
        '<a href="../reports/readiness-2027.md">note</a>'
        '<a href="auction-day.md">day</a>'
        '<a href="#part-i">contents</a>'
        '<a href="https://cricsheet.org/">cricsheet</a>'
        '<a href="mailto:x@example.com">mail</a>'
    )
    out = page.repo_links(body)
    assert f'href="{page.REPO}reports/readiness-2027.md"' in out
    assert f'href="{page.REPO}docs/auction-day.md"' in out
    assert 'href="#part-i"' in out
    assert 'href="https://cricsheet.org/"' in out
    assert 'href="mailto:x@example.com"' in out
