"""Create the wf-npreadqc report from NanoPlot, Porechop_ABI and chopper outputs."""
import json
import os
import re

from dominate.tags import a, b, code, div, h5, li, p, ul
from dominate.util import text
from ezcharts.components.ezchart import EZChart
from ezcharts.layout.snippets import Grid, Tabs
from ezcharts.layout.snippets.table import DataTable
from ezcharts.plots import BokehPlot
from ezcharts.plots.util import empty_plot
import numpy as np
import pandas as pd

from .snpcode_report import AMBER, SNPcodeReport, TEAL  # noqa: ABS101
from .util import get_named_logger, wf_parser  # noqa: ABS101

WORKFLOW_NAME = "wf-npreadqc"
STAGES = ("raw", "filtered")
STAGE_LABELS = {"raw": "Raw", "filtered": "Filtered"}
STAGE_COLOURS = {"raw": TEAL, "filtered": AMBER}
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")


def nanoplot_paths(nanoplot_dir, alias, stage):
    """Return the NanoPlot output directory and file prefix of a sample stage."""
    return (
        os.path.join(nanoplot_dir, f"{alias}__nanoplot_{stage}"),
        f"{alias}_{stage}_")


def read_nanostats(path):
    """Read a NanoPlot `--tsv_stats` NanoStats.txt file into a dict of strings."""
    stats = {}
    with open(path) as fh:
        next(fh)  # header: "Metrics\tdataset"
        for line in fh:
            key, _, value = line.rstrip("\n").partition("\t")
            if key:
                stats[key.rstrip(":")] = value.strip()
    return stats


def load_stage(nanoplot_dir, alias, stage):
    """Load the NanoPlot results of one sample stage, or `None` if it was not run."""
    outdir, prefix = nanoplot_paths(nanoplot_dir, alias, stage)
    stats_file = os.path.join(outdir, f"{prefix}NanoStats.txt")
    if not os.path.exists(stats_file):
        return None
    data_file = os.path.join(outdir, f"{prefix}NanoPlot-data.tsv.gz")
    data = None
    if os.path.exists(data_file):
        data = pd.read_csv(
            data_file, sep="\t", usecols=["lengths", "quals"],
            dtype={"lengths": "int64", "quals": "float64"})
    report_file = os.path.join(outdir, f"{prefix}NanoPlot-report.html")
    return {
        "stats": read_nanostats(stats_file), "data": data,
        "has_report": os.path.exists(report_file)}


def read_log(path):
    """Read a log file with terminal colour codes removed."""
    if not path or not os.path.exists(path):
        return None
    with open(path, errors="replace") as fh:
        return ANSI_ESCAPE.sub("", fh.read())


def to_int(text):
    """Parse an integer that may contain thousands separators."""
    return int(text.replace(",", ""))


def parse_porechop_log(path):
    """Extract read counts and the adapters found from a Porechop_ABI log."""
    text = read_log(path)
    if text is None:
        return None
    result = {
        "adapters": [],
        "abi_failed": "ab initio adapter inference failed" in text,
    }
    patterns = {
        "trimmed_start": r"([\d,]+) / ([\d,]+) reads had adapters trimmed from "
                         r"their start \(([\d,]+) bp removed\)",
        "trimmed_end": r"([\d,]+) / ([\d,]+) reads had adapters trimmed from "
                       r"their end \(([\d,]+) bp removed\)",
        "discarded_middle": r"([\d,]+) / ([\d,]+) reads were discarded based on "
                            r"middle adapters",
        "split_middle": r"([\d,]+) / ([\d,]+) reads were split based on "
                        r"middle adapters",
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text)
        if match:
            result[key] = [to_int(x) for x in match.groups()]
    # adapter sequences are listed under the "Trimming adapters from read ends"
    # heading as `name: SEQUENCE` lines
    block = text.split("Trimming adapters from read ends", 1)
    if len(block) == 2:
        for line in block[1].splitlines()[1:]:
            match = re.match(r"^\s*(\S+):\s+([ACGTUN]+)\s*$", line)
            if match:
                result["adapters"].append(match.groups())
            elif line.strip() and not result["adapters"]:
                continue
            elif line.strip():
                break
    if "No reads" in text and "trimmed_start" not in result:
        result["skipped"] = True
    return result


