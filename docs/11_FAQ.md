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
