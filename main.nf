#!/usr/bin/env nextflow

// wf-npreadqc: Nanopore read QC
//
// For every sample found by ingress (a single FASTQ/BAM file, a folder of files,
// or a folder of barcode/sample sub-folders):
//   1. the sample's reads are merged into one file, <alias>_raw.fastq.gz, and
//      QC'd with NanoPlot;
//   2. if --read_filtration is set, adapters are trimmed with Porechop_ABI and
//      reads are filtered by length and mean quality with chopper, giving
//      <alias>_filtered.fastq.gz;
//   3. if --post_filter_qc is also set, the filtered reads are QC'd with NanoPlot;
//   4. one HTML report summarises all samples and stages.
//
// The named `pipeline` workflow holds the analysis and can be imported by other
// workflows; the anonymous workflow at the end is the command-line entry point.

import groovy.json.JsonBuilder
nextflow.enable.dsl = 2

include { fastq_ingress; xam_ingress } from './lib/ingress'
include {
    getParams;
} from './lib/common'


OPTIONAL_FILE = file("$projectDir/data/OPTIONAL_FILE")
LOGO = file("$projectDir/data/snpcode_logo.svg")


// Software versions, one process per container. Each writes `name,version` lines.
process getVersions {
    label "wfnpreadqc"
    cpus 1
    memory "1 GB"
    output:
        path "versions_common.txt"
    script:
    """
    python -c "import pysam; print(f'pysam,{pysam.__version__}')" >> versions_common.txt
    fastcat --version | sed 's/^/fastcat,/' >> versions_common.txt
    """
}

process getVersionsNanoplot {
    label "nanoplot"
    cpus 1
    memory "1 GB"
    output:
        path "versions_nanoplot.txt"
    script:
    """
    echo "NanoPlot,\$(NanoPlot --version | awk '{print \$NF}')" > versions_nanoplot.txt
    """
}

process getVersionsFiltration {
    label "porechop_abi"
    cpus 1
    memory "1 GB"
    output:
        path "versions_porechop_abi.txt"
    script:
    """
    echo "Porechop_ABI,\$(porechop_abi --version 2>&1 | tail -n 1 | awk '{print \$NF}')" \
        > versions_porechop_abi.txt
    """
}

process getVersionsChopper {
    label "chopper"
    cpus 1
    memory "1 GB"
    output:
        path "versions_chopper.txt"
    script:
    """
    echo "chopper,\$(chopper --version 2>&1 | awk '{print \$NF}')" > versions_chopper.txt
    """
}


// Name each sample's merged reads `<alias>_raw.fastq.gz` and publish them.
// Ingress has already merged all of the sample's files into one; the new name is a
// symlink, which publishDir resolves when copying.
process prepareRawReads {
    label "wfnpreadqc"
    cpus 1
    memory "1 GB"
    publishDir "${params.out_dir}/${meta.alias}", mode: 'copy'
    input:
        tuple val(meta), path("input/*")
    output:
        tuple val(meta), path("${meta.alias}_raw.fastq.gz")
    script:
    String out = "${meta.alias}_raw.fastq.gz"
    """
    files=(input/*)
    if [ "\${#files[@]}" -eq 1 ]; then
        ln -s "\$(readlink -f "\${files[0]}")" "${out}"
    else
        cat "\${files[@]}" > "${out}"
    fi
    """
}


// NanoPlot QC of one sample at one stage (`raw` or `filtered`). The output
// directory is published as `<alias>/nanoplot_<stage>`. `--raw` keeps the per-read
// lengths and qualities for the workflow report; `--no_static` skips PNG export,
// which would try to download a Chrome browser at run time.
process nanoplot {
    label "nanoplot"
    cpus params.threads
    memory { 4.GB * task.attempt }
    maxRetries 2
    errorStrategy { task.exitStatus in [137, 140] ? 'retry' : 'finish' }
    publishDir "${params.out_dir}/${meta.alias}", mode: 'copy', saveAs: { "nanoplot_${stage}" }
    input:
        tuple val(meta), path(reads), val(stage)
    output:
        tuple val(meta), val(stage), path("${meta.alias}__nanoplot_${stage}")
    script:
    String outdir = "${meta.alias}__nanoplot_${stage}"
    String prefix = "${meta.alias}_${stage}_"
    """
    # matplotlib and plotly need a writable home when the container runs as the host user
    export HOME="\$PWD" MPLCONFIGDIR="\$PWD/.mpl"
    mkdir -p "${outdir}"
    # raw reads are gzipped, filtered reads from chopper are not; the container's
    # zcat -f gives no output for an uncompressed file, so check each kind directly
    if [[ "${reads}" == *.gz ]]; then
        n_bytes=\$( (zcat "${reads}" 2>/dev/null || true) | head -c 1 | wc -c)
    else
        n_bytes=\$(head -c 1 "${reads}" | wc -c)
    fi
    if [ "\$n_bytes" -eq 0 ]; then
        echo "No reads for ${meta.alias} (${stage}); skipping NanoPlot."
        printf 'Metrics\\tdataset\\nnumber_of_reads\\t0\\nnumber_of_bases\\t0\\n' \
            > "${outdir}/${prefix}NanoStats.txt"
        exit 0
    fi
    NanoPlot \
        --fastq "${reads}" \
        --threads ${task.cpus} \
        --outdir "${outdir}" \
        --prefix "${prefix}" \
        --title "${meta.alias} (${stage} reads)" \
        --tsv_stats \
        --raw \
        --N50 \
        --no_static
    """
}


