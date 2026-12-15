import html
import importlib.util
import re
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "render_predictions_page.py"
spec = importlib.util.spec_from_file_location("render_predictions_page", SCRIPT)
page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(page)


def test_buyer_card_labels_match_the_table_headers():
    # On phones each buyer-table row is a card whose labels come from data-label;
    # they must read the same as the column headers they stand in for.
    out = page.render("")
    table = re.search(r'<table class="buyers">(.*?)</table>', out, re.DOTALL).group(1)
    heads = [html.unescape(h) for h in re.findall(r'<th scope="col">(.*?)</th>', table)]
    assert heads == list(page.BUYER_COLS)
    rows = re.findall(r"<tr><th scope=\"row\">.*?</tr>", table)
    assert len(rows) == 10
    for row in rows:
        labels = [html.unescape(x) for x in re.findall(r'data-label="([^"]*)"', row)]
        assert labels == heads[1:]
