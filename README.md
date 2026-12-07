# Nanopore read QC

Quality control of Oxford Nanopore reads with NanoPlot, optional adapter trimming with Porechop_ABI and length/quality filtering with chopper, summarised in a SNPcode-branded HTML report.



## Introduction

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




## Compute requirements

Recommended requirements:

+ CPUs = 8
+ Memory = 16GB

Minimum requirements:

+ CPUs = 4
+ Memory = 8GB

Approximate run time: About 5-30 minutes per sample, depending on read count; Porechop_ABI takes most of the time.

ARM processor support: False




## Install and run


These are instructions to install and run the workflow on command line.
You can also access the workflow via the
[EPI2ME Desktop application](https://epi2me.nanoporetech.com/downloads/).

The workflow uses [Nextflow](https://www.nextflow.io/) to manage
compute and software resources,
therefore Nextflow will need to be
installed before attempting to run the workflow.

The workflow can currently be run using either
[Docker](https://docs.docker.com/get-started/)
or [Singularity](https://docs.sylabs.io/guides/3.0/user-guide/index.html)
to provide isolation of the required software.
Both methods are automated out-of-the-box provided
either Docker or Singularity is installed.
This is controlled by the
[`-profile`](https://www.nextflow.io/docs/latest/config.html#config-profiles)
parameter as exemplified below.

It is not required to clone or download the git repository
in order to run the workflow.
More information on running EPI2ME workflows can
be found in the
[documentation](https://epi2me.nanoporetech.com/epi2me-docs/wfquickstart/).

The following command can be used to obtain the workflow.
This will pull the repository in to the assets folder of
Nextflow and provide a list of all parameters
available for the workflow as well as an example command:

```
nextflow run snpcode/wf-npreadqc --help
```
To update a workflow to the latest version on the command line use
the following command:
```
nextflow pull snpcode/wf-npreadqc
```




## Input example

<!---Example of input folder structure, delete and edit as appropriate per workflow.--->
This workflow accepts either FASTQ or BAM files as input.
BAM input is converted to FASTQ, keeping both aligned and unaligned reads.
Whatever the layout, each sample's files are merged into one file named after the sample, `<sample>_raw.fastq.gz`, which is QC'd and filtered.


### Single file

A single FASTQ or BAM file can be provided to ingress and will be analysed by the workflow.
A sample name can optionally be supplied with the `sample` option, otherwise the file name before any file extensions will be used.

### Single folder containing files

A single folder containing FASTQ or BAM files can be provided to ingress.
The workflow will merge these files together and analyse them as one sample.

A sample name can optionally be supplied with the `sample` option, otherwise the folder name will be used.

```
─── input_folder
    ├── reads0.fastq
    └── reads1.fastq
```

### Multiple folders containing files

A folder containing one level of sub-folders which in turn contain FASTQ or BAM files.
The anticipated use case here is for demultiplexed barcodes.

```
─── input_folder
    ├── barcode01
    │   ├── reads0.fastq
    │   └── reads1.fastq
    ├── barcode02
    │   ├── reads0.fastq
    │   ├── reads1.fastq
    │   └── reads2.fastq
    ├── barcode03
    │   └── reads0.fastq
    └── unclassified
        └── reads0.fastq
```

The names of the folders will be used as the names of each multiplexed sample.
The workflow will merge all files found inside each of the sub-folders into distinct samples for analysis.
The folders may have any name, however folders named `unclassified` will be ignored by ingress unless the `analyse_unclassified` option is switched on.


### Multiple folders containing MinKNOW sample folders with BAM files

A folder containing more than one level of folders.
The anticipated use case here is for analysing a MinKNOW experiment folder where the output format is BAM files.
FASTQ files are not supported in this layout at this time: for FASTQ data, give the run's `fastq_pass` folder instead, which has the barcode-folder layout above.

```
─── input_folder
    ├── sample01
    │   ├── YYYYMMDD_HHMM_0A_FLO00000_00000000
    │   │   ├── bam_pass
    │   │   │   ├── reads0.bam
    │   │   │   └── reads1.bam
    │   │   └── bam_fail
    │   │       └── reads0.bam
    │   ├── YYYYMMDD_HHMM_0B_FLO11111_11111111
    │   │   ├── bam_pass
    │   │   │   └── reads0.bam
    │   │   └── bam_fail
    └── sample02
        └── YYYYMMDD_HHMM_0C_FLO22222_22222222
            ├── bam_pass
            │   └── reads0.bam
            └── bam_fail
                └── reads0.bam
```

The names of the first-level sub-folders will be used as the names of each multiplexed sample.
Files must appear at the same level in the file tree.
The workflow will recursively merge all files found inside each of the first-level sub-folders into distinct samples for analysis.

All the files in the example above have a depth of four; and so will be analysed by the workflow.
It would be an error to place files in other levels, for example below `bad_sample01` has files at a depth of four and `bad_sample02` has files at a depth of two:

```
─── bad_input_folder
    ├── bad_sample01
    │   └── YYYYMMDD_HHMM_0A_FLO00000_00000000
    │       └── bam_pass
    │           ├── reads0.bam
    │           └── reads1.bam
    └── bad_sample02
        └── reads0.bam
```

To ensure the workflow will analyse the intended samples you must indicate to the workflow the samples to analyse in one of three ways:
* `sample_sheet`: A sample sheet describing samples in the input folder to be processed. The folder names must match the barcodes or sample aliases as specified in the sample sheet.
* `sample`: A single sample name that matches one of the sample folders in the input folder.
* Both `sample_sheet` and `sample`: This will consume all metadata from the sample sheet but limit analysis to the single named sample.

Additionally, the following rules apply when ingress is searching for files to be analysed by the workflow:
* Sub-folders beyond the first-level named `pod5_fail`, `fastq_fail` and `bam_fail` will be ignored by ingress unless the  `analyse_fail` option is switched on.
* Sub-folders beyond the first-level named `unclassified` will be ignored by ingress unless the `analyse_unclassified` option is switched on. It is not possible to name a sample `unclassified` using the sample sheet.
* It is an error to provide folders matching both the barcode and alias for a sample's row in the sample sheet.
* Is is an error to provide a sample sheet where a sample alias begins with the word "barcode".





## Pipeline overview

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




## Input parameters

### Input Options

| Nextflow parameter name  | Type | Description | Help | Default |
|--------------------------|------|-------------|------|---------|
| fastq | string | FASTQ files to use in the analysis. | This accepts one of three cases: (i) the path to a single FASTQ file; (ii) the path to a folder containing FASTQ files; (iii) the path to a folder containing one level of sub-folders which in turn contain FASTQ files. In the first and second case, a sample name can be supplied with `--sample`. In the third case, the data is assumed to be multiplexed with the names of the sub-folders as barcodes, and a sample sheet can be provided with `--sample_sheet`. For a MinKNOW run folder, give the path to its `fastq_pass` folder. |  |
| bam | string | BAM or unaligned BAM (uBAM) files to use in the analysis. | This accepts one of four cases: (i) the path to a single BAM file; (ii) the path to a folder containing BAM files; (iii) the path to a folder containing one level of sub-folders which in turn contain BAM files; (iv) the path to a MinKNOW experiment folder containing sub-folders for each sequenced sample. In the first and second case, a sample name can be supplied with `--sample`. In the third case, the data is assumed to be multiplexed with the names of the sub-folders as barcodes, and a sample sheet can be provided with `--sample_sheet`. In the fourth case, the data is assumed to be multiplexed with the names of the sub-folders as samples, and a sample sheet and/or sample name must be provided to indicate which samples to analyse. BAM input is converted to FASTQ for QC and filtration; aligned and unaligned reads are both kept. |  |
| analyse_unclassified | boolean | Analyse unclassified reads from input folder. By default the workflow will not process reads in the unclassified folder. | If selected and if the input is a multiplex folder the workflow will also process the unclassified folder. | False |
| analyse_fail | boolean | Analyse failed reads from input folder. By default the workflow will not process reads in a pod5_fail, bam_fail or fastq_fail sub-folders. | If selected and if the input is a multiplex folder the workflow will also process pod5_fail, bam_fail and fastq_fail folders. | False |


### Sample Options

| Nextflow parameter name  | Type | Description | Help | Default |
|--------------------------|------|-------------|------|---------|
| sample_sheet | string | A CSV file used to map barcodes to sample aliases. The sample sheet can be provided when the input data is a folder containing sub-folders with FASTQ files. | The sample sheet is a CSV file with, minimally, columns named `barcode` and `alias`. Extra columns are allowed. A `type` column is required for certain workflows and should have the following values; `test_sample`, `positive_control`, `negative_control`, `no_template_control`. An optional `analysis_group` column is used by some workflows to combine the results of multiple samples. If the `analysis_group` column is present, it needs to contain a value for each sample. |  |
| sample | string | A single sample name for singleplexed data. For multiplex data, this will limit analysis to the single named sample. |  |  |


### QC and Filtration Options

| Nextflow parameter name  | Type | Description | Help | Default |
|--------------------------|------|-------------|------|---------|
| read_filtration | boolean | Trim adapters with Porechop_ABI and filter reads by length and quality with chopper. | Porechop_ABI infers the adapter sequences from the reads themselves and trims them from read ends; reads with an adapter in their middle (likely chimeras) are split at the adapter unless `discard_middle` or `no_split` is set. chopper then removes reads shorter than `min_read_length`, longer than `max_read_length` or with a mean quality below `min_read_qscore`. The filtered reads are written to `<sample>/<sample>_filtered.fastq.gz`. | True |
| discard_middle | boolean | Discard reads with an adapter in their middle instead of splitting them. | By default Porechop_ABI splits a read with an adapter in its middle (usually a chimera of two molecules) into separate reads. With this option such reads are discarded instead. Cannot be combined with `no_split`. | False |
| no_split | boolean | Only trim adapters from read ends; do not split or discard reads with middle adapters. | Skips Porechop_ABI's search for adapters in the middle of reads, so chimeric reads are kept as they are. Cannot be combined with `discard_middle`. | False |
| min_read_length | integer | Reads shorter than this many bases are removed during read filtration. |  | 200 |
| max_read_length | integer | Reads longer than this many bases are removed during read filtration. By default there is no maximum. |  |  |
| min_read_qscore | number | Reads with a mean quality (Phred score) below this are removed during read filtration. Default Q10. | Use 0 to keep reads of any quality. Q10 suits recent R10.4.1 data; older chemistries may need a lower cut-off. | 10 |
| post_filter_qc | boolean | Run NanoPlot again on the filtered reads. | Has no effect unless `read_filtration` is switched on. The report then compares each sample's reads before and after filtration. | True |


### Output Options

| Nextflow parameter name  | Type | Description | Help | Default |
|--------------------------|------|-------------|------|---------|
| out_dir | string | Directory for output of all workflow results. |  | output |


### Advanced Options

| Nextflow parameter name  | Type | Description | Help | Default |
|--------------------------|------|-------------|------|---------|
| threads | integer | Number of CPU threads for each NanoPlot, Porechop_ABI and chopper task. | Several samples are processed at the same time, so the total CPU use can be a multiple of this. | 4 |






## Outputs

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




## Related protocols

<!---Hyperlinks to any related protocols that are directly related to this workflow, check the community for any such protocols.--->

This workflow is designed to take input sequences that have been produced from [Oxford Nanopore Technologies](https://nanoporetech.com/) devices.

Find related protocols in the [Nanopore community](https://community.nanoporetech.com/docs/).

### Citations

If you use this workflow, please cite the tools it runs:

+ [NanoPlot](https://github.com/wdecoster/NanoPlot) and [chopper](https://github.com/wdecoster/chopper): De Coster W, Rademakers R. NanoPack2: population-scale evaluation of long-read sequencing data. Bioinformatics. 2023;39(5):btad311.
+ [Porechop_ABI](https://github.com/bonsai-team/Porechop_ABI): Bonenfant Q, Noé L, Touzet H. Porechop_ABI: discovering unknown adapters in Oxford Nanopore Technology sequencing reads for downstream trimming. Bioinformatics Advances. 2023;3(1):vbac085.




## Troubleshooting

<!---Any additional tips.--->
+ If the workflow fails please run it with the test data set (`test_data/reads.fastq.gz`) to ensure the workflow itself is working. This will help determine if the issue is related to the environment, input parameters or a bug.
+ On Windows, run the workflow from a folder inside the WSL file system (for example `~/wf-npreadqc`), not from `/mnt/c/...`. Windows checkouts can convert the scripts' line endings, which breaks them inside the Linux containers, and file access across the WSL boundary is slow.
+ If Porechop_ABI is killed for running out of memory, give Docker more memory or analyse fewer samples at once (for example with `-process.maxForks 1`).
+ See how to interpret some common nextflow exit codes [here](https://epi2me.nanoporetech.com/epi2me-docs/help/troubleshooting/).




## FAQs

<!---Frequently asked questions, pose any known limitations as FAQs.--->

If your question is not answered here, please report any issues or suggestions on the [github issues](https://github.com/snpcode/wf-npreadqc/issues) page.

+ *Can I provide both `--fastq` and `--bam`?* No. Exactly one of the two must be given.
+ *Can I give a whole MinKNOW run folder with FASTQ files?* Not directly. Give the run's `fastq_pass` folder, which has one sub-folder per barcode. MinKNOW run folders with BAM files can be given directly, together with a sample sheet or `--sample`.
+ *Why were some of my folders not analysed?* Folders named `unclassified` are skipped unless `--analyse_unclassified` is set, and `fastq_fail`, `bam_fail` and `pod5_fail` folders are skipped unless `--analyse_fail` is set. With a sample sheet, only folders that match a barcode or alias in the sheet are analysed.
+ *Why do the filtered reads have fewer bases than the raw reads, even when almost all reads are kept?* Porechop_ABI trims the adapter sequences from the ends of the reads, which shortens every read that has an adapter.
+ *Why does the report say Porechop_ABI could not infer the adapters?* Adapter inference needs a reasonable number of reads. For samples with very few or very short reads, such as a barcode that collected only stray reads, the workflow trims the adapters from Porechop's built-in list instead.
+ *Why are there more filtered reads than raw reads?* By default Porechop_ABI splits a chimeric read (one with an adapter in its middle) into two or more reads. Use `--discard_middle` to discard such reads instead.
+ *Do the NanoPlot reports need internet access?* NanoPlot's own HTML reports load their plotting library from the internet. The workflow report, `wf-npreadqc-report.html`, works offline.
+ *Does the workflow send any data?* No, unless you set `--disable_ping false`, in which case anonymous usage information is sent to Oxford Nanopore's EPI2ME service.




## Related blog posts

+ [Importing third-party workflows into EPI2ME](https://epi2me.nanoporetech.com/nexflow-for-epi2melabs/)

See the [SNPcode website](https://www.snpcode.co.in/) for more about SNPcode's genomics services.