// Adapter trimming with Porechop_ABI, which infers the adapter sequences from the
// reads themselves (-abi). Reads with adapters in their middle (likely chimeras)
// are split at the adapter (default), discarded (--discard_middle) or left alone
// (--no_split). If inference fails (too few or too short reads), Porechop's
// built-in adapter list is used instead. The trimmed reads are written uncompressed:
// they only feed chopper, and Porechop_ABI would otherwise compress them with
// single-threaded gzip in a separate pass (its container has no pigz).
process porechop {
    label "porechop_abi"
    cpus params.threads
    memory { 8.GB * task.attempt }
    maxRetries 2
    errorStrategy { task.exitStatus in [137, 140] ? 'retry' : 'finish' }
    publishDir "${params.out_dir}/${meta.alias}", mode: 'copy', pattern: "*.log"
    input:
        tuple val(meta), path(reads)
    output:
        tuple val(meta), path("${meta.alias}_trimmed.fastq"), emit: reads
        tuple val(meta), path("${meta.alias}_porechop_abi.log"), emit: log
    script:
    String out = "${meta.alias}_trimmed.fastq"
    String log = "${meta.alias}_porechop_abi.log"
    String middle_arg = params.no_split ? "--no_split" \
        : (params.discard_middle ? "--discard_middle" : "")
    """
    n_bytes=\$( (zcat -f "${reads}" 2>/dev/null || true) | head -c 1 | wc -c)
    if [ "\$n_bytes" -eq 0 ]; then
        echo "No reads for ${meta.alias}; skipping Porechop_ABI." > "${log}"
        : > "${out}"
        exit 0
    fi
    common_args=(--input "${reads}" --output "${out}" --format fastq \
        --threads ${task.cpus} ${middle_arg})
    if ! porechop_abi --ab_initio --temp_dir "\$PWD/porechop_tmp" "\${common_args[@]}" \
        > "${log}" 2>&1
    then
        # adapter inference fails when a sample has too few or too short reads;
        # fall back to Porechop's built-in list of known adapters
        echo "WARNING: ab initio adapter inference failed; trimming with the built-in adapter list instead." \
            | tee -a "${log}"
        porechop_abi "\${common_args[@]}" >> "${log}" 2>&1
    fi
    rm -rf porechop_tmp
    """
}


// Length and quality filtering with chopper. chopper reports how many reads it
// kept on stderr; that line is saved in the log and shown in the report. chopper
// can only write to stdout and its container has no pigz, so the reads are written
// uncompressed and `compressFiltered` makes the published `.fastq.gz`.
process chopper {
    label "chopper"
    cpus params.threads
    memory "2 GB"
    publishDir "${params.out_dir}/${meta.alias}", mode: 'copy', pattern: "*.log"
    input:
        tuple val(meta), path(reads)
    output:
        tuple val(meta), path("${meta.alias}_filtered.fastq"), emit: reads
        tuple val(meta), path("${meta.alias}_chopper.log"), emit: log
    script:
    String max_arg = params.max_read_length ? "--maxlength ${params.max_read_length}" : ""
    """
    chopper \
        --input "${reads}" \
        --quality ${params.min_read_qscore} \
        --minlength ${params.min_read_length} \
        ${max_arg} \
        --threads ${task.cpus} \
        2> "${meta.alias}_chopper.log" \
        > "${meta.alias}_filtered.fastq"
    """
}


// Compress and publish the filtered reads with multi-threaded pigz.
process compressFiltered {
    label "wf_common"
    cpus params.threads
    memory "1 GB"
    publishDir "${params.out_dir}/${meta.alias}", mode: 'copy'
    input:
        tuple val(meta), path(reads)
    output:
        tuple val(meta), path("${meta.alias}_filtered.fastq.gz")
    script:
    """
    pigz -p ${task.cpus} -c "${reads}" > "${meta.alias}_filtered.fastq.gz"
    """
}


