import argparse
import sys
from pathlib import Path

from .replay import replay
from .replay_input import LoadError, load_auction
from .report import render_report
from .rules import load_rules


def _write(text: str, out: Path | None) -> int:
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


def purse_arg(text: str) -> int:
    """A purse in lakh, typed as lakh (``1305``) or crore (``13.05cr``)."""
    raw = text.strip().casefold().replace("₹", "").replace(" ", "")
    try:
        if raw.endswith("cr"):
            return round(float(raw[:-2]) * 100)
        return int(raw)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"{text!r} is not a purse: give lakh (1305) or crore with cr (13.05cr)"
        ) from None


def gone_list(gone: str, path: Path | None) -> list[str]:
    """Names from ``--gone`` (comma-separated) and ``--gone-file`` (one per line)."""
    entries = gone.split(",")
    if path is not None:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise ValueError(
                f"cannot read the gone file {path}: {exc.strerror}"
            ) from None
        for line in text.splitlines():
            entries += line.split("#", 1)[0].split(",")
    return [e.strip() for e in entries if e.strip()]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="auction")
    sub = parser.add_subparsers(dest="command", required=True)
    rp = sub.add_parser(
        "replay", help="replay a recorded auction and write a Markdown report"
    )
    rp.add_argument("dataset", type=Path)
    rp.add_argument("--out", type=Path, help="output path (default: stdout)")
    mr = sub.add_parser(
        "market-report",
        help="evaluate the market model on 2023-2025 (needs the model extra)",
    )
    mr.add_argument("--out", type=Path, help="output path (default: stdout)")
    vr = sub.add_parser(
        "valuation-report",
        help="evaluate the valuation model and write the verdict (needs the model extra)",
    )
    vr.add_argument(
        "--out",
        type=Path,
        default=Path("reports/valuation-baseline.md"),
        help="report path (default: reports/valuation-baseline.md)",
    )
    vr.add_argument(
        "--verdict",
        type=Path,
        default=Path("data/valuation/verdict.json"),
        help="verdict path (default: data/valuation/verdict.json)",
    )
    sub.add_parser(
        "backtest",
        help="score the frozen pipeline on the 2026 auction, once (needs the model extra)",
    )
    sd = sub.add_parser(
        "serving-dry-run",
        help="resolve a target auction's serving manifest and check it (needs the model extra)",
    )
    sd.add_argument("target", type=int)
    cr = sub.add_parser(
        "ceiling-replay",
        help="replay 2026 with the M5 ceiling engine against naive strategies "
        "(retrospective; needs the model extra)",
    )
    cr.add_argument("--out", type=Path, help="output path (default: stdout)")
    cs = sub.add_parser(
        "ceiling-sheet",
        help="bid ceilings for every team and player in a coming auction, through "
        "its serving manifest (needs the model extra)",
    )
    cs.add_argument("target", type=int)
    cs.add_argument("--out", type=Path, help="Markdown sheet path (default: stdout)")
    cs.add_argument(
        "--csv", type=Path, help="also write one CSV row per team and player"
    )
    rp = sub.add_parser(
        "replan",
        help="one team's ceilings from its state during the auction (needs the model extra)",
    )
    rp.add_argument("target", type=int)
    rp.add_argument("team")
    rp.add_argument(
        "--purse",
        type=purse_arg,
        required=True,
        help="purse left: lakh (1305) or crore with cr (13.05cr)",
    )
    rp.add_argument("--open-slots", type=int, required=True)
    rp.add_argument("--open-overseas", type=int, required=True)
    rp.add_argument(
        "--gone",
        default="",
        help="players already sold or withdrawn: ids, full names or unique last "
        "names, comma-separated",
    )
    rp.add_argument(
        "--gone-file",
        type=Path,
        help="a file of players already gone, one per line (# starts a comment); "
        "added to --gone",
    )
    rp.add_argument("--out", type=Path, help="output path (default: stdout)")
    bf = sub.add_parser(
        "buyer-forecast",
        help="per player, each team's chance of being the buyer if he sells, in a "
        "coming auction (needs the model extra)",
    )
    bf.add_argument("target", type=int)
    bf.add_argument("--csv", type=Path, help="output path (default: stdout)")
    sc = sub.add_parser(
        "scorecard",
        help="score the predictions published before the 2027 auction against "
        "its results (needs the model extra)",
    )
    sc.add_argument("--out", type=Path, help="output path (default: stdout)")
    sp = sub.add_parser(
        "serving-pin",
        help="re-pin a serving manifest's input hashes after a deliberate data change",
    )
    sp.add_argument("target", type=int)
    args = parser.parse_args(argv)

    if args.command in ("serving-dry-run", "serving-pin"):
        from .serving import ManifestError, dry_run, write_inputs

        try:
            if args.command == "serving-pin":
                print(write_inputs(args.target))
                return 0
            text, code = dry_run(args.target)
        except ManifestError as exc:
            print(f"serving manifest error: {exc}", file=sys.stderr)
            return 1
        sys.stdout.write(text)
        return code

    if args.command == "backtest":
        from .backtest.run import PreflightError, run

        try:
            report_path, record_path = run()
        except PreflightError as exc:
            print(f"backtest refused: {exc}", file=sys.stderr)
            return 1
        print(report_path)
        print(record_path)
        return 0

    if args.command == "ceiling-sheet":
        from .ceiling.sheet import build, csv_text
        from .ceiling.sheet import render as render_sheet
        from .serving import ManifestError

        try:
            sheet = build(args.target)
        except ManifestError as exc:
            print(f"serving manifest error: {exc}", file=sys.stderr)
            return 1
        if args.csv:
            _write(csv_text(sheet), args.csv)
        return _write(render_sheet(sheet), args.out)

    if args.command == "replan":
        from .ceiling.sheet import replan
        from .market.features import TeamRow
        from .serving import ManifestError

        team = TeamRow(args.team, args.purse, args.open_slots, args.open_overseas)
        try:
            gone = gone_list(args.gone, args.gone_file)
            text = replan(args.target, team, gone)
        except (ManifestError, ValueError) as exc:
            print(f"replan error: {exc}", file=sys.stderr)
            return 1
        return _write(text, args.out)

    if args.command == "buyer-forecast":
        from .market.forecast import buyer_forecast
        from .serving import ManifestError

        try:
            text = buyer_forecast(args.target)
        except (ManifestError, ValueError) as exc:
            print(f"buyer-forecast error: {exc}", file=sys.stderr)
            return 1
        return _write(text, args.csv)

    if args.command == "scorecard":
        from .scorecard import FrozenFileError, render, score

        try:
            return _write(render(score()), args.out)
        except FrozenFileError as exc:
            print(f"scorecard refused: {exc}", file=sys.stderr)
            return 1

    if args.command == "ceiling-replay":
        from .ceiling.replay import run as run_ceiling_replay
        from .ceiling.report import render as render_ceiling

        return _write(render_ceiling(run_ceiling_replay()), args.out)

    if args.command == "valuation-report":
        from .valuation.report import write

        write(args.out, args.verdict)
        return 0

    if args.command == "market-report":
        from .market.report import render_report as render_market

        return _write(render_market(), args.out)

    try:
        auction = load_auction(args.dataset)
    except LoadError as exc:
        print(f"load error: {exc}", file=sys.stderr)
        return 1
    rules = load_rules(auction.year)
    notes = args.dataset / "findings.md"
    findings = notes.read_text(encoding="utf-8") if notes.exists() else ""
    text = render_report(auction, replay(auction, rules), rules, findings)
    return _write(text, args.out)


if __name__ == "__main__":
    sys.exit(main())
