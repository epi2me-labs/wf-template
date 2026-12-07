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