// One HTML report for all samples, plus the combined software versions.
process makeReport {
    label "wf_common"
    cpus 1
    memory { 4.GB * task.attempt }
    maxRetries 2
    errorStrategy { task.exitStatus in [137, 140] ? 'retry' : 'finish' }
    publishDir "${params.out_dir}", mode: 'copy'
    input:
        val samples
        path "nanoplot/*"
        path "logs/*"
        path "versions/*"
        path "params.json"
        path logo
        path client_fields
        val wf_version
    output:
        path "wf-npreadqc-report.html"
        path "versions.txt"
    script:
        String samples_json = new JsonBuilder(samples).toPrettyString().replaceAll("'", "'\\\\''")
        String client_fields_args = client_fields.name == OPTIONAL_FILE.name ? "" : "--client_fields $client_fields"
        String middle_mode = params.no_split ? "none" : (params.discard_middle ? "discard" : "split")
        String max_arg = params.max_read_length ? "--max_read_length ${params.max_read_length}" : ""
    """
    echo '${samples_json}' > samples.json
    cat versions/* > versions.txt
    workflow-glue report wf-npreadqc-report.html \
        --samples samples.json \
        --nanoplot_dir nanoplot \
        --logs_dir logs \
        --versions versions.txt \
        --params params.json \
        --logo ${logo} \
        --read_filtration ${params.read_filtration} \
        --post_filter_qc ${params.read_filtration && params.post_filter_qc} \
        --middle_adapters ${middle_mode} \
        --min_read_length ${params.min_read_length} \
        ${max_arg} \
        --min_read_qscore ${params.min_read_qscore} \
        --wf_version ${wf_version} \
        ${client_fields_args}
    """
}


// workflow module
workflow pipeline {
    take:
        // channel of `[meta, reads, stats]` from ingress
        reads
    main:
        // sample sheet entries without any reads cannot be analysed
        reads = reads.branch { meta, fastq, stats ->
            with_reads: fastq
            no_reads: true
        }
        reads.no_reads.subscribe { meta, fastq, stats ->
            log.warn "No reads found for sample '${meta.alias}'; it is left out of the analysis."
        }

        raw = prepareRawReads(reads.with_reads.map { meta, fastq, stats -> [meta, fastq] })

        to_qc = raw.map { meta, fastq -> [meta, fastq, "raw"] }
        filtration_logs = Channel.empty()
        versions = getVersions().mix(getVersionsNanoplot())

        if (params.read_filtration) {
            porechop(raw)
            chopper(porechop.out.reads)
            compressFiltered(chopper.out.reads)
            filtration_logs = porechop.out.log.mix(chopper.out.log)
                .map { meta, log_file -> log_file }
            versions = versions.mix(getVersionsFiltration(), getVersionsChopper())
            if (params.post_filter_qc) {
                to_qc = to_qc.mix(
                    chopper.out.reads.map { meta, fastq -> [meta, fastq, "filtered"] })
            }
        }

        qc = nanoplot(to_qc)

        // sample records for the report, sorted by alias
        samples = raw
            .map { meta, fastq -> meta.findAll { k, v -> k != "group_key" } }
            .toSortedList { a, b -> a.alias <=> b.alias }

        client_fields = params.client_fields && file(params.client_fields).exists() \
            ? file(params.client_fields) : OPTIONAL_FILE

        report = makeReport(
            samples,
            qc.map { meta, stage, dir -> dir }.collect(),
            filtration_logs.collect().ifEmpty([OPTIONAL_FILE]),
            versions.collect(),
            getParams(),
            LOGO,
            client_fields,
            workflow.manifest.version
        )
    emit:
        raw_reads = raw
        nanoplot = qc
        report = report[0]
        // TODO: use something more useful as telemetry
        telemetry = samples
}


// entrypoint workflow
WorkflowMain.initialise(workflow, params, log)
workflow {

    Pinguscript.ping_start(nextflow, workflow, params)

    if (params.discard_middle && params.no_split) {
        error "`--discard_middle` and `--no_split` cannot be used together: " +
            "`--no_split` skips the search for middle adapters, so there is nothing to discard."
    }
    if (params.max_read_length && params.max_read_length < params.min_read_length) {
        error "`--max_read_length` (${params.max_read_length}) must not be smaller than " +
            "`--min_read_length` (${params.min_read_length})."
    }

    def samples
    if (params.fastq) {
        samples = fastq_ingress([
            "input": params.fastq,
            "sample": params.sample,
            "sample_sheet": params.sample_sheet,
            "analyse_unclassified": params.analyse_unclassified,
            "analyse_fail": params.analyse_fail,
            "stats": params.wf.fastcat_stats,
            "fastcat_extra_args": "",
            "required_sample_types": [],
            "fastq_chunk": null,
            "per_read_stats": params.wf.per_read_stats,
            "allow_multiple_basecall_models": params.wf.allow_multiple_basecall_models,
        ])
    } else {
        // if we didn't get a `--fastq`, there must have been a `--bam` (as is codified
        // by the schema); BAM is converted to FASTQ for QC and filtering
        samples = xam_ingress([
            "input": params.bam,
            "sample": params.sample,
            "sample_sheet": params.sample_sheet,
            "analyse_unclassified": params.analyse_unclassified,
            "analyse_fail": params.analyse_fail,
            "keep_unaligned": params.wf.keep_unaligned,
            "stats": params.wf.bamstats,
            "return_fastq": params.wf.return_fastq,
            "fastq_chunk": null,
            "per_read_stats": params.wf.per_read_stats,
            "allow_multiple_basecall_models": params.wf.allow_multiple_basecall_models,
        ])
    }

    pipeline(samples)
}

workflow.onComplete {
    Pinguscript.ping_complete(nextflow, workflow, params)
}
workflow.onError {
    Pinguscript.ping_error(nextflow, workflow, params)
}