def parse_chopper_log(path):
    """Return `(kept, total)` reads from a chopper log, or `None`."""
    text = read_log(path)
    if text is None:
        return None
    match = re.search(r"Kept (\d+) reads out of (\d+) reads", text)
    return tuple(int(x) for x in match.groups()) if match else None


def as_number(value):
    """Return the leading number of a NanoStats value, or `None`."""
    if value is None:
        return None
    match = re.match(r"^\s*([\d.]+)", str(value).replace(",", ""))
    return float(match.group(1)) if match else None


def fmt_int(value):
    """Format a count with thousands separators."""
    return "-" if value is None else f"{int(round(value)):,}"


def fmt_bases(value):
    """Format a number of bases with a unit."""
    if value is None:
        return "-"
    for unit, size in (("Gb", 1e9), ("Mb", 1e6), ("kb", 1e3)):
        if value >= size:
            return f"{value / size:.2f} {unit}"
    return f"{int(value)} b"


def fmt_float(value, digits=1):
    """Format a float, or a dash if missing."""
    return "-" if value is None else f"{value:.{digits}f}"


def fmt_pct(part, whole):
    """Format a percentage, or a dash if it cannot be computed."""
    if part is None or not whole:
        return "-"
    return f"{100 * part / whole:.1f}%"


def summary_row(alias, stats):
    """Build one row of a results table from NanoStats values."""
    get = stats.get
    n_reads = as_number(get("number_of_reads"))
    q10 = get("Reads >Q10")
    return {
        "Sample": alias,
        "Reads": fmt_int(n_reads),
        "Total bases": fmt_bases(as_number(get("number_of_bases"))),
        "Mean length": fmt_int(as_number(get("mean_read_length"))),
        "Median length": fmt_int(as_number(get("median_read_length"))),
        "Read N50": fmt_int(as_number(get("n50"))),
        "Longest read": fmt_int(as_number(get("longest_read_(with_Q):1"))),
        "Mean Q": fmt_float(as_number(get("mean_qual"))),
        "Median Q": fmt_float(as_number(get("median_qual"))),
        "Reads >Q10": q10.split(")")[0] + ")" if q10 else "-",
    }


def nice_step(value):
    """Round a bin width up to 1, 2 or 5 times a power of ten."""
    if value <= 0:
        return 1
    power = 10 ** np.floor(np.log10(value))
    for mult in (1, 2, 5, 10):
        if value <= mult * power:
            return mult * power
    return 10 * power


def new_plot(title, x_label, y_label):
    """Create an empty Bokeh plot with the report styling."""
    plt = BokehPlot()
    fig = plt._fig
    fig.title.text = title
    fig.xaxis.axis_label = x_label
    fig.yaxis.axis_label = y_label
    return plt


def finish_legend(plt):
    """Place the legend and let it hide series on click."""
    if plt._fig.legend:
        plt._fig.legend.location = "top_right"
        plt._fig.legend.click_policy = "hide"


def length_histogram(stage_data):
    """Overlaid read length histograms of the available stages."""
    all_lengths = np.concatenate([d.lengths.values for d in stage_data.values()])
    if all_lengths.size == 0:
        return empty_plot()
    view_end = max(np.quantile(all_lengths, 0.99), 1)
    step = max(1, nice_step(view_end / 80))
    edges = np.arange(0, all_lengths.max() + step, step)
    plt = new_plot("Read length", "Read length (bases)", "Number of reads")
    for stage, data in stage_data.items():
        counts, _ = np.histogram(data.lengths.values, bins=edges)
        plt._fig.quad(
            top=counts, bottom=0, left=edges[:-1], right=edges[1:],
            fill_color=STAGE_COLOURS[stage], line_color=STAGE_COLOURS[stage],
            fill_alpha=0.55, legend_label=STAGE_LABELS[stage])
    plt._fig.x_range.start = 0
    plt._fig.x_range.end = view_end * 1.05
    plt._fig.y_range.start = 0
    finish_legend(plt)
    return plt


