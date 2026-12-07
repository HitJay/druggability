# ZHCO 两个 Druggability Request 工单与前期文献调研总结

> **工单创建时间**：2026-12-03  
> **请求来源**：`ZHCO`（Cao Zheng, `zhco@novonordisk.com`）于 `2026-12-02` 发送的两封独立请求邮件  
> **执行仓库**：`/das/user/QYJI/druggability`  
> **CIFS 交付目标**：`/TDE_TV/shared_folder/QYJI/druggability/` 下对应子目录（使用 `shutil.copyfile` 同步）  
> **当前状态**：`TRIAGED / READY_FOR_COMPUTE`（文献与机理证据链已闭环核查，计算任务待在 `druggability` 工作区启动）

---

## 目录

1. [工单总览与优先级建议](#1-工单总览与优先级建议)
2. [Work Order #1：mAb LY3475766 对 ANGPTL8–LILRB2/PirB 结合的阻断评估](#2-work-order-1mab-ly3475766-对-angptl8lilrb2pirb-结合的阻断评估)
3. [Work Order #2：口服小分子 SORT1 抑制剂 VES-001 的脱靶蛋白搜寻（Target Fishing）](#3-work-order-2口服小分子-sort1-抑制剂-ves-001-的脱靶蛋白搜寻target-fishing)
4. [已核验核心参考文献（Scite Verified）](#4-已核验核心参考文献scite-verified)

---

## 1. 工单总览与优先级建议

| 工单编号 | 邮件标题 & 时间 (CST) | 核心科学问题 | 证据现状与主要卡点 | 建议推进顺序 |
|---|---|---|---|---|
| **WO-1** | `Request for binding prediction of mAb LY3475766`<br>(`2026-12-02 17:16`) | 抗 ANGPTL3/8 抗体 `LY3475766` 能否阻断 `ANGPTL8` 与人 `LILRB2` 及小鼠同源受体 `PirB` (`Lilrb3`) 的结合？ | **文献证据极强（无外部阻塞）**：已定位礼来抗体表位（HDX-MS + TEM + 点突变）与华科团队 `ANGPTL8–PirB/LILRB2` 结合域映射，直接构成双层机制结论；可直接在本地补全 Boltz-2 3D 结构验证并出报告。 | **P1（优先执行，可独立闭环）** |
| **WO-2** | `Request for drug target search of VES-001`<br>(`2026-12-02 17:19`) | SORT1 小分子抑制剂 `VES-001`（阻断 `PGRN–SORT1`）除 `SORT1` 外还能结合哪些蛋白？ | **存在 Compound Identity Gate 卡点**：`VES-001`（Vesper Bio, Phase 1b/2a）公开数据库尚未将代号与唯一确证 SMILES 绑定；需先核查 2026 *Nat Commun* 全文/专利家族（`WO2024089049` / `WO2024184471A1` / `EP4428124A1`）或向 ZHCO 确认目标 SMILES。 | **P2（先过结构确证门禁，再跑对接与靶点垂钓）** |

---

## 2. Work Order #1：mAb LY3475766 对 ANGPTL8–LILRB2/PirB 结合的阻断评估

### 2.1 原始请求（Verbatim）
- **Subject**: `Request for binding prediction of mAb LY3475766`
- **Body**:
  > *"Hi Jay, mAb LY3475766 is a ANGPTL3 and ANGPTL8-bispecific antibody. It can bind the ANGPTL3/8 complex and prevent it from binding the LDL receptor. Human LILRB2 encoded by LILRB2 and its mouse ortholog PirB encoded by Lilrb3 are reported as an ANGPTL8 receptor, too. Could you help me analyze whether mAb LY3475766 can prevent ANGPTL8 from binding human LILRB2 and mouse PirB?"*

### 2.2 文献调研核心证据（严格区分 `FACT` / `OBS` / `MECH` / `HYP`）

1. **`FACT` — 分子身份与作用机制勘误（纠正请求中的两个背景偏差）**
   - **并非双抗（not a bispecific mAb）**：`LY3475766` 是礼来（Eli Lilly）开发的全人源 **IgG4 单克隆抗体（monoclonal antibody）**（AlivaMab 转基因小鼠免疫重组人 `ANGPTL3/8` 复合体筛选获得），临床 Phase 1 试验（`NCT04052594`）证实单次给药在混合型高脂血症患者中呈剂量依赖性降低 TG（最高 `-70%`）、remnant-C（`-86%`）、LDL-C（`-32%`）及 ApoB（`-29%`）(Gaudet et al., 2025; Balasubramaniam et al., 2022)。
   - **主靶标是 LPL 去折叠抑制而非直接结合 LDLR**：`ANGPTL3/8` 复合体通过结合毛细血管内皮上的 `GPIHBP1–LPL` 催化口袋附近区域，作为非典型去折叠酶（atypical unfoldase）不可逆破坏 `LPL` $\alpha/\beta$-水解酶结构域；`LY3475766` 通过阻断 `ANGPTL3/8` 与 `GPIHBP1–LPL` 结合来解除对 `LPL`（及次要对 `EL`）的抑制（人源 `IC50 = 0.28 nM`，小鼠 `IC50 = 1.38 nM`，食蟹猴 `IC50 = 1.31 nM`）(Balasubramaniam et al., 2022; Kumari et al., 2025)。

2. **`FACT` — 决定性生化证据：LY3475766 完全不结合游离 ANGPTL8**
   - 在 Balasubramaniam et al. (2022) 的筛选与表征（Fig. 1A–B & Table 1，ELISA + Octet BLI）中，该抗 `ANGPTL3/8` 单抗专一识别由 `ANGPTL3` 与 `ANGPTL8` 组装后新暴露的复合体连续构象新表位（neo-epitope）。
   - **抗原滴定至高达 `100 nM` 时，该抗体对游离单体 `ANGPTL8`（`A560 = 0.072` vs 对照 `0.076`）和游离 `ANGPTL3`（`A560 = 0.081` vs 对照 `0.091`）均无任何可检测结合**，而对 `ANGPTL3/8` 复合体在 `1.23–100 nM` 即呈强饱和结合（`A560 = 1.042–2.705`）(Balasubramaniam et al., 2022)。

3. **`FACT` — 表位空间拓扑完全分离（N 端 vs C 端）**
   - **LY3475766 结合位点位于 N 端亮氨酸拉链区**：
     - HDX-MS（87% 序列覆盖率，三重复）与负染电镜（negative-stain TEM 2D class averages）表明，`ANGPTL3` 与 `ANGPTL8` 通过 N 端 coiled-coil 结构域（CCD）的亮氨酸拉链基序（`ANGPTL8`: **`L35, L38, L45, L49, L60, L67`**；`ANGPTL3`: **`L40, L46, L50, L51, L53, L57`**）交错组装，使原本掩蔽的序列暴露（HDX 氘代率上升区：`ANGPTL8` **`aa 39–76`**，`ANGPTL3` **`aa 41–85`**）(Balasubramaniam et al., 2022)。
     - 当 `LY3475766` Fab、`GPIHBP1–LPL` 或 `ApoA5` 结合 `ANGPTL3/8` 时，受 HDX 保护的正是同一块 **N 端新表位（`ANGPTL8 aa 39–76` / `ANGPTL3 aa 41–85`）**；重链 CDR3 的 **`W105`** 饱和突变（除 Cys 外 18 种氨基酸替换及 `W105A`）均导致结合丧失，证实 Fab 精确骑跨在 N 端 `ANGPTL3–ANGPTL8` 界面上 (Balasubramaniam et al., 2022)。
     - 注：关于复合体化学计量比，早期文献按 LOGICOIL 建模为 `3:1` 四聚体 (Balasubramaniam et al., 2022)，最新质量光度法（mass photometry）与脉冲 HDX-MS 修正为 **`2:1`（`ANGPTL3:ANGPTL8`）异源三聚体**，但 **N 端 $\alpha$-螺旋作为功能与表位核心的结论完全一致** (Kumari et al., 2025)。
   - **LILRB2 / PirB 在 ANGPTL8 上的结合域位于 C 端**：
     - Li et al. (2023) 在 NASH 巨噬细胞募集研究中全部采用**游离重组 ANGPTL8（`rANGPTL8`）**进行 Co-IP、GST pull-down 与细胞迁移实验。
     - 截短体映射证实 `ANGPTL8` C 端的 CC-like 保守区 **`aa 130–198`** 足以结合 `PirB` 胞外域；进一步分段点突变（Mut1–Mut5）GST pull-down 锁定核心结合区为 **`Mut4 (aa 139–160)`** 与 **`Mut5 (aa 171–193)`** (Li et al., 2023)。
   - **ANGPTL3 组装对 ANGPTL8 C 端的遮蔽效应**：
     - Balasubramaniam et al. (2022) 的 HDX-MS 数据（Fig. 2B）同时测得：当 `ANGPTL8` 与 `ANGPTL3` 形成复合体时，`ANGPTL8` 的 **`aa 77–103`** 与 **`aa 165–190`** 出现显著氘交换下降（即被 `ANGPTL3` 复合体界面掩埋保护）——这恰好直接覆盖了 `PirB` 结合必需的 **`Mut5 (aa 171–193)`**！同时 Li et al. (2023) 也指出 `ANGPTL3` 自身不结合 `LILRB2`。

4. **`MECH` / `HYP` — 综合机理研判（两层场景拆解）**
   - **场景 1：针对游离 ANGPTL8 驱动的 LILRB2 / PirB 结合与巨噬细胞促炎信号（文献实测的生物学形态）**  
     - **结论：`LY3475766` 不能阻断（`FACT` 直接支撑）**。因为 `LY3475766` 对游离人/鼠 `ANGPTL8` 无结合活性（100 nM 下零结合），无法中和血液或肝脏微环境中的游离 `ANGPTL8`。
   - **场景 2：针对已组装的 `ANGPTL3/8` 复合体是否结合 LILRB2 / PirB 及抗体能否空间阻断**  
     - **子判断 2a (`MECH`)**：目前文献并无 `ANGPTL3/8` 复合体直接高亲和力激活 `LILRB2/PirB` 的实验证据；相反，`ANGPTL8` 上负责结合 `PirB` 的核心片段 `aa 171–193` 与 `ANGPTL3/8` 组装受保护界面 `aa 165–190` 高度重合，提示形成 `ANGPTL3/8` 复合体这一步本身就可能通过空间掩埋削弱或阻断 `LILRB2/PirB` 结合。
     - **子判断 2b (`HYP`)**：即便 `ANGPTL3/8` 复合体残存部分 `aa 139–160` 暴露可弱接触 `LILRB2/PirB`，在约 `15–20 nm` 长的棒状 coiled-coil 复合体上，`LY3475766` Fab 锚定在最 **N 端顶帽（`aa 39–76`）**，而 `aa 139–193` 靠近另一端（紧邻 `ANGPTL3` C 端 FLD 球状三聚体端），两者沿螺旋轴相距约 `80–100` 个残基（线性跨度 `~10–12 nm`），**正构空间位阻（steric clash）阻断的可能性很低**（唯有全长 IgG 双臂交联或大尺度构象变构才可能产生间接影响，需计算建模量化几何距离）。

### 2.3 计算实施清单（在 `/das/user/QYJI/druggability` 中执行）
建议新建目录：`/das/user/QYJI/druggability/LY3475766_LILRB2_assessment/`

- [ ] **Step 1 — 序列与专利检索固化 (`scripts/01_curate_sequences.py`)**：
  - 拉取 UniProt 标准序列：人 `ANGPTL8` (`Q6UXH0`)、小鼠 `Angptl8` (`Q8R1L8`)、人 `ANGPTL3` (`Q9Y5C1`)、小鼠 `Angptl3` (`Q9R182`)、人 `LILRB2` (`Q8N423`, D1–D4 胞外 Ig 域)、小鼠 `PirB / Lilrb3` (`P97484`, D1–D6 胞外 Ig 域)，以及 PDB 已解析的人 `LILRB2` 胞外域晶体结构（如 `2GW5` / `4LLA`）和 `ANGPTL3` FLD 结构。
  - 从礼来抗 `ANGPTL3/8` 专利家族（对应 `JP2022514763A` 同族 PCT/US 专利，以重链 CDR3 含 `W105` 为精确指纹）提取 `LY3475766` 的 VH / VL 氨基酸序列；若公开专利存在多个候选克隆，用 `W105` + IgG4 LALA/FALA 特征精确锁定。
- [ ] **Step 2 — Boltz-2 多体系结构预测 (`scripts/02_run_boltz2_complexes.py`)**：
  - 使用本地 `/das/user/QYJI/venvs/boltz-2/bin/boltz`（`BOLTZ_CACHE=/das/user/QYJI/models/boltzgen/.cache`，单卡 A100 `--write_full_pae`）构建并折叠：
    1. **Complex A1/A2（阳性拓扑基准）**：人 `ANGPTL3/8`（`2:1` 异源三聚体，以及对比 `3:1`）+ `LY3475766` Fab（核验 Fab CDR-H3 `W105` 是否落在 N 端 `ANGPTL8 aa 39–76` / `ANGPTL3 aa 41–85` HDX 保护区）。
    2. **Complex B1/B2（游离配体–受体界面）**：游离人 `ANGPTL8` + 人 `LILRB2 (D1–D4)`；游离小鼠 `Angptl8` + 小鼠 `PirB (D1–D6)`（核验预测结合面是否与 Li et al., 2023 的 `Mut4 aa 139–160` / `Mut5 aa 171–193` 一致，并记录 `iptm` / `i_PAE` 免责声明）。
    3. **Complex C（竞争/共结合叠加评估）**：将 `LILRB2` / `PirB` 结合姿态刚体叠合（superpose on `ANGPTL8 aa 130–198`）到 `ANGPTL3/8–Fab` 复合物上，定量计算：
       - `ANGPTL3` 链与 `LILRB2/PirB` 的重原子碰撞数（steric clash count, `< 2.5 Å`）与掩埋表面积（$\Delta\text{SASA}$ on `aa 139–193`）；
       - `LY3475766` Fab 与 `LILRB2/PirB` 之间的最小重原子距离（Å）及质心间距（Å）。
- [ ] **Step 3 — 交付产物与单测 (`scripts/03_build_report.py` + `tests/`)**：
  - 输出结构重叠与表位映射定量 CSV + 自包含英文 HTML 报告（内嵌 3Dmol.js 交互视图 + N 端/C 端表位条带图 + 显式写出 Boltz-2 `iptm` 非亲和力免责声明）+ 同步 CIFS + 给 ZHCO 的精简英文邮件草稿（配 `.txt`）。

---

## 3. Work Order #2：口服小分子 SORT1 抑制剂 VES-001 的脱靶蛋白搜寻（Target Fishing）

### 3.1 原始请求（Verbatim）
- **Subject**: `Request for drug target search of VES-001`
- **Body**:
  > *"Hi Jay, VES-001 is a SORT1 inhibitor and can block the PGRN-SORT1 binding. Could you help me search what other protein this drug can bind besides SORT1?"*

### 3.2 文献与专利调研现状（严格区分 `FACT` / `OBS` / `HYP`）

1. **`FACT` — 药物背景与临床/临床前选择性声称**
   - `VES-001`（`VES001`）由丹麦 Vesper Bio ApS（Anders Nykjær & Mads Kjølby 创立）开发，是首创口服、可穿透血脑屏障的小分子 `SORT1`（sortilin）竞争性抑制剂，用于 `GRN` 单倍体不足导致的额颞叶痴呆（`FTD-GRN`）(Klem et al., 2026)。
   - 其作用机制是占据 sortilin 的十叶 $\beta$-螺旋桨（10-bladed $\beta$-propeller, VPS10p 结构域）配体结合腔（模拟/竞争 `PGRN` C 端羧基尾或 neurotensin C 端结合位点），阻断 `PGRN` 内吞溶酶体降解，同时**不下调神经元表面的 sortilin 蛋白总量**（区别于抗 sortilin 降解型单抗 latozinemab / AL001）(Klem et al., 2026)。
   - Phase 1A（`NCT06226064`，单次剂量爬坡 `10–990 mg`，7 天多次给药 `180 mg QD/BID` 或 `450 mg BID`）证实其具良好脑穿透性与剂量比例 PK，血浆和脑脊液 `PGRN` 峰值分别升高 `+49%` 与 `+18%`。论文摘要明确提到：*"Preclinically, VES001 bound sortilin selectively, showed no effects on other tested targets..."* (Klem et al., 2026)。

2. **`OBS` — 核心工程卡点：精确化学结构（Exact SMILES）公开绑定状态待核实**
   - 临床早研代号 `VES-001` 目前在公开药化主表（截至初步检索）尚未像上市药物那样直接关联单一公开 INN 名称；Vesper Bio 围绕小分子 sortilin 调节剂布局的核心专利包括 **`WO2024089049`**、**`WO2024184471A1`**（*Sortiline modulators*，发明人 Cases-Thomas, Kjølby, Nykjær, Little）和 **`EP4428124A1`**（*Modulators of sortilin activity*，引用先导专利 `WO2021116290A1` / `WO2022238565A2`），此外 Nykjær 课题组早期公开过经典小分子 sortilin 抑制剂工具药 **`AF38469`**（及口服用前体/优化系列）。
   - **合规与质量红线（沿用 `ligand-target-fishing` skill 铁律）**：在未确证 `VES-001` 唯一精确 SMILES 前，绝不能随便抓一个专利实施例谎称为 `VES-001` 本身出脱靶结论。

3. **`MECH` / `HYP` — 基于 SORT1 口袋药效团的先验高危脱靶假设**
   - **第 1 优先级（VPS10p 同源受体家族正构交叉结合）**：人基因组共有 5 个 VPS10p-domain 受体家族成员——**`SORT1` (Sortilin)、`SORL1` (SORLA)、`SORCS1`、`SORCS2`、`SORCS3`**。它们共享高度保守的十叶 $\beta$-螺旋桨神经肽/C-端羧基识别口袋（精氨酸盐桥锚定游离羧酸根）。任何模拟 C-端羧酸药效团的小分子 `SORT1` 抑制剂，其首要机制性脱靶候选正是 `SORL1` 与 `SORCS1/2/3` (`MECH`)。
   - **第 2 优先级（其它识别 C-端游离羧酸/神经肽的小分子口袋 & CNS 口服酸/两性分子常见脱靶）**：
     - 同样结合 Neurotensin C-端（`-Pro-Tyr-Ile-Leu-OH`）的 **`NTSR1` / `NTSR2`**（神经降压素 GPCR 受体，与 sortilin 共享内源性配体 neurotensin C-端识别模体！）（`MECH`）；
     - 若分子带羧酸/四氮唑等阴离子锚头且能入脑：有机阴离子转运体/肽转运体（`OATP`/`OAT`/`PEPT`）及核受体/代谢传感器（如 `PPAR`、`CAR/PXR`）需纳入暴露量兼容筛查（`HYP`）。

### 3.3 计算实施清单（在 `/das/user/QYJI/druggability` 中执行）
建议新建目录：`/das/user/QYJI/druggability/VES001_target_fishing/`（严格复用 `TSPO_assessment` / `ligand-target-fishing` 协议）

- [ ] **Step 0 — Compound Identity Gate（必过门禁）**：
  1. 下载并全文解析 Klem et al. (2026) (*Nat Commun* `10.1038/s41467-026-77638-2` 正文 + Supplementary Information)：
     - 检查是否披露了 `VES001` 的化学结构 / SMILES / 引用专利具体 Example 编号；
     - 提取文中 *"showed no effects on other tested targets"* 对应的临床前 **CEREP / Eurofins SafetyScreen44 或定制同源面板（如 SORLA / SORCS / NTSR1）实测数据与浓度（如 10 µM 抑制率）**，以及大鼠/人体 **PK 参数（$C_{\max}$、血浆蛋白结合率 $f_u$、CSF 浓度）**！这能直接拿到现成的实验实测阴性/阳性靶点集与体内游离暴露基准。
  2. 通过 PubChem / ChEMBL / SureChEMBL API 检索 `VES-001`、`VES001`、以及专利 `WO2021116290` / `WO2022238565` / `WO2024089049` / `WO2024184471` 中的高活性实施例（`SORT1 IC50 < 50 nM`）。
  3. **分支决策**：
     - 若论文/数据库明确唯一结构 → 直接以确证结构立项；
     - 若 `VES-001` 结构仍保密 → 先发一封简短邮件问 ZHCO 手头是否有指定 SMILES（如内部竞争情报提取结构），同时提议以 **「`AF38469`（经典锚点对照）+ Vesper 核心专利最优代表性先导化合物（标注为 Series Representative，非确证 VES-001）」** 执行化学系列级靶点垂钓。
- [ ] **Step 1 — 已知活性与 70% 相似性邻域挖掘 (`scripts/01_chembl_pubchem_mining.py`)**：
  - 跑 ChEMBL `/activity.json` + `/similarity/{id}/70.json` 与 PubChem `assaysummary`；过滤掉非蛋白靶点与 20–100 µM qHTS 噪音带；区分 `"measured inactive"` 与 `"not tested"`。
- [ ] **Step 2 — 结构臂门禁与家族/跨家族口袋对接 (`scripts/02_pocket_gate_docking.py`)**：
  - **Positive Control Gate**：使用人 `SORT1` 共晶结构（如 `3F6K` neurotensin 共晶 / `4PO7` `AF38469` 小分子共晶 / `6X90` 等小分子抑制剂共晶），先做原生共晶配体 redock 门禁（要求 centroid RMSD `< 3.0 Å`，小分子抑制剂得分达标）。
  - **靶点面板构建**：
    - VPS10p 全家族：`SORT1`（正构对照）、`SORL1` (SORLA 实验结构)、`SORCS1`、`SORCS2` (`4PKK` 等)、`SORCS3`；
    - 内源配体交叉受体：`NTSR1`（`4GRV` / `6OS9` neurotensin 口袋）、`NTSR2`；
    - Step 1 相似性邻域浮现出的任何实测活性蛋白口袋。
  - 对通过初筛的候选口袋跑 Vina 3-seed 一致性 + Boltz-2 `properties.affinity` 交叉验证（若近锚点难以区分，再加 `openfe-md` 250 ps 姿态稳定性层）。
- [ ] **Step 3 — 暴露量兼容（Occupancy）与 T1–T4 分级报告 (`scripts/03_tiering_and_report.py` + `tests/`)**：
  - 用 Klem et al. (2026) 披露的人体 Phase 1 血浆与 CSF 暴露量比对实测/预测 $K_i/\text{IC}_{50}$，输出符合 `ligand-target-fishing` 规范的 CSV + 英文自包含 HTML 报告 + 单测校验。

---

## 4. 已核验核心参考文献（Scite Verified）

以下 5 篇核心文献均已通过 `scite` 验证（无撤稿或勘误警告）：

1. Balasubramaniam, D., Schroeder, O., Russell, A. M., Fitchett, J. R., Austin, A. K., Beyer, T. P., Chen, Y. Q., Day, J. W., Ehsani, M., Heng, A. R., Zhen, E. Y., Davies, J., Glaesner, W., Jones, B. E., Siegel, R. W., Qian, Y. W., & Konrad, R. J. (2022). An anti-ANGPTL3/8 antibody decreases circulating triglycerides by binding to a LPL-inhibitory leucine zipper-like motif. *Journal of Lipid Research*, *63*(5), 100198. https://doi.org/10.1016/j.jlr.2022.100198
2. Gaudet, D., Gonciarz, M. D., SHEN, X. Z., Leohr, J. K., Beyer, T. P., Day, J. W., Mullins, G. R., Zhen, Y., Hartley, M., Larouche, M., Konrad, R. J., Bénichou, O., & Ruotolo, G. (2025). Targeting the angiopoietin-like protein 3/8 complex with a monoclonal antibody in patients with mixed hyperlipidemia: a phase 1 trial. *Nature Medicine*, *31*(8), 2632-2639. https://doi.org/10.1038/s41591-025-03830-4
3. Klem, L., Dumas, D., Swift, I. J., Frandsen, S. L., Mikkelsen, D. N., Fensbaek, L., Yavuz, Y., Merton, O., Castricum, J., Prichardt, S., Wynne, G. M., Riisager, A., Schultz, N., Little, P. B., Pedersen, O., Thijssen, E., Nykjær, A., Kremer, P. H. C., & Kjølby, M. (2026). Preclinical and clinical investigation of VES001, an oral small molecule sortilin receptor inhibitor for the treatment of frontotemporal dementia: a first-in-human randomized placebo-controlled phase 1 trial. *Nature Communications*, *17*(1). https://doi.org/10.1038/s41467-026-77638-2
4. Kumari, A., Larsen, S. W. R., Bondesen, S., Qian, Y., Tian, H. D., Walker, S. G., Davies, B. S. J., Remaley, A. T., Young, S. G., Konrad, R. J., Jørgensen, T. J. D., & Ploug, M. (2025). ANGPTL3/8 is an atypical unfoldase that regulates intravascular lipolysis by catalyzing unfolding of lipoprotein lipase. *Proceedings of the National Academy of Sciences*, *122*(12). https://doi.org/10.1073/pnas.2420721122
5. Li, D. P., Huang, L., Kan, R. R., Meng, X. Y., Wang, S. Y., Zou, H. J., Guo, Y. M., Luo, P. Q., Pan, L. M., Xiang, Y. X., Mao, B. B., Xie, Y. Y., Wang, Z. H., Yang, M., He, R., Yang, Y., Liu, Z. L., Xie, J. H., Ma, D. L., . . . Yu, X. F. (2023). LILRB2/PirB mediates macrophage recruitment in fibrogenesis of nonalcoholic steatohepatitis. *Nature Communications*, *14*(1). https://doi.org/10.1038/s41467-023-40183-3
