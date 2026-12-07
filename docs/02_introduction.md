<!---This section of documentation typically contains a list of things the workflow can perform also any other intro.--->

wf-npreadqc is a Nextflow workflow from [SNPcode](https://www.snpcode.co.in/) for checking the quality of Oxford Nanopore sequencing reads before downstream analysis.

![wf-npreadqc metro map: inputs are merged per sample and QC'd with NanoPlot; optionally trimmed with Porechop_ABI, filtered with chopper and QC'd again; all results feed one HTML report](docs/images/wf-npreadqc_metro_map.svg)

The blue line always runs. The solid amber line runs when `--read_filtration` is true (the default), and the dashed amber line runs when `--post_filter_qc` is also true (the default).

For every sample, the workflow can:

+ Merge all of the sample's FASTQ or BAM files into a single file, `<sample>_raw.fastq.gz`.
+ Report read count, yield, read length (mean, median, N50) and read quality with [NanoPlot](https://github.com/wdecoster/NanoPlot).
+ Trim adapters with [Porechop_ABI](https://github.com/bonsai-team/Porechop_ABI), which infers the adapter sequences from the reads, and split chimeric reads at adapters found in their middle (or discard them, or leave them unsplit).
+ Remove reads outside a length range (default 200 bases, no maximum) or below a quality score (default Q10) with [chopper](https://github.com/wdecoster/chopper), writing `<sample>_filtered.fastq.gz`.
+ Run NanoPlot again on the filtered reads, so that each sample's reads can be compared before and after filtration.
+ Summarise all samples in one HTML report.

The workflow is built on the [EPI2ME workflow template](https://github.com/epi2me-labs/wf-template) from Oxford Nanopore Technologies, and reuses its input handling and report components.