def quality_histogram(stage_data):
    """Overlaid mean read quality histograms of the available stages."""
    all_quals = np.concatenate([d.quals.values for d in stage_data.values()])
    if all_quals.size == 0:
        return empty_plot()
    edges = np.arange(
        np.floor(all_quals.min()), np.ceil(all_quals.max()) + 0.5, 0.5)
    if edges.size < 2:
        edges = np.array([all_quals.min() - 0.5, all_quals.max() + 0.5])
    plt = new_plot("Read quality", "Mean read quality (Q)", "Number of reads")
    for stage, data in stage_data.items():
        counts, _ = np.histogram(data.quals.values, bins=edges)
        plt._fig.quad(
            top=counts, bottom=0, left=edges[:-1], right=edges[1:],
            fill_color=STAGE_COLOURS[stage], line_color=STAGE_COLOURS[stage],
            fill_alpha=0.55, legend_label=STAGE_LABELS[stage])
    plt._fig.y_range.start = 0
    finish_legend(plt)
    return plt


def yield_plot(stage_data, max_points=2000):
    """Bases in reads at least as long as each length, per stage."""
    if all(d.empty for d in stage_data.values()):
        return empty_plot()
    total = max(d.lengths.sum() for d in stage_data.values())
    unit, size = next(
        (u, v) for u, v in (("Gb", 1e9), ("Mb", 1e6), ("kb", 1e3), ("bases", 1))
        if total >= v or v == 1)
    plt = new_plot(
        "Yield by read length", "Minimum read length (bases)", f"Yield ({unit})")
    for stage, data in stage_data.items():
        if data.empty:
            continue
        lengths = np.sort(data.lengths.values)[::-1]
        cumulative = np.cumsum(lengths) / size
        keep = np.unique(np.linspace(0, lengths.size - 1, max_points).astype(int))
        plt._fig.line(
            lengths[keep], cumulative[keep], line_width=3,
            line_color=STAGE_COLOURS[stage], legend_label=STAGE_LABELS[stage])
    plt._fig.x_range.start = 0
    plt._fig.y_range.start = 0
    finish_legend(plt)
    return plt


def stage_plots(stage_data, empty_message, need=("raw",)):
    """Draw the length, quality and yield plots for the given stages.

    If any stage in `need` has no data, show `empty_message` instead.
    """
    if not stage_data or any(stage not in stage_data for stage in need):
        p(empty_message, className="mt-3")
        return
    with Grid(columns=3):
        EZChart(length_histogram(stage_data), height="400px")
        EZChart(quality_histogram(stage_data), height="400px")
        EZChart(yield_plot(stage_data), height="400px")


def sample_dropdown(aliases):
    """Yield `(alias, container)` for each sample, chosen from a dropdown menu.

    The menu button shows the name of the sample on display.
    """
    with div(className="d-flex align-items-center gap-2 mb-2"):
        b("Select sample:")
    tabs = Tabs()
    menu = tabs.add_dropdown_menu(aliases[0], change_header=True)
    for alias in aliases:
        with menu:
            tab = tabs.add_dropdown_tab(alias)
        yield alias, tab


def sample_files_note(alias):
    """Point to the sample's own files in the output folder."""
    p(
        "This sample's reads, logs and NanoPlot results are in the ",
        code(f"{alias}/"), " folder of the workflow output.",
        className="snp-note mt-2")


def nanostats_table(stages):
    """Show every NanoStats metric side by side for the available stages."""
    columns = {
        STAGE_LABELS[stage]: pd.Series(result["stats"])
        for stage, result in stages.items()}
    df = pd.DataFrame(columns)
    df.index = [
        name[:1].upper() + name[1:].replace("_", " ") for name in df.index]
    df.index.name = "Metric"
    DataTable.from_pandas(df.fillna("-"))


MIDDLE_MODES = {
    "split": "split at the adapter into separate reads",
    "discard": "discarded",
    "none": "kept unchanged (middle adapters were not searched for)",
}


