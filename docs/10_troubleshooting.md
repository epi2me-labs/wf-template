<!---Any additional tips.--->
+ If the workflow fails please run it with the test data set (`test_data/reads.fastq.gz`) to ensure the workflow itself is working. This will help determine if the issue is related to the environment, input parameters or a bug.
+ On Windows, run the workflow from a folder inside the WSL file system (for example `~/wf-npreadqc`), not from `/mnt/c/...`. Windows checkouts can convert the scripts' line endings, which breaks them inside the Linux containers, and file access across the WSL boundary is slow.
+ If Porechop_ABI is killed for running out of memory, give Docker more memory or analyse fewer samples at once (for example with `-process.maxForks 1`).
+ See how to interpret some common nextflow exit codes [here](https://epi2me.nanoporetech.com/epi2me-docs/help/troubleshooting/).
