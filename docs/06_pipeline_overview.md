<!---High level numbered list of main steps of the workflow and hyperlink to any tools used. If multiple workflows/different modes perhaps have subheadings and numbered steps. Use nested numbering or bullets where required.--->
### 1. Merge each sample's reads.

The input is matched against the optional sample sheet, and all of each sample's files are merged into one with [fastcat](https://github.com/epi2me-labs/fastcat) (BAM files are first converted to FASTQ).
The result is published as `<sample>/<sample>_raw.fastq.gz`.
Folders named `unclassified`, `fastq_fail` or `bam_fail` are skipped unless `--analyse_unclassified` or `--analyse_fail` is set.

### 2. QC the raw reads.

[NanoPlot](https://github.com/wdecoster/NanoPlot) is run on each sample's merged reads.
It reports read count, yield, read length (mean, median, N50, longest reads) and read quality, and makes interactive plots.
Running NanoPlot on the merged file gives the same statistics as running it on all of the sample's input files together.

### 3. Trim adapters and filter reads (`--read_filtration`, on by default).

[Porechop_ABI](https://github.com/bonsai-team/Porechop_ABI) infers the adapter sequences from each sample's reads (`--ab_initio`) and trims adapters from the read ends.
Reads with an adapter in their middle, which are likely chimeras, are split at the adapter into separate reads by default.
Use `--discard_middle` to discard such reads instead, or `--no_split` to keep them as they are; the two options cannot be combined.
If a sample has too few or too short reads for the adapters to be inferred, Porechop's built-in list of known adapters is used instead, and the report says so.
[chopper](https://github.com/wdecoster/chopper) then removes reads shorter than `--min_read_length` (default 200 bases), longer than `--max_read_length` (default: no limit) or with a mean quality below `--min_read_qscore` (default Q10).
The result is published as `<sample>/<sample>_filtered.fastq.gz`.

### 4. QC the filtered reads (`--post_filter_qc`, on by default).

NanoPlot is run again on the filtered reads, so that each sample can be compared before and after filtration.

### 5. Create the report.

A single SNPcode-branded HTML report, `wf-npreadqc-report.html`, summarises all samples.
It summarises all samples in two results tables built from the NanoPlot statistics, one for the raw reads and one for the filtered reads, followed by the filtration settings used and a read filtration summary.
Read length, read quality and yield plots comparing raw and filtered reads, the adapters Porechop_ABI found, and every NanoPlot statistic are shown for one sample at a time, chosen from a dropdown menu.
When filtration and post-filtration QC are on, each sample's plots have three sub-tabs: raw reads, filtered reads, and both overlaid for comparison.
The report ends with the software versions and parameters used.
Each sample's own files stay in its folder in the output directory for detailed review.
