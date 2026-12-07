Output files may be aggregated including information for all samples or provided per sample. Per-sample files will be prefixed with respective aliases and represented below as {{ alias }}.

| Title | File path | Description | Per sample or aggregated |
|-------|-----------|-------------|--------------------------|
| Workflow report | wf-npreadqc-report.html | SNPcode-branded QC report for all samples: results tables for raw and filtered reads, filtration summary, and per-sample plots and NanoPlot statistics chosen from a dropdown menu. | aggregated |
| Merged raw reads | {{ alias }}/{{ alias }}_raw.fastq.gz | All of the sample's input reads merged into one FASTQ file (BAM input is converted to FASTQ). | per-sample |
| NanoPlot report (raw reads) | {{ alias }}/nanoplot_raw/{{ alias }}_raw_NanoPlot-report.html | NanoPlot's own HTML report for the raw reads. | per-sample |
| NanoPlot statistics (raw reads) | {{ alias }}/nanoplot_raw/{{ alias }}_raw_NanoStats.txt | TSV of NanoPlot summary statistics for the raw reads. | per-sample |
| Per-read data (raw reads) | {{ alias }}/nanoplot_raw/{{ alias }}_raw_NanoPlot-data.tsv.gz | Length and mean quality of every raw read, as extracted by NanoPlot. | per-sample |
| Porechop_ABI log | {{ alias }}/{{ alias }}_porechop_abi.log | Porechop_ABI output, including the adapters it inferred and how many reads were trimmed or discarded. | per-sample |
| chopper log | {{ alias }}/{{ alias }}_chopper.log | Number of reads kept by chopper's length and quality filter. | per-sample |
| Filtered reads | {{ alias }}/{{ alias }}_filtered.fastq.gz | Reads after adapter trimming (Porechop_ABI) and length and quality filtering (chopper). Only written when read filtration is on. | per-sample |
| NanoPlot report (filtered reads) | {{ alias }}/nanoplot_filtered/{{ alias }}_filtered_NanoPlot-report.html | NanoPlot's own HTML report for the filtered reads. Only written when post-filtration QC is on. | per-sample |
| NanoPlot statistics (filtered reads) | {{ alias }}/nanoplot_filtered/{{ alias }}_filtered_NanoStats.txt | TSV of NanoPlot summary statistics for the filtered reads. | per-sample |
| Software versions | versions.txt | Versions of the main tools used. | aggregated |
| Workflow parameters | params.json | The parameters the workflow was run with. | aggregated |