def filtration_details(porechop, chopper, middle_mode="split"):
    """Describe what Porechop_ABI and chopper did to one sample."""
    items = []
    if porechop and porechop.get("abi_failed"):
        items.append(
            "Porechop_ABI could not infer the adapters from this sample's reads "
            "(usually because there are too few or they are too short), so "
            "Porechop's built-in list of known adapters was used instead.")
    if porechop and not porechop.get("skipped"):
        for key, what in (
            ("trimmed_start", "had adapters trimmed from their start"),
            ("trimmed_end", "had adapters trimmed from their end"),
        ):
            if key in porechop:
                n, total, bp = porechop[key]
                items.append(
                    f"{n:,} of {total:,} reads ({fmt_pct(n, total)}) {what} "
                    f"({bp:,} bases removed).")
        for key, verb in (
            ("discarded_middle", "were discarded"),
            ("split_middle", "were split into separate reads"),
        ):
            if key in porechop:
                n, total = porechop[key]
                items.append(
                    f"{n:,} of {total:,} reads ({fmt_pct(n, total)}) {verb} "
                    "because they contain an adapter in the middle (likely "
                    "chimeras).")
        if middle_mode == "none":
            items.append(
                "Middle adapters were not searched for (--no_split), so chimeric "
                "reads were kept as they are.")
    if chopper:
        kept, total = chopper
        items.append(
            f"chopper kept {kept:,} of {total:,} reads after adapter trimming "
            f"({fmt_pct(kept, total)}).")
    if not items:
        return
    h5("Read filtration", className="mt-4")
    with ul():
        for item in items:
            li(item)
    if porechop and porechop["adapters"]:
        p("Adapter sequences Porechop_ABI found and trimmed:")
        DataTable.from_pandas(
            pd.DataFrame(porechop["adapters"], columns=["Adapter", "Sequence"]),
            use_index=False)


