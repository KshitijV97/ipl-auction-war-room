"""The versioned serving manifest: one recipe for every component a target auction uses.

``data/serving/<year>.json`` names the target auction, its history cutoff, and
for each component (price, buyer, P(sold), season points, FMV) the training
years, auction types, predictor and the verdict that chose it. It also pins
the SHA-256 of every input file. Historical fold evaluation stays in the
reports; the manifest only describes the final fit.

``problems`` compares the manifest with what the code and committed verdicts
would actually serve, so a recipe and its execution cannot drift apart
silently. ``target_input_problems`` lists the target auction's own inputs
that are not on disk yet.
"""

import hashlib
import json
import subprocess
from dataclasses import dataclass
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RULES = ROOT / "rules"
SCHEMA_VERSION = 1
COMPONENTS = ("price", "buyer", "p_sold", "points", "fmv")
MARKET = ("price", "buyer", "p_sold")
# A target auction has not happened: its pool carries no outcomes (pool.csv,
# not sales.csv). See auction.market.features.load_target_pool.
TARGET_FILES = ("meta.json", "pool.csv", "teams.csv", "team_aliases.csv")
VALUATION_INPUTS = (
    "valuation/auction_dates.json",
    "valuation/id_overrides.csv",
    "valuation/names.csv",
    "valuation/people.csv",
    "valuation/player_matches.csv.gz",
    "valuation/verdict.json",
)


class ManifestError(ValueError):
    pass


@dataclass(frozen=True)
class Component:
    train_years: tuple[int, ...]
    predictor: str
    verdict_source: str
    auction_types: tuple[str, ...] = ()
    population: str | None = None


@dataclass(frozen=True)
class ServingManifest:
    version: int
    target_auction: int
    cutoff_date: date
    components: dict[str, Component]
    fmv_curve: dict
    inputs: dict[str, str]
    decisions: tuple[str, ...]

    def years(self, component: str) -> tuple[int, ...]:
        return self.components[component].train_years

    def training_years(self) -> tuple[int, ...]:
        return tuple(
            sorted({y for c in self.components.values() for y in c.train_years})
        )


def manifest_path(target: int, data_dir: Path = DATA) -> Path:
    return data_dir / "serving" / f"{target}.json"


def load_manifest(target: int, data_dir: Path = DATA) -> ServingManifest:
    path = manifest_path(target, data_dir)
    if not path.is_file():
        raise ManifestError(f"no serving manifest for {target}: {path} is missing")
    raw = json.loads(path.read_text(encoding="utf-8"))
    try:
        components = {
            name: Component(
                tuple(c["train_years"]),
                c["predictor"],
                c["verdict_source"],
                tuple(c.get("auction_types", ())),
                c.get("population"),
            )
            for name, c in raw["components"].items()
        }
        return ServingManifest(
            raw["schema_version"],
            raw["target_auction"],
            date.fromisoformat(raw["cutoff_date"]),
            components,
            raw["fmv_curve"],
            raw["inputs"],
            tuple(raw.get("decisions", ())),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ManifestError(f"{path} is malformed: {exc!r}") from exc


def input_files(manifest: ServingManifest, data_dir: Path = DATA) -> list[Path]:
    """Every file the final fit reads: training-year datasets, valuation inputs, rules."""
    files = [
        p
        for y in manifest.training_years()
        for p in sorted((data_dir / str(y)).glob("*"))
        if p.is_file() and p.suffix != ".md"
    ]
    files += [data_dir / rel for rel in VALUATION_INPUTS]
    rules_dir = data_dir.parent / "rules"
    files += [rules_dir / f"{y}.json" for y in manifest.training_years()]
    files += [
        rules_dir / f"{manifest.target_auction}.json",
        rules_dir / "fantasy_points.json",
    ]
    return files


def hash_inputs(manifest: ServingManifest, data_dir: Path = DATA) -> dict[str, str]:
    root = data_dir.parent
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in input_files(manifest, data_dir)
        if p.is_file()
    }


def _served(data_dir: Path) -> dict[str, object]:
    """What the code and committed verdicts serve today, by component."""
    from .market.buyer import BuyerModel
    from .market.predict import chosen_price, chosen_sold
    from .valuation.evaluate import FMV_SERVED_YEARS

    verdict = json.loads(
        (data_dir / "valuation" / "verdict.json").read_text(encoding="utf-8")
    )
    return {
        "price": chosen_price(data_dir).__name__,
        "buyer": BuyerModel.__name__,
        "p_sold": chosen_sold(data_dir).__name__,
        "points": verdict.get("served")
        or ("model" if verdict.get("verdict") == "usable" else "baseline"),
        "fmv": verdict["fmv_curve"]["form"],
        "fmv_curve": verdict["fmv_curve"],
        "fmv_years": tuple(FMV_SERVED_YEARS),
    }


