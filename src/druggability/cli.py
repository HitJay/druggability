"""
bbbkit CLI — 快速检索、下载、解析、NER、druggability 评估

用法:
    bbbkit search <query> [--source openalex] [--limit 20]
    bbbkit download <doi> [--out-dir data/raw]
    bbbkit parse <pdf-path> [--method pymupdf]
    bbbkit ner <text> [--concept Gene,Disease,Chemical]
    bbbkit assess <target> [--gene-symbol]
    bbbkit batch --targets EGFR,BRAF,KRAS
    bbbkit image2smiles <image-or-dir> [<image-or-dir> ...] [--csv out.csv] [--sdf out.sdf]

环境变量:
    OPENALEX_EMAIL, NCBI_EMAIL, NCBI_API_KEY 等
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import sys
from pathlib import Path


def _setup_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bbbkit",
        description="学术文献检索 + 解析 + 可药性评估工具包",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ── search ──────────────────────────────────────────────────────
    p_search = sub.add_parser("search", help="跨数据源检索论文")
    p_search.add_argument("query", help="检索关键词")
    p_search.add_argument(
        "--source", "-s",
        default="openalex",
        choices=["openalex", "pubmed", "arxiv", "crossref", "semanticscholar"],
        help="数据源（默认 openalex）",
    )
    p_search.add_argument("--limit", "-l", type=int, default=20, help="最大返回数")
    p_search.add_argument("--json", action="store_true", help="输出 JSON 格式")

    # ── download ────────────────────────────────────────────────────
    p_dl = sub.add_parser("download", help="下载 PDF（支持 DOI / URL）")
    p_dl.add_argument("doi_or_url", help="DOI 或 PDF 直链")
    p_dl.add_argument("--out-dir", "-o", default="data/raw", help="保存目录")

    # ── parse ───────────────────────────────────────────────────────
    p_parse = sub.add_parser("parse", help="提取 PDF 文本")
    p_parse.add_argument("pdf_path", help="PDF 文件路径")
    p_parse.add_argument(
        "--method", "-m",
        default="pymupdf",
        choices=["pymupdf", "pdfplumber"],
        help="提取引擎",
    )
    p_parse.add_argument("--save", "-s", help="保存到 JSON 文件路径")

    # ── ner ─────────────────────────────────────────────────────────
    p_ner = sub.add_parser("ner", help="实体识别（PubTator3）")
    p_ner.add_argument("text", help="待标注文本")
    p_ner.add_argument(
        "--concept", "-c",
        default=None,
        help="逗号分隔的实体类型过滤，如 Gene,Disease,Chemical",
    )

    # ── assess ──────────────────────────────────────────────────────
    p_assess = sub.add_parser("assess", help="靶点可药性评估（单个靶点）")
    p_assess.add_argument("target", help="靶点标识（gene symbol / Ensembl ID / UniProt ID）")
    p_assess.add_argument(
        "--type", "-t",
        dest="query_type",
        default="gene_symbol",
        choices=["gene_symbol", "ensembl_id", "uniprot_id"],
        help="标识符类型",
    )
    p_assess.add_argument("--no-structure", action="store_true", help="跳过结构分析")
    p_assess.add_argument("--json", action="store_true", help="输出 JSON 格式")

    # ── batch ───────────────────────────────────────────────────────
    p_batch = sub.add_parser("batch", help="批量靶点可药性评估")
    input_group = p_batch.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--targets", "-t",
        help="逗号分隔的靶点列表，如 EGFR,BRAF,KRAS",
    )
    input_group.add_argument(
        "--file", "-f",
        help="从文件读取靶点列表（每行一个）",
    )
    input_group.add_argument(
        "--stdin", action="store_true",
        help="从 stdin 读取靶点列表（每行一个）",
    )
    p_batch.add_argument(
        "--type", "-T",
        dest="query_type",
        default="gene_symbol",
        choices=["gene_symbol", "ensembl_id", "uniprot_id"],
        help="标识符类型",
    )
    p_batch.add_argument("--workers", type=int, default=3, help="并发工作线程数")
    p_batch.add_argument("--delay", type=float, default=0.5, help="API 请求间隔（秒）")
    p_batch.add_argument("--no-progress", action="store_true", help="隐藏进度条")
    p_batch.add_argument("--json", action="store_true", help="输出 JSON 格式")
    p_batch.add_argument("--csv", action="store_true", help="输出 CSV 格式")

    # ── report ──────────────────────────────────────────────────────
    p_report = sub.add_parser(
        "report",
        help="深度可药性评估报告（输入靶点 list → HTML + PPTX，含 LLM 叙述）",
    )
    report_input = p_report.add_mutually_exclusive_group(required=True)
    report_input.add_argument(
        "--targets", "-t",
        help="逗号分隔的靶点列表，如 ADORA1,SSTR5,PTGFR",
    )
    report_input.add_argument(
        "--file", "-f",
        help="靶点文件：纯文本（每行一个）或 CSV（含 gene_name/gene_id 列）",
    )
    p_report.add_argument("--outdir", "-o", help="输出目录（默认 output/<date>/druggability_report）")
    p_report.add_argument("--title", default="靶点深度可药性评估报告", help="报告标题")
    p_report.add_argument("--structure", action="store_true", help="额外跑 fpocket 结构层（需装 fpocket）")
    p_report.add_argument("--no-llm", action="store_true", help="禁用 LLM，叙述回退模板")
    p_report.add_argument("--offline", action="store_true", help="不联网，仅生成脚手架")

    # ── image2smiles ───────────────────────────────────────────────
    p_i2s = sub.add_parser("image2smiles", help="将结构图批量转换为 SMILES")
    p_i2s.add_argument("inputs", nargs="+", help="图片文件或目录")
    p_i2s.add_argument(
        "--backend",
        default="decimer",
        choices=["decimer", "molscribe"],
        help="OCR 后端（默认 decimer；molscribe 为可选重型后端）",
    )
    p_i2s.add_argument(
        "--ocr-python",
        help="OCR 后端对应的 Python 可执行文件；decimer 默认当前 Python，molscribe 默认 .venv-chemocr/bin/python",
    )
    p_i2s.add_argument("--checkpoint", help="MolScribe checkpoint 路径；默认自动从 HuggingFace 下载")
    p_i2s.add_argument(
        "--device",
        default="cpu",
        choices=["cpu", "cuda"],
        help="MolScribe 推理设备（默认 cpu；DECIMER 忽略该参数）",
    )
    p_i2s.add_argument("--recursive", "-r", action="store_true", help="递归扫描目录")
    p_i2s.add_argument("--confidence", action="store_true", help="计算模型置信度")
    p_i2s.add_argument("--hand-drawn", action="store_true", help="启用 DECIMER 手绘结构模式")
    p_i2s.add_argument("--csv", help="保存 CSV 结果路径")
    p_i2s.add_argument("--sdf", help="保存 SDF 结果路径（仅成功分子）")
    p_i2s.add_argument("--json", action="store_true", help="打印 JSON 结果")

    # ── peptide ─────────────────────────────────────────────────────
    p_pep = sub.add_parser(
        "peptide", help="多肽性质预测与结构药理学评估平台（PRODIGY亲和力、突变扫描、脂化审计、一键流水线）")
    p_pep.add_argument(
        "action", choices=[
            "download", "benchmark", "tasks", "download-weights", "report",
            "affinity", "scan", "lipidation", "selectivity", "pipeline",
        ],
        help="affinity=接触亲和力(PRODIGY); scan=突变热点/Ala扫描; lipidation=3D脂化出射向量探测; "
             "selectivity=亚型对抗审计; pipeline=端到端一键评估; report=序列性质报告; benchmark=模型基准",
    )
    p_pep.add_argument(
        "--complex", help="复合物 PDB 结构路径 (用于 affinity / scan / lipidation / pipeline)"
    )
    p_pep.add_argument(
        "--target-complex", help="主靶点复合物 PDB 路径 (用于 selectivity)"
    )
    p_pep.add_argument(
        "--counter-complex", help="反筛受体复合物 PDB 路径 (用于 selectivity)"
    )
    p_pep.add_argument(
        "--pos", type=int, help="多肽残基序号 (用于 scan position 模式或 lipidation 审计)"
    )
    p_pep.add_argument(
        "--mode", choices=["ala", "position"], default="ala",
        help="scan 模式: ala (全序列丙氨酸扫描) 或 position (单点20种突变矩阵)",
    )
    p_pep.add_argument(
        "--peptide-name", default=None, help="多肽候选标识 (如 OXT_Gly)"
    )
    p_pep.add_argument(
        "--target-name", default="Primary_Target", help="主靶点名称 (如 OXTR)"
    )
    p_pep.add_argument(
        "--counter-name", default="Counter_Screen", help="反筛受体名称 (如 V2R)"
    )
    p_pep.add_argument(
        "--counter-screens", nargs="+", default=[],
        help="反筛靶点配置 (NAME=PATH_TO_PDB)，如 V2R=v2r.pdb (用于 pipeline)",
    )
    p_pep.add_argument(
        "--html", help="自包含 3Dmol.js HTML 报告输出路径"
    )
    p_pep.add_argument(
        "--protraction-type", default="C18_diacid_gammaGlu",
        choices=["C16_monoacid", "C18_diacid_gammaGlu", "C20_diacid_gammaGlu_2xOEG"],
        help="长效化修饰类型 (用于 lipidation 审计或 pipeline)",
    )
    p_pep.add_argument(
        "--data-dir", "-d", default="data/peptide",
        help="数据集目录（默认 data/peptide）",
    )
    p_pep.add_argument(
        "--tasks", "-t", default=None,
        help="逗号分隔的任务键（默认全部），如 bbb,acp_main,amp,hemolytic",
    )
    p_pep.add_argument(
        "--head", default="auto", choices=["auto", "linear", "mlp"],
        help="任务头类型（auto=按训练集 CV 选 linear/mlp）",
    )
    p_pep.add_argument("--cache-dir", help="ESM 嵌入缓存目录")
    p_pep.add_argument("--ckpt", help="ESM-2 权重路径（覆盖 ESM2_CKPT 环境变量）")
    p_pep.add_argument("--json", action="store_true", help="输出 JSON 格式")
    # report 专用
    p_pep.add_argument("--input", "-i", help="report: 序列/预测 CSV（含 sequence 列则端到端预测；含 p_bbb 则直接报告）")
    p_pep.add_argument("--outdir", "-o", help="report: 输出目录")
    p_pep.add_argument("--pptx", action="store_true", help="report: 同时导出 PPTX")
    p_pep.add_argument("--no-llm", action="store_true", help="report: 禁用 LLM（仅模板）")
    p_pep.add_argument("--bootstrap", type=int, default=200, help="report: 端到端预测的 bootstrap 次数（默认 200）")
    p_pep.add_argument("--protraction", action="store_true", help="report: 对含修饰肽叠加 protraction 惩罚（WS2 hybrid）")

    # ── interface-variants: 疾病突变映射到 PPI 界面 ──
    p_iv = sub.add_parser(
        "interface-variants",
        help="疾病突变映射到蛋白互作界面 (SAV QC + AlphaMissense + 双证据 + 6Å 界面判定)")
    p_iv.add_argument("uniprot_a", help="蛋白 A 的 UniProt accession (如 P41180)")
    p_iv.add_argument("uniprot_b", help="伙伴蛋白 B 的 UniProt accession")
    p_iv.add_argument(
        "--complex-pdb", default=None,
        help="二元复合物 PDB (RF2-PPI/AF-multimer 输出); 省略则只做 QC+致病 SAV 清点")
    p_iv.add_argument("--chain-a", default="A", help="复合物中蛋白 A 的 chain ID (默认 A)")
    p_iv.add_argument("--chain-b", default="B", help="复合物中蛋白 B 的 chain ID (默认 B)")
    p_iv.add_argument("--model-dir", default="data/af_models",
                      help="AFDB 模型缓存目录 (默认 data/af_models)")
    p_iv.add_argument("--cutoff", type=float, default=6.0,
                      help="界面判定距离阈值 Å (默认 6.0, 论文同款)")
    p_iv.add_argument("--json", action="store_true", help="输出 JSON")

    # ── marjorie: Marjorie HPC 成本估算 / sbatch 模板 / NNEDH biodata 查询 ──
    p_mj = sub.add_parser(
        "marjorie",
        help="Marjorie HPC (Slurm 卡时/成本估算、sbatch 生成、NNEDH /dataconnector/biodata 查询)")
    mj_sub = p_mj.add_subparsers(dest="marjorie_cmd", required=True)

    p_mj_est = mj_sub.add_parser("estimate", help="估算 Marjorie 分区卡时与费用")
    p_mj_est.add_argument("--partition", default="gpu-spot", help="Slurm 分区 (默认 gpu-spot)")
    p_mj_est.add_argument("--hours", type=float, required=True, help="预计运行时长 (小时)")
    p_mj_est.add_argument("--nodes", type=int, default=1, help="节点数 (默认 1)")
    p_mj_est.add_argument("--instance-type", default=None, help="可选实例型号 (如 g6.12xlarge)")
    p_mj_est.add_argument("--json", action="store_true", help="输出 JSON")

    p_mj_sb = mj_sub.add_parser("sbatch", help="生成 Marjorie Slurm .sbatch 脚本")
    p_mj_sb.add_argument("--job-name", required=True, help="作业名")
    p_mj_sb.add_argument("--cmd", required=True, help="要执行的命令")
    p_mj_sb.add_argument("--partition", default="gpu-spot", help="Slurm 分区 (默认 gpu-spot)")
    p_mj_sb.add_argument("--hours", type=float, default=1.0, help="时长上限 (小时, 默认 1.0)")
    p_mj_sb.add_argument("--modules", default="", help="逗号分隔的 module (如 openmm,duckdb)")
    p_mj_sb.add_argument("--out", default=None, help="写入 .sbatch 文件路径（省略则打印到标准输出）")

    p_mj_bd = mj_sub.add_parser("biodata", help="列出 /dataconnector/biodata 可用数据集")
    p_mj_bd.add_argument("--filter", default=None, help="按子串过滤数据集名")
    p_mj_bd.add_argument("--root", default="/dataconnector/biodata", help="biodata 根目录")

    p_mj_ch = mj_sub.add_parser("chembl-query", help="通过 DuckDB 查询本地 ChEMBL Parquet")
    p_mj_ch.add_argument("--where", default="max_phase = 4", help="SQL WHERE 条件")
    p_mj_ch.add_argument("--limit", type=int, default=20, help="返回行数上限 (默认 20)")
    p_mj_ch.add_argument("--root", default="/dataconnector/biodata", help="biodata 根目录")
    p_mj_ch.add_argument("--json", action="store_true", help="输出 JSON")

    # ── membrane-md: 跨膜蛋白显式磷脂双分子层 MD (OpenMM + Marjorie Slurm) ──
    p_mmd = sub.add_parser(
        "membrane-md",
        help="跨膜蛋白显式磷脂双分子层全原子 MD (OPM/主轴对齐 + POPC/POPE 嵌膜 + MembraneBarostat + Marjorie sbatch)",
    )
    p_mmd.add_argument("--complex", required=True, help="跨膜受体或复合物 PDB 路径")
    p_mmd.add_argument("--out-dir", "-o", required=True, help="轨迹与结果输出目录")
    p_mmd.add_argument(
        "--lipid",
        default="POPC",
        choices=["POPC", "POPE", "DOPC", "DMPC", "DPPC", "DLPC", "DLPE"],
        help="磷脂双分子层类型 (默认 POPC)",
    )
    p_mmd.add_argument(
        "--orient",
        default="auto",
        choices=["auto", "opm", "principal_axis", "none"],
        help="跨膜 Z 轴对齐策略: auto(优先OPM后离线主轴) / opm / principal_axis / none",
    )
    p_mmd.add_argument("--opm-pdb-id", default=None, help="可选 4 字符 OPM 参考 PDB ID (如 7QVM)")
    p_mmd.add_argument("--opm-pdb-path", default=None, help="可选本地 OPM 预对齐 PDB 文件路径")
    p_mmd.add_argument("--ligand-sdf", default=None, help="可选小分子配体 SDF 路径 (OpenFF 2.1.0 参数化)")
    p_mmd.add_argument("--rec-chain", default=None, help="主跨膜受体链 ID (默认自动识别最大蛋白链)")
    p_mmd.add_argument("--binder-chain", default=None, help="配体/多肽链 ID (可选)")
    p_mmd.add_argument("--padding-nm", type=float, default=0.9, help="周期盒最小边距 nm (默认 0.9)")
    p_mmd.add_argument("--equil-ps", type=float, default=50.0, help="Stage-1 约束溶质融膜平衡时长 ps (默认 50)")
    p_mmd.add_argument("--length-ns", type=float, default=0.5, help="Stage-2 无约束 NPT 生产时长 ns (默认 0.5)")
    p_mmd.add_argument("--n-snapshots", type=int, default=10, help="快照数 (默认 10)")
    p_mmd.add_argument("--gpu-id", type=int, default=0, help="CUDA 设备索引 (默认 0)")
    p_mmd.add_argument(
        "--precision", default="mixed", choices=["single", "mixed", "double"], help="CUDA 精度 (默认 mixed)"
    )
    p_mmd.add_argument("--openmm-python", default=None, help="指定含 OpenMM+PDBFixer 的 Python 解释器路径")
    p_mmd.add_argument("--emit-sbatch", default=None, help="仅生成 Marjorie Slurm .sbatch 脚本路径而不本地运行")
    p_mmd.add_argument("--partition", default="gpu", help="emit-sbatch 时的 Marjorie 分区 (默认 gpu)")
    p_mmd.add_argument("--hours", type=float, default=0.5, help="emit-sbatch 时长上限 (小时, 默认 0.5)")
    p_mmd.add_argument("--job-name", default="membrane_md", help="emit-sbatch 作业名")
    p_mmd.add_argument("--json", action="store_true", help="输出 JSON 格式")

    return parser


def _cmd_search(args: argparse.Namespace) -> None:
    from druggability.search import search

    results = search(
        args.query,
        source=args.source,
        limit=args.limit,
    )
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2, default=str))
        return

    print(f"\n{'='*60}")
    print(f"  [{args.source.upper()}] {args.query}")
    print(f"  {len(results)} result(s)")
    print(f"{'='*60}\n")
    for i, r in enumerate(results, 1):
        title = r.get("title", r.get("name", ""))
        print(f"  {i:3d}. {title[:120]}")
        if doi := r.get("doi"):
            print(f"       DOI: {doi}")
        if pid := r.get("pmid") or r.get("paper_id"):
            print(f"       ID:  {pid}")
    print()


def _cmd_download(args: argparse.Namespace) -> None:
    from druggability.fetch import download_pdf, fetch_unpaywall_pdf_url

    doi_or_url = args.doi_or_url
    if not doi_or_url.startswith("http"):
        print(f"[download] 通过 Unpaywall 解析 DOI: {doi_or_url}")
        url = fetch_unpaywall_pdf_url(doi_or_url)
        if not url:
            print(f"[download] Unpaywall 未找到 OA PDF: {doi_or_url}")
            return
        print(f"[download] PDF 链接: {url}")
        path = download_pdf(url, out_dir=args.out_dir, filename=f"{doi_or_url.replace('/', '_')}.pdf")
    else:
        path = download_pdf(doi_or_url, out_dir=args.out_dir)

    if path:
        print(f"[download] 已保存: {path}")
    else:
        print("[download] 下载失败")
        sys.exit(1)


def _cmd_parse(args: argparse.Namespace) -> None:
    pdf_path = Path(args.pdf_path)
    if not pdf_path.is_file():
        print(f"[parse] 文件不存在: {pdf_path}")
        sys.exit(1)

    from druggability.parse import extract_text_pymupdf, extract_text_pdfplumber

    if args.method == "pymupdf":
        text = extract_text_pymupdf(pdf_path)
    else:
        text = extract_text_pdfplumber(pdf_path)

    if args.save:
        save_path = Path(args.save)
        save_path.write_text(text, encoding="utf-8")
        print(f"[parse] 已保存文本到: {save_path} ({len(text)} chars)")
    else:
        print(text)


def _cmd_ner(args: argparse.Namespace) -> None:
    from druggability.ner import annotate_with_pubtator

    concepts = args.concept.split(",") if args.concept else None
    entities = annotate_with_pubtator(args.text, concepts=concepts)

    if not entities:
        print("[ner] 未识别到实体")
        return

    print(f"\n  {'TYPE':12s} {'TEXT':30s} {'ID'}")
    print(f"  {'-'*12} {'-'*30} {'-'*20}")
    for e in entities:
        print(f"  {e['type']:12s} {e['text'][:30]:30s} {e.get('id', ''):20s}")
    print(f"\n  Total: {len(entities)} entities")


def _cmd_assess(args: argparse.Namespace) -> None:
    from druggability import assess_druggability

    result = assess_druggability(
        args.target,
        query_type=args.query_type,
        include_structure_analysis=not args.no_structure,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
        return

    print(f"\n{'='*60}")
    print(f"  Druggability Assessment: {args.target}")
    print(f"{'='*60}\n")

    composite = result.get("composite", {})
    overall = composite.get("overall_score", "N/A")
    print(f"  Overall Score:          {overall}")
    print(f"  Contributing Scores:")
    contrib = composite.get("contributing_scores", {})
    for k, v in contrib.items():
        print(f"    {k:20s} {v}")
    print()

    tract = result.get("tractability", {})
    if tract and "error" not in tract:
        print(f"  Tractability:")
        for mod in ["small_molecule", "antibody", "protac"]:
            info = tract.get(mod, {})
            if info:
                print(f"    {mod:20s} {info.get('category', info)}")
    print()

    lig = result.get("ligandability", {})
    if lig and "error" not in lig:
        print(f"  Ligandability: {lig.get('ligandability_score', 'N/A')}  ({lig.get('n_known_ligands', 0)} ligands)")
        compounds = lig.get("top_compounds", [])
        for c in compounds[:5]:
            print(f"    - {c.get('molecule_name', c.get('molecule_chembl_id', ''))}")

    pocket = result.get("pocket_analysis", {})
    if pocket and "error" not in pocket:
        print(f"\n  Pocket Analysis:")
        print(f"    Pockets found: {pocket.get('num_pockets', 0)}")
        print(f"    Best score:    {pocket.get('best_druggability_score', 'N/A')}")
        print(f"    Total volume:  {pocket.get('total_volume', 'N/A')}")


def _cmd_batch(args: argparse.Namespace) -> None:
    """批量评估多个靶点"""
    from druggability.batch import assess_druggability_batch

    targets: list[str] = []
    if args.targets:
        targets = [t.strip() for t in args.targets.split(",") if t.strip()]
    elif args.file:
        if not os.path.isfile(args.file):
            print(f"[batch] 文件不存在: {args.file}")
            sys.exit(1)
        with open(args.file, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and not line.startswith("target"):
                    targets.append(line)
    elif args.stdin:
        for line in sys.stdin:
            line = line.strip()
            if line:
                targets.append(line)

    if not targets:
        print("[batch] 未读取到有效靶点列表")
        sys.exit(1)

    print(f"\n{'='*60}")
    print(f"  Druggability Batch Assessment ({len(targets)} targets)")
    print(f"{'='*60}\n")

    results = assess_druggability_batch(
        targets,
        query_type=args.query_type,
        max_workers=args.workers,
        request_delay=args.delay,
        show_progress=not args.no_progress,
    )

    if args.json:
        print(json.dumps([r.to_dict() for r in results], ensure_ascii=False, indent=2))
        return

    if args.csv:
        _output_batch_csv(results)
        return

    _output_batch_table(results)


def _parse_target_list(args: argparse.Namespace) -> list[dict]:
    """从 --targets / --file 解析靶点列表。

    支持:
      - --targets "ADORA1,SSTR5"  （逗号分隔 gene symbol）
      - --file targets.txt        （每行一个 gene symbol / Ensembl ID）
      - --file targets.csv        （含 gene_name/gene_id 列，可选 gwas_trait/genetics）
    """
    targets: list[dict] = []
    if args.targets:
        for tok in args.targets.split(","):
            tok = tok.strip()
            if tok:
                key = "gene_id" if tok.upper().startswith("ENSG") else "gene_name"
                targets.append({key: tok, "gene_name": tok if key == "gene_name" else "", "gene_id": tok if key == "gene_id" else ""})
        return targets

    path = args.file
    if not os.path.isfile(path):
        print(f"[report] 文件不存在: {path}")
        sys.exit(1)

    if path.lower().endswith(".csv"):
        import pandas as pd

        df = pd.read_csv(path)
        cols = {c.lower(): c for c in df.columns}
        for _, row in df.iterrows():
            gene = str(row.get(cols.get("gene_name", ""), "") or "").strip()
            ensembl = str(row.get(cols.get("gene_id", ""), "") or "").strip()
            if not gene and not ensembl:
                continue
            targets.append({
                "gene_name": gene or ensembl,
                "gene_id": ensembl,
                "gwas_trait": str(row.get(cols.get("genetics_traits", cols.get("gwas_trait", "")), "") or ""),
                "genetics": bool(row.get(cols.get("genetics", ""), True)),
            })
    else:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or line.lower() in ("target", "gene_name"):
                    continue
                key = "gene_id" if line.upper().startswith("ENSG") else "gene_name"
                targets.append({key: line, "gene_name": line if key == "gene_name" else "", "gene_id": line if key == "gene_id" else ""})
    return targets


def _cmd_report(args: argparse.Namespace) -> None:
    """输入靶点 list → 跑深度评估 → 生成 HTML + PPTX 报告。"""
    from datetime import date

    from druggability.report import build_report

    targets = _parse_target_list(args)
    if not targets:
        print("[report] 未读取到有效靶点")
        sys.exit(1)

    outdir = args.outdir or os.path.join("output", date.today().isoformat(), "druggability_report")

    print(f"\n{'='*60}")
    print(f"  Druggability Report ({len(targets)} targets)")
    print(f"  输出目录: {outdir}")
    print(f"{'='*60}\n")

    def _progress(done: int, total: int, gene: str) -> None:
        print(f"  [{done}/{total}] {gene} ...")

    bundle = build_report(
        targets,
        outdir,
        title=args.title,
        include_structure=args.structure,
        offline=args.offline,
        use_llm=not args.no_llm,
        on_progress=_progress,
    )

    print(f"\n  {bundle.llm_status}")
    print(f"\n  报告已生成:")
    print(f"    HTML:   {bundle.html_path}")
    if bundle.pptx_path:
        print(f"    PPTX:   {bundle.pptx_path}")
    print(f"    Matrix: {bundle.matrix_csv}")
    print(f"    Raw:    {bundle.raw_dir}")


def _cmd_image2smiles(args: argparse.Namespace) -> None:
    from druggability.image2smiles import (
        discover_image_paths,
        run_image_to_smiles_batch,
        write_results_csv,
        write_results_sdf,
    )

    try:
        image_paths = discover_image_paths(args.inputs, recursive=args.recursive)
    except FileNotFoundError as exc:
        print(f"[image2smiles] {exc}")
        sys.exit(1)

    if not image_paths:
        print("[image2smiles] 未发现支持的图片文件（支持 png/jpg/jpeg/tif/tiff/bmp/webp）")
        sys.exit(1)

    ocr_python = args.ocr_python
    if not ocr_python:
        if args.backend == "decimer":
            ocr_python = shutil.which("python") or sys.executable
        else:
            ocr_python = ".venv-chemocr/bin/python"

    print(f"[image2smiles] 准备处理 {len(image_paths)} 张图片")
    print(f"[image2smiles] Backend: {args.backend}")
    print(f"[image2smiles] OCR Python: {ocr_python}")

    try:
        results = run_image_to_smiles_batch(
            image_paths,
            backend=args.backend,
            ocr_python=ocr_python,
            checkpoint=args.checkpoint,
            device=args.device,
            compute_confidence=args.confidence,
            hand_drawn=args.hand_drawn,
        )
    except Exception as exc:
        print(f"[image2smiles] 运行失败: {exc}")
        if args.backend == "molscribe":
            print("[image2smiles] 如未配置 MolScribe 环境，可先运行: bash scripts/setup_image2smiles_env.sh")
        sys.exit(1)

    if args.csv:
        write_results_csv(results, args.csv)
        print(f"[image2smiles] CSV 已保存: {args.csv}")

    if args.sdf:
        write_results_sdf(results, args.sdf)
        print(f"[image2smiles] SDF 已保存: {args.sdf}")

    if args.json:
        print(json.dumps([r.to_dict() for r in results], ensure_ascii=False, indent=2))
        return

    _output_image2smiles_table(results)


def _output_batch_table(results) -> None:
    """终端表格输出"""
    succeeded = [r for r in results if r.success]
    failed = [r for r in results if not r.success]

    header = f"{'Target':20s} {'Tractab':8s} {'Ligandab':8s} {'Overall':8s} {'Confidence':12s} {'Elapsed':8s}"
    sep = "-" * len(header)
    print(header)
    print(sep)

    for r in succeeded:
        tract = f"{r.tractability_score:.3f}" if r.tractability_score is not None else "N/A"
        lig = f"{r.ligandability_score:.3f}" if r.ligandability_score is not None else "N/A"
        print(
            f"{r.query:20s} {tract:>8s} {lig:>8s} "
            f"{r.overall_score:>8.3f} {r.confidence:12s} {r.elapsed_seconds:>6.1f}s"
        )

    if failed:
        print()
        print(f"  Failed ({len(failed)}):")
        for r in failed:
            err = r.error[:60] if r.error else "unknown error"
            print(f"    {r.query:20s} {err}")

    total_elapsed = sum(r.elapsed_seconds for r in results)
    print(f"\n  {len(succeeded)}/{len(results)} succeeded in {total_elapsed:.1f}s total")


def _output_batch_csv(results) -> None:
    """CSV 格式输出"""
    writer = csv.writer(sys.stdout)
    writer.writerow([
        "query", "success", "overall_score", "confidence",
        "tractability_score", "ligandability_score",
        "ligandability_n_ligands", "elapsed_seconds", "error",
    ])
    for r in results:
        writer.writerow([
            r.query,
            r.success,
            r.overall_score,
            r.confidence,
            r.tractability_score or "",
            r.ligandability_score or "",
            r.ligandability_n_ligands,
            round(r.elapsed_seconds, 2),
            r.error or "",
        ])


def _output_image2smiles_table(results) -> None:
    succeeded = [r for r in results if r.success]
    failed = [r for r in results if not r.success]

    header = f"{'Image':36s} {'Status':10s} {'Confidence':10s} {'SMILES / Error'}"
    sep = "-" * len(header)
    print(header)
    print(sep)

    for r in results:
        image_name = Path(r.image_path).name[:36]
        confidence = f"{r.confidence:.3f}" if r.confidence is not None else ""
        detail = r.canonical_smiles or (r.error or "")
        print(f"{image_name:36s} {r.status:10s} {confidence:10s} {detail[:80]}")

    print(f"\n  {len(succeeded)}/{len(results)} images yielded valid SMILES")
    if failed:
        print(f"  {len(failed)} image(s) failed or returned invalid SMILES")


def _cmd_peptide(args: argparse.Namespace) -> None:
    """肽性质预测平台：下载数据集 / 端到端 benchmark / 列出任务。"""
    from druggability.peptide import tasks as peptide_tasks_mod

    keys = [k.strip() for k in args.tasks.split(",")] if args.tasks else None

    if args.action == "report":
        import csv as _csv
        from druggability.peptide.report import build_bbb_report
        if not args.input or not args.outdir:
            print("error: report requires --input and --outdir")
            return
        with open(args.input, encoding="utf-8") as _f:
            rows = list(_csv.DictReader(_f))
        if not rows:
            print("error: empty input CSV")
            return
        has_pred = any(k in rows[0] for k in ("p_bbb", "ESM2_P(BBB+)%", "P(BBB+)%"))
        if has_pred:
            preds = rows
        else:
            from druggability.peptide.predict import predict_bbb
            seqs = [r.get("sequence", "") for r in rows]
            names = [r.get("name") or r.get("id") for r in rows]
            mods = [r.get("modification") for r in rows]
            routes = [r.get("known_route") or r.get("known_central_route") for r in rows]
            preds = predict_bbb(seqs, names=names, modifications=mods,
                                known_routes=routes, ckpt=args.ckpt,
                                cache_dir=args.cache_dir, n_bootstrap=args.bootstrap,
                                apply_protraction=args.protraction)
        bundle = build_bbb_report(preds, args.outdir,
                                  use_llm=not args.no_llm, pptx=args.pptx)
        if args.json:
            print(json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(f"HTML  -> {bundle.html_path}")
            if bundle.pptx_path:
                print(f"PPTX  -> {bundle.pptx_path}")
            print(f"CSV   -> {bundle.matrix_csv}")
            print(f"LLM   : {bundle.llm_status}")
        return

    if args.action == "tasks":
        rows = peptide_tasks_mod.get_tasks(keys)
        if args.json:
            print(json.dumps([{"key": t.key, "name": t.name, "property": t.prop,
                               "source": t.source, "official_split": t.official_split,
                               "sota": t.sota} for t in rows], ensure_ascii=False, indent=2))
        else:
            for t in rows:
                sota = ", ".join(f"{k} {v}" for k, v in t.sota.items()) or "—"
                print(f"  {t.key:14s} {t.name:24s} | official_split={t.official_split} | SOTA {sota}")
        return

    if args.action == "download":
        from druggability.peptide import datasets as peptide_datasets
        done = peptide_datasets.download(args.data_dir, keys)
        print(f"已下载 / 规范化任务: {done} -> {args.data_dir}/<task>/{{train,test}}.csv")
        if keys and "bbb" in keys:
            print("注意：BBB（B3Pred）需自备 data-dir/bbb/{train,test}.csv（见文档）")
        return

    if args.action == "download-weights":
        from druggability.peptide import config as peptide_config
        path = peptide_config.ensure_ckpt(args.ckpt, peptide_config.DEFAULT_MODEL)
        print(f"ESM-2 权重就绪: {path}")
        return

    # ── 结构药理学与结合力评估动作 ──
    if args.action == "affinity":
        if not args.complex:
            print("error: affinity requires --complex <pdb>")
            return
        from druggability.peptide.affinity import predict_peptide_affinity
        res = predict_peptide_affinity(args.complex)
        if args.json:
            print(json.dumps(res.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(res.summary_markdown())
        return

    if args.action == "scan":
        if not args.complex:
            print("error: scan requires --complex <pdb>")
            return
        from druggability.peptide.scan import run_alanine_scanning, scan_position_mutations
        if args.mode == "ala":
            s_res = run_alanine_scanning(args.complex)
        else:
            if args.pos is None:
                print("error: position scan requires --pos <int>")
                return
            s_res = scan_position_mutations(args.complex, res_seq=args.pos)
        if args.json:
            print(json.dumps(s_res.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(s_res.summary_markdown())
        return

    if args.action == "lipidation":
        if not args.complex or args.pos is None:
            print("error: lipidation requires --complex <pdb> and --pos <int>")
            return
        from druggability.peptide.chem_mod import audit_peptide_lipidation
        l_res = audit_peptide_lipidation(args.complex, res_seq=args.pos, protraction_type=args.protraction_type, target_name=args.target_name)
        if args.json:
            print(json.dumps(l_res.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(l_res.summary_markdown())
        return

    if args.action == "selectivity":
        if not args.target_complex or not args.counter_complex:
            print("error: selectivity requires --target-complex <pdb> and --counter-complex <pdb>")
            return
        from druggability.peptide.selectivity import audit_peptide_selectivity
        sel_res = audit_peptide_selectivity(
            target_complex_pdb=args.target_complex,
            counter_complex_pdb=args.counter_complex,
            target_name=args.target_name,
            counter_name=args.counter_name,
            peptide_name=args.peptide_name,
            html_out=args.html,
        )
        if args.json:
            print(json.dumps(sel_res.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(sel_res.summary_markdown())
        return

    if args.action == "pipeline":
        if not args.complex:
            print("error: pipeline requires --complex <pdb>")
            return
        from druggability.peptide.pipeline import assess_peptide_candidate
        counter_dict = {}
        for c in args.counter_screens:
            if "=" in c:
                cn, cp = c.split("=", 1)
                counter_dict[cn.strip()] = cp.strip()
        pip_res = assess_peptide_candidate(
            complex_pdb=args.complex,
            peptide_name=args.peptide_name,
            target_name=args.target_name,
            counter_complexes=counter_dict,
            lipidation_position=args.pos,
            protraction_type=args.protraction_type,
            out_dir=args.outdir,
        )
        if args.json:
            print(json.dumps(pip_res.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(pip_res.summary_markdown())
        return

    # benchmark
    from druggability.peptide import run_benchmark
    if run_benchmark is None:
        print("错误：benchmark 需要可选依赖。请安装 `pip install 'bbbkit[peptide]'`")
        return
    results = run_benchmark(args.data_dir, keys, kind=args.head,
                            cache_dir=args.cache_dir, ckpt=args.ckpt)
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return
    print(f"{'task':14s}{'head':7s}{'CV_AUC':>8}{'TEST_AUC':>9}{'TEST_MCC':>9}  SOTA")
    for k, v in results.items():
        b = v["best"]
        sota = ", ".join(f"{kk} {vv}" for kk, vv in v["sota_ref"].items()) or "—"
        print(f"{k:14s}{v['best_by_cv']:7s}{b['cv_auc']:8.3f}"
              f"{b['test']['AUC']:9.3f}{b['test']['MCC']:9.3f}  {sota}")


def _cmd_interface_variants(args: argparse.Namespace) -> None:
    from druggability.interface_variants import map_pathogenic_to_interface

    result = map_pathogenic_to_interface(
        args.uniprot_a,
        args.uniprot_b,
        complex_pdb=args.complex_pdb,
        chains_a=args.chain_a,
        chains_b=args.chain_b,
        model_dir=args.model_dir,
        cutoff_a=args.cutoff,
    )
    d = result.to_dict()

    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return

    print(f"\n{'='*60}")
    print(f"  Interface pathogenic variants: {args.uniprot_a} x {args.uniprot_b}")
    print(f"{'='*60}")
    print(f"  Model source:        {d['model_source']}")
    print(f"  Seq mismatch A/B:    {d['seq_mismatch_frac_a']:.1%} / {d['seq_mismatch_frac_b']:.1%}")
    print(f"  Interface residues:  A={d['n_interface_res_a']}  B={d['n_interface_res_b']}")
    print(f"  Pathogenic SAVs:     A={d['n_pathogenic_savs_a']}  B={d['n_pathogenic_savs_b']}")
    print(f"  At interface:        {d['n_interface_pathogenic']}"
          f"  (richness {d['interface_mutation_richness']:.3f})")
    for w in d["warnings"]:
        print(f"  WARNING: {w}")
    for side in ("a", "b"):
        rows = d[f"interface_pathogenic_{side}"]
        if not rows:
            continue
        print(f"\n  --- {args.uniprot_a if side == 'a' else args.uniprot_b} interface hits ---")
        for r in rows:
            ev = "+".join(r["sources"])
            am = f"AM={r['am_prob']:.2f}" if r["am_prob"] is not None else "AM=n/a"
            print(f"    {r['wt']}{r['position']}{r['mut']}  [{ev}]  {am}")
            if r["note"]:
                print(f"        {r['note'][:100]}")
    print()


def _cmd_marjorie(args: argparse.Namespace) -> None:
    from druggability import marjorie

    if args.marjorie_cmd == "estimate":
        est = marjorie.estimate_cost(
            partition=args.partition,
            hours=args.hours,
            nodes=args.nodes,
            instance_type=args.instance_type,
        ).to_dict()
        if args.json:
            print(json.dumps(est, ensure_ascii=False, indent=2))
            return
        print(
            f"[marjorie] {est['partition']} ({est['instance_type']}, spot={est['spot']}): "
            f"{est['gpu_hours']} GPUh / {est['cpu_hours']} CPUh, "
            f"est <= ${est['estimated_usd_upper']:.2f} ({est['pct_of_monthly_budget']:.2f}% of $5000/mo cap)"
        )
    elif args.marjorie_cmd == "sbatch":
        mods = [m.strip() for m in args.modules.split(",") if m.strip()]
        text = marjorie.render_sbatch(
            job_name=args.job_name,
            command=args.cmd,
            partition=args.partition,
            hours=args.hours,
            modules=mods,
        )
        if args.out:
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"[marjorie] wrote {args.out}")
        else:
            print(text, end="")
    elif args.marjorie_cmd == "biodata":
        names = marjorie.list_biodata(root=args.root, pattern=args.filter)
        for n in names:
            print(n)
    elif args.marjorie_cmd == "chembl-query":
        rows = marjorie.query_chembl_compounds(
            where=args.where,
            limit=args.limit,
            root=args.root,
        )
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        else:
            for r in rows:
                print(
                    f"{r.get('compound_chembl_id')}\tphase={r.get('max_phase')}\t"
                    f"mw={r.get('full_mwt')}\talogp={r.get('alogp')}\t{r.get('canonical_smiles')}"
                )


def _cmd_membrane_md(args: argparse.Namespace) -> None:
    from druggability import membrane_md

    if args.emit_sbatch:
        sbatch_txt, est = membrane_md.render_membrane_sbatch(
            complex_pdb=args.complex,
            out_dir=args.out_dir,
            job_name=args.job_name,
            lipid_type=args.lipid,
            equil_ps=args.equil_ps,
            length_ns=args.length_ns,
            n_snapshots=args.n_snapshots,
            padding_nm=args.padding_nm,
            orientation=args.orient,
            opm_pdb_id=args.opm_pdb_id,
            ligand_sdf=args.ligand_sdf,
            partition=args.partition,
            hours=args.hours,
        )
        Path(args.emit_sbatch).write_text(sbatch_txt, encoding="utf-8")
        if args.json:
            print(json.dumps({"sbatch_path": args.emit_sbatch, "cost_estimate": est.to_dict()}, indent=2))
        else:
            print(f"[membrane-md] wrote {args.emit_sbatch}")
            print(
                f"[marjorie] {est.partition} ({est.instance_type}): "
                f"est <= ${est.estimated_usd_upper:.2f} ({est.gpu_hours} GPUh)"
            )
        return

    res = membrane_md.run_membrane_md(
        complex_pdb=args.complex,
        lipid_type=args.lipid,
        orientation=args.orient,
        opm_pdb_id=args.opm_pdb_id,
        opm_pdb_path=args.opm_pdb_path,
        ligand_sdf=args.ligand_sdf,
        receptor_chain=args.rec_chain,
        binder_chain=args.binder_chain,
        padding_nm=args.padding_nm,
        equil_ps=args.equil_ps,
        length_ns=args.length_ns,
        n_snapshots=args.n_snapshots,
        gpu_id=args.gpu_id,
        precision=args.precision,
        out_dir=args.out_dir,
        openmm_python=args.openmm_python,
    )
    if args.json:
        print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(res.summary_markdown())
    if not res.ok:
        sys.exit(1)


def main() -> None:
    parser = _setup_parser()
    args = parser.parse_args()

    dispatch = {
        "search": _cmd_search,
        "download": _cmd_download,
        "parse": _cmd_parse,
        "ner": _cmd_ner,
        "assess": _cmd_assess,
        "batch": _cmd_batch,
        "report": _cmd_report,
        "image2smiles": _cmd_image2smiles,
        "peptide": _cmd_peptide,
        "interface-variants": _cmd_interface_variants,
        "marjorie": _cmd_marjorie,
        "membrane-md": _cmd_membrane_md,
    }
    fn = dispatch.get(args.command)
    if fn:
        fn(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()