def main(args):
    """Run the entry point."""
    logger = get_named_logger("Report")

    with open(args.samples) as fh:
        samples = json.load(fh)
    if isinstance(samples, dict):
        samples = [samples]
    aliases = [s["alias"] for s in samples]
    logger.info(f"Creating report for {len(aliases)} sample(s).")

    # load all results up front
    results = {}
    for alias in aliases:
        stages = {}
        for stage in STAGES:
            loaded = load_stage(args.nanoplot_dir, alias, stage)
            if loaded is not None:
                stages[stage] = loaded
        results[alias] = {
            "stages": stages,
            "porechop": parse_porechop_log(
                os.path.join(args.logs_dir, f"{alias}_porechop_abi.log")),
            "chopper": parse_chopper_log(
                os.path.join(args.logs_dir, f"{alias}_chopper.log")),
        }

    report = SNPcodeReport(
        "Nanopore read QC report", WORKFLOW_NAME,
        args.params, args.versions, args.wf_version, args.logo)

    with report.add_section("About this analysis", "About"):
        p(
            "Each sample's reads were merged into a single file and checked with ",
            a("NanoPlot", href="https://github.com/wdecoster/NanoPlot"), ".")
        if args.read_filtration:
            p(
                "Adapters were then inferred and trimmed from the read ends with ",
                a("Porechop_ABI", href="https://github.com/bonsai-team/Porechop_ABI"),
                ". Reads with an adapter in their middle (likely chimeras) were ",
                b(MIDDLE_MODES[args.middle_adapters]), ".")
            p(
                "Reads shorter than ", b(f"{args.min_read_length:,} bases"),
                *((", longer than ", b(f"{args.max_read_length:,} bases"))
                  if args.max_read_length else ()),
                " or with a mean quality below ", b(f"Q{args.min_read_qscore:g}"),
                " were then removed with ",
                a("chopper", href="https://github.com/wdecoster/chopper"), ".")
            if args.post_filter_qc:
                p("The filtered reads were checked with NanoPlot again.")
            else:
                p(
                    "The filtered reads were not checked with NanoPlot "
                    "(post-filtration QC was switched off).")
        else:
            p("Read filtration was switched off.")
        p(
            "Each sample's files are in the output folder under its name: ",
            code("<sample>_raw.fastq.gz"),
            ", NanoPlot's own reports in ", code("nanoplot_raw/"),
            *((" and ", code("nanoplot_filtered/")) if args.post_filter_qc else ()),
            *((", and the filtered reads in ", code("<sample>_filtered.fastq.gz"))
              if args.read_filtration else ()),
            ".")

    with report.add_section("Results summary", "Results summary"):
        p(
            "Read statistics from NanoPlot. Read N50 is the length such that half "
            "of all bases are in reads at least that long; Q is the mean Phred "
            "quality of a read.")
        for stage, heading in (
            ("raw", "Raw reads"), ("filtered", "Filtered reads")
        ):
            rows = [
                summary_row(alias, results[alias]["stages"][stage]["stats"])
                for alias in aliases if stage in results[alias]["stages"]]
            if not rows:
                continue
            h5(heading, className="mt-4")
            DataTable.from_pandas(pd.DataFrame(rows), use_index=False)

        if args.read_filtration:
            h5("Read filtration settings", className="mt-4")
            settings = pd.DataFrame([
                ("Adapter trimming", "Porechop_ABI, adapters inferred from the reads"),
                ("Reads with middle adapters",
                 MIDDLE_MODES[args.middle_adapters].capitalize()),
                ("Minimum read length", f"{args.min_read_length:,} bases"),
                ("Maximum read length",
                 f"{args.max_read_length:,} bases" if args.max_read_length
                 else "No limit"),
                ("Minimum mean read quality", f"Q{args.min_read_qscore:g}"),
            ], columns=["Setting", "Value"])
            DataTable.from_pandas(settings, use_index=False)

            h5("Read filtration summary", className="mt-4")
            middle_key, middle_column = {
                "split": ("split_middle", "Split (middle adapters)"),
                "discard": ("discarded_middle", "Discarded (middle adapters)"),
            }.get(args.middle_adapters, (None, None))
            rows = []
            for alias in aliases:
                res = results[alias]
                raw = res["stages"].get("raw", {}).get("stats", {})
                filt = res["stages"].get("filtered", {}).get("stats", {})
                raw_reads = as_number(raw.get("number_of_reads"))
                raw_bases = as_number(raw.get("number_of_bases"))
                kept = res["chopper"][0] if res["chopper"] else None
                filt_bases = as_number(filt.get("number_of_bases"))
                row = {"Sample": alias, "Raw reads": fmt_int(raw_reads)}
                if middle_key:
                    middle = (res["porechop"] or {}).get(middle_key)
                    row[middle_column] = fmt_int(middle[0]) if middle else "-"
                rows.append({
                    **row,
                    "Reads after filtration": fmt_int(kept),
                    "Reads kept": fmt_pct(kept, raw_reads),
                    "Raw bases": fmt_bases(raw_bases),
                    "Bases after filtration": fmt_bases(filt_bases),
                    "Bases kept": fmt_pct(filt_bases, raw_bases),
                })
            DataTable.from_pandas(pd.DataFrame(rows), use_index=False)
            if args.middle_adapters == "split":
                p(
                    "Splitting a chimeric read turns it into two or more reads, so "
                    "the number of reads after filtration can be higher than the "
                    "number of raw reads.", className="snp-note")
            if not args.post_filter_qc:
                p(
                    "Bases after filtration are only known when post-filtration "
                    "QC is switched on.", className="snp-note")

    with report.add_section("Read length and quality", "Plots"):
        p(
            "Distributions of read length, mean read quality and yield for one "
            "sample at a time.",
            " Each sample has sub-tabs for its raw reads (teal), its filtered "
            "reads (amber), and both overlaid for comparison."
            if args.read_filtration and args.post_filter_qc else "",
            " Click a legend entry to hide that series; drag or scroll to zoom. "
            "The read length plot initially shows reads up to the 99th "
            "percentile of length.")
        for alias, tab in sample_dropdown(aliases):
            stages = results[alias]["stages"]
            with tab:
                stage_data = {
                    stage: result["data"]
                    for stage, result in stages.items()
                    if result["data"] is not None}
                links = [
                    (STAGE_LABELS[stage], os.path.join(
                        alias, f"nanoplot_{stage}",
                        f"{alias}_{stage}_NanoPlot-report.html"))
                    for stage, result in stages.items() if result["has_report"]]
                with p():
                    for i, (label, href) in enumerate(links):
                        if i:
                            text(" | ")
                        a(f"NanoPlot report ({label.lower()} reads)", href=href)
                if "filtered" in stages:
                    # raw, filtered and both, each in its own sub-tab
                    no_filtered = (
                        "No reads passed filtration, so there is nothing to plot. "
                        "All reads were shorter than "
                        f"{args.min_read_length:,} bases, "
                        + (f"longer than {args.max_read_length:,} bases, "
                           if args.max_read_length else "")
                        + f"had a mean quality below Q{args.min_read_qscore:g}, "
                        "or were discarded by Porechop_ABI.")
                    subtabs = Tabs()
                    for title, wanted, empty in (
                        ("Raw reads", ("raw",), "This sample has no raw reads."),
                        ("Filtered reads", ("filtered",), no_filtered),
                        ("Raw vs filtered", ("raw", "filtered"), no_filtered),
                    ):
                        with subtabs.add_tab(title):
                            stage_plots(
                                {k: v for k, v in stage_data.items() if k in wanted},
                                empty, need=wanted)
                else:
                    stage_plots(stage_data, "This sample has no reads to plot.")
                filtration_details(
                    results[alias]["porechop"], results[alias]["chopper"],
                    args.middle_adapters)
                sample_files_note(alias)

    with report.add_section("NanoPlot statistics", "NanoPlot statistics"):
        p(
            "All statistics reported by NanoPlot. The longest and highest-quality "
            "reads are listed with their quality and length in brackets.")
        for alias, tab in sample_dropdown(aliases):
            with tab:
                if results[alias]["stages"]:
                    nanostats_table(results[alias]["stages"])
                else:
                    p("NanoPlot results are missing for this sample.")
                sample_files_note(alias)

    with report.add_section("Sample metadata", "Sample metadata"):
        rows = []
        for sample in samples:
            rows.append({
                "Sample": sample["alias"],
                "Barcode": sample.get("barcode") or "-",
                "Type": sample.get("type") or "-",
                "Run IDs": ", ".join(sample.get("run_ids") or []) or "-",
                "Basecall models": ", ".join(
                    sample.get("basecall_models") or []) or "-",
            })
        DataTable.from_pandas(pd.DataFrame(rows), use_index=False)

    if args.client_fields:
        with report.add_section("Workflow metadata", "Workflow metadata"):
            try:
                with open(args.client_fields) as fh:
                    client_fields = json.load(fh)
                df = pd.DataFrame.from_dict(
                    client_fields, orient="index", columns=["Value"])
                df.index.name = "Key"
                df["Value"] = df.Value.apply(
                    lambda x: ", ".join(str(i) for i in x)
                    if isinstance(x, list) else x)
                DataTable.from_pandas(df)
            except (json.decoder.JSONDecodeError, ValueError):
                p("ERROR: Client info is not correctly formatted")

    report.write(args.report)
    logger.info(f"Report written to {args.report}.")