def problems(manifest: ServingManifest, data_dir: Path = DATA) -> list[str]:
    """Every way the manifest disagrees with the code, the verdicts or the inputs."""
    from .market.features import load_market_year
    from .market.sold import scope
    from .valuation.history import auction_dates

    out = []
    if manifest.version != SCHEMA_VERSION:
        out.append(f"schema_version {manifest.version} is not {SCHEMA_VERSION}")
    missing = [c for c in COMPONENTS if c not in manifest.components]
    if missing:
        return out + [f"components missing: {missing}"]
    dates = auction_dates()
    if dates.get(manifest.target_auction) != manifest.cutoff_date:
        out.append(
            f"cutoff_date {manifest.cutoff_date} is not the recorded auction date "
            f"{dates.get(manifest.target_auction)}"
        )
    for name, component in manifest.components.items():
        late = [y for y in component.train_years if y >= manifest.target_auction]
        if late:
            out.append(f"{name} trains on {late}, not before {manifest.target_auction}")
        if not component.train_years:
            out.append(f"{name} has no training years")

    served = _served(data_dir)
    for name in ("price", "buyer", "p_sold", "points", "fmv"):
        if manifest.components[name].predictor != served[name]:
            out.append(
                f"{name} predictor is {manifest.components[name].predictor!r} in the "
                f"manifest but {served[name]!r} is served"
            )
    if manifest.fmv_curve != served["fmv_curve"]:
        out.append("fmv_curve differs from data/valuation/verdict.json")
    if manifest.years("fmv") != served["fmv_years"]:
        out.append(
            f"fmv train_years {manifest.years('fmv')} differ from the years the "
            f"served curve was fitted on {served['fmv_years']}"
        )

    for name in MARKET + ("fmv",):
        component = manifest.components[name]
        types = []
        for y in component.train_years:
            meta_path = data_dir / str(y) / "meta.json"
            meta = (
                json.loads(meta_path.read_text(encoding="utf-8"))
                if meta_path.is_file()
                else {}
            )
            types.append(meta.get("auction_type", "mini"))
        if tuple(sorted(set(types))) != tuple(sorted(component.auction_types)):
            out.append(
                f"{name} auction_types {component.auction_types} do not match its "
                f"training years' types {tuple(sorted(set(types)))}"
            )
    years = manifest.years("p_sold")
    population = scope({y: load_market_year(y, data_dir) for y in years}, years)
    if manifest.components["p_sold"].population != population:
        out.append(
            f"p_sold population is {manifest.components['p_sold'].population!r} in the "
            f"manifest but the training years give {population!r}"
        )

    actual = hash_inputs(manifest, data_dir)
    for path in sorted(set(manifest.inputs) | set(actual)):
        if path not in actual:
            out.append(f"input {path} is pinned but missing")
        elif path not in manifest.inputs:
            out.append(f"input {path} is read but not pinned")
        elif manifest.inputs[path] != actual[path]:
            out.append(f"input {path} changed since it was pinned")
    return out


def check(manifest: ServingManifest, data_dir: Path = DATA) -> None:
    found = problems(manifest, data_dir)
    if found:
        raise ManifestError(
            f"serving manifest for {manifest.target_auction} does not match: "
            + "; ".join(found)
        )


def target_input_problems(
    manifest: ServingManifest, data_dir: Path = DATA
) -> list[str]:
    """The target auction's own inputs (pool, teams) that are not on disk."""
    directory = data_dir / str(manifest.target_auction)
    return [
        f"data/{manifest.target_auction}/{name} is missing"
        for name in TARGET_FILES
        if not (directory / name).is_file()
    ]


def code_commit(root: Path = ROOT) -> str:
    def git(*args):
        return subprocess.run(
            ["git", *args], cwd=root, capture_output=True, text=True, check=False
        ).stdout.strip()

    head = git("rev-parse", "--short", "HEAD") or "unknown"
    return head + (
        "-dirty" if git("status", "--porcelain", "--untracked-files=no") else ""
    )


def dry_run(target: int, data_dir: Path = DATA) -> tuple[str, int]:
    """A human-readable resolution of the manifest, and an exit code (0 only if servable)."""
    manifest = load_manifest(target, data_dir)
    found = problems(manifest, data_dir)
    missing = target_input_problems(manifest, data_dir)
    where = manifest_path(target, data_dir).relative_to(data_dir.parent)
    lines = [
        f"Serving manifest {where} (schema {manifest.version})",
        f"Target auction: {target}, history cutoff {manifest.cutoff_date}",
        f"Code commit: {code_commit(data_dir.parent)}",
        "",
        "| Component | Training years | Auction types | Predictor | Verdict source |",
        "|---|---|---|---|---|",
    ]
    for name in COMPONENTS:
        c = manifest.components[name]
        predictor = c.predictor + (f" ({c.population})" if c.population else "")
        lines.append(
            f"| {name} | {', '.join(map(str, c.train_years))} | "
            f"{', '.join(c.auction_types) or 'seasons'} | {predictor} | {c.verdict_source} |"
        )
    lines += ["", f"Pinned inputs: {len(manifest.inputs)}"]
    lines += [f"Decision: {d}" for d in manifest.decisions]
    lines.append("")
    lines += (
        ["Recipe check: ok"]
        if not found
        else ["Recipe check: FAIL", *[f"  {p}" for p in found]]
    )
    if missing:
        lines += [
            f"Target inputs: missing, so {target} cannot be served yet",
            *[f"  {m}" for m in missing],
        ]
    else:
        lines.append("Target inputs: present")
    return "\n".join(lines) + "\n", 0 if not found and not missing else 1


def write_inputs(target: int, data_dir: Path = DATA) -> Path:
    """Re-pin the input hashes after a deliberate data change."""
    path = manifest_path(target, data_dir)
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw["inputs"] = hash_inputs(load_manifest(target, data_dir), data_dir)
    path.write_text(
        json.dumps(raw, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return path