def str2bool(value):
    """Parse a Groovy/Python boolean passed on the command line."""
    return str(value).lower() in ("true", "1", "yes")


def argparser():
    """Argument parser for entrypoint."""
    parser = wf_parser("report")
    parser.add_argument("report", help="Report output file")
    parser.add_argument(
        "--samples", required=True,
        help="JSON list of sample metadata, one entry per sample.")
    parser.add_argument(
        "--nanoplot_dir", required=True,
        help="Directory containing `<alias>__nanoplot_<stage>` NanoPlot outputs.")
    parser.add_argument(
        "--logs_dir", required=True,
        help="Directory containing Porechop_ABI and chopper logs.")
    parser.add_argument(
        "--versions", required=True,
        help="CSV file of software name,version lines.")
    parser.add_argument(
        "--params", required=True,
        help="A JSON file containing the workflow parameter key/values")
    parser.add_argument(
        "--logo", required=True, help="Logo image (SVG or PNG) for the report.")
    parser.add_argument(
        "--read_filtration", type=str2bool, default=False,
        help="Whether read filtration was run.")
    parser.add_argument(
        "--post_filter_qc", type=str2bool, default=False,
        help="Whether NanoPlot was run on the filtered reads.")
    parser.add_argument(
        "--middle_adapters", choices=sorted(MIDDLE_MODES), default="split",
        help="What Porechop_ABI did with reads with middle adapters.")
    parser.add_argument(
        "--min_read_length", type=int, default=0,
        help="Minimum read length used by chopper.")
    parser.add_argument(
        "--max_read_length", type=int, default=None,
        help="Maximum read length used by chopper, if any.")
    parser.add_argument(
        "--min_read_qscore", type=float, default=0,
        help="Minimum mean read quality used by chopper.")
    parser.add_argument(
        "--client_fields",
        help="A JSON file containing useful key/values for display")
    parser.add_argument(
        "--wf_version", default="unknown",
        help="version of the executed workflow")
    return parser
