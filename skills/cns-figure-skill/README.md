# `cns-figure-skill`

> **Status: Beta** (`v2.5.0-beta`) — figure conventions may still change.

A discipline-agnostic AI agent skill covering **all figures across a scientific manuscript** for *Cell*, *Nature*, *Science*, sub-journals, and top conferences through two clearly separated modes:

- **Mode 1 — Conceptual, Mechanism & Architecture Main Figures (`Fig. 1` / Graphical Abstract)**: Target-venue reference routing (defaults to the 3 CNS flagship journals *Cell/Nature/Science*, auto-matches CNS portfolio journals in the live **CNS Paper Figure Gallery**, and falls back to web search for external conferences/journals) + orthogonal **Visual Language (`V1–V3`) × Compositional Topology** routing + **28 curated multi-style CNS palettes** (multi-variant exploration pairs distinct style families with an AI-original palette and asks the user to confirm which palette to lock; unspecified single drafts pick subject-native colors for natural-color subjects such as anatomy or Earth) + optional text-free transparent AI icons (`slice_icon_sheet()`) + master **Frontend HTML/CSS/SVG assembly with the selected local font and embedded preview fallback (`0` Type 3 fonts)**, dual SVG & physical PDF print audits (`audit_svg_html()`, `audit_pdf_print()`), headless Chromium vector `Main.pdf`/`Main.svg`/`Main.png` export (`render_html_to_pdf_png()`), silent lossless `svgBlip` `.pptx` packaging (`package_svg_as_pptx()`), and `python-pptx` mm helpers (`make_cns_pptx()`, `audit_pptx_figure()`) for deep 1:1 native `.pptx` replication (`scripts/cns_fig1_kit.py`).
- **Mode 2 — Data-Driven Results Figures (`Fig. 2–N` / Extended Data)**: Exact physical millimeter geometry, [Arial or Times New Roman](references/text-economy-and-typography.md#2-print-fonts), immutable-once-locked workspace palettes (`ensure_project_palette(..., default_preset="auto", discipline=...)` picking randomly from 28 curated presets when unset, or accepting a subject-native preset/custom dict for natural-color subjects), Visual-Anchor Fork, optional `results` Gallery layout grounding & Composite Density Budget, exact-mm transparent semantic icons (`add_rgba_icon()`), task-native mini-schematics, honest statistical encoding, automated vector/font QA, and `Source_Data/` provenance (`scripts/cns_figure_kit.py`).

Full agent instructions live in [`SKILL.md`](./SKILL.md) and [`references/`](./references/).

## Figure Inspiration

New Mode 1 figures use target-venue benchmarks (skip on minor edits). Mode 2 layout benchmarking is optional. For covered venues use the companion **[CNS Paper Figure Gallery](https://daydayup-xq.github.io/cns-paper-figure-gallery/)** static Agent API (`13,048` published *Cell*, *Nature*, and *Science* figures — `8,270` hero/overview figures and `4,778` results figures) to benchmark hierarchy, density, typography scale, and motif-to-vector balance before drawing — reproducing publication craft, never another paper's content or data.

## Installation

Recommended (from the repository root):

```bash
python3 install.py --skill figure
```

Or copy this directory directly into your agent's skill folder (`~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/config/skills/`, or `~/.cursor/skills/`).

**Dependencies**:
- Core: `pip install matplotlib numpy pillow`
- Mode 1 vector export needs headless Chrome/Edge/Chromium. Install `pymupdf` for PDF font/bounds audits, PNG rasterization and PDF merging. PPTX creation requires `python-pptx`, with LibreOffice (`soffice`) for automated slide comparison. Report missing outputs and skipped checks.

---

## Multi-Model Zero-Context Showcase Gallery

All **26 showcase cases** below (**14 Mode 1** conceptual/mechanism/architecture plates + **12 Mode 2** multi-panel results figures) were built end-to-end by **zero-context agents** reading only `cns-figure-skill` (never viewing `examples/` or the root `README*.md` files). Every case passed deterministic vector, font, bounds, and overlap audits (`ok: true`, `0` warnings, `0` fallback fonts / `type3_count: 0`) at exact physical column widths.

| Model (Provider) | Mode 1 Cases | Mode 2 Cases | Total |
| :--- | :--- | :--- | :---: |
| **`claude-opus-5-5-high`** (Antigravity) | `13` | `R5`, `R8` | 3 |
| **`gpt-6.3-astra`** (Codex) | `14` | `R6`, `R9`, `R11` | 4 |
| **`gemini-4-neon-high`** (Antigravity) | `1–4`, `6–9` | `R7`, `R10`, `R12` | 11 |
| **`gemini-helium-high`** (Antigravity) | `5`, `10–12` | `R1–R4` | 8 |

<sub>Optional text-free transparent visual motifs embedded in Mode 1 Cases <strong>5</strong>, <strong>8</strong>, and <strong>10</strong> were generated via Antigravity <code>image-generator</code> and flood-fill extracted with <code>slice_icon_sheet()</code>. All other plates are pure vector HTML/CSS/SVG (Mode 1) or exact-millimeter Matplotlib (Mode 2).</sub>

Jump to: [Complete Mode 1 Showcase (Cases 1–14) ↓](#complete-mode-1-showcase-cases-114) · [Complete Mode 2 Results Showcase (R1–R12) ↓](#complete-mode-2-results-showcase-r1r12)

---

## Complete Mode 1 Showcase (Cases 1–14)

Every figure below uses Frontend HTML/CSS/SVG + bundled TrueType Helvetica-metric fonts + deterministic SVG & PDF print audits — **zero fabricated numbers**, exact physical column widths, and lossless vector PDF/SVG/PNG outputs.

### Part A — Side-by-Side vs. Original Published Paper Figures (Cases 1–5)

> Original figures remain the copyright of their respective authors/publishers and are shown strictly for side-by-side academic evaluation with full attribution.

#### 1. Gated Attention for Large Language Models (*NeurIPS 2025 Best Paper*, [arXiv:2505.06708](https://arxiv.org/abs/2505.06708))

| Original Paper (Fig. 1) | `cns-figure-skill` Output (`gemini-4-neon-high`, Zero-Context) |
| :---: | :---: |
| ![Gated Attention Original Fig 1](../../examples/fig1_showcase/01_gated_attn_orig.png) | ![Gated Attention cns-figure-skill Output](../../examples/fig1_showcase/01_gated_attn_ours.png) |

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill to design a publication-grade NeurIPS conference Figure 1 (single direct final draft; choose whatever physical column width, aspect ratio, structural framing, and palette best fit this paper's core insight) for the paper text at paper_text/gated_attn_2505_06708.txt ("Gated Attention for Large Language Models: Non-linearity, Sparsity, and Attention-Sink-Free", NeurIPS 2025 Best Paper).
```

</details>

#### 2. Diffusion Language Models Know the Answer Before Decoding (*ICLR 2026 Oral*, [arXiv:2508.19982](https://arxiv.org/abs/2508.19982))

Demonstrates orthogonal **Visual Language × Compositional Topology** diversity on the exact same paper — comparing the paper's method diagram (Fig. 3) against two independent zero-context routes: **V1 Open Technical Linework** and **V2 Paradigm Contrast + Hybrid Verified Teaser**.

| Original Paper (Method Diagram, Fig. 3) | `cns-figure-skill` — V1 Open Technical Linework (`gemini-4-neon-high`) | `cns-figure-skill` — V2 Paradigm Contrast + Hybrid (`gemini-4-neon-high`) |
| :---: | :---: | :---: |
| ![Prophet Original Fig 3](../../examples/fig1_showcase/02_dlm_prophet_orig_fig3.png) | ![Prophet V1 Output](../../examples/fig1_showcase/02_dlm_prophet_ours_v1.png) | ![Prophet V2 Output](../../examples/fig1_showcase/02_dlm_prophet_ours_v2.png) |

<details>
<summary>Prompts used (V1 & V2)</summary>

```text
# Variant 1 (V1 — Open Technical Linework)
Use $cns-figure-skill to design a publication-grade ICLR 2026 Figure 1 (1 direct draft, using Open Technical Linework) for paper_text/2508_19982v5.txt ("Diffusion Language Models Know the Answer Before Decoding", ICLR 2026 Oral).

# Variant 2 (V2 — Paradigm Contrast / Hybrid Teaser)
Use $cns-figure-skill to design a publication-grade ICLR 2026 Figure 1 (1 direct draft, using Paradigm Contrast / Hybrid Teaser — using ONLY real verified numbers from the paper text if including data, zero fabrication) for paper_text/2508_19982v5.txt ("Diffusion Language Models Know the Answer Before Decoding", ICLR 2026 Oral).
```

</details>

#### 3. Q-RAG: Long Context Multi-Step Retrieval (*ICLR 2026 Oral*, [arXiv:2511.07328](https://arxiv.org/abs/2511.07328))

| Original Paper (Fig. 1) | `cns-figure-skill` Output (`gemini-4-neon-high`, Zero-Context) |
| :---: | :---: |
| ![Q-RAG Original Fig 1](../../examples/fig1_showcase/03_qrag_orig.png) | ![Q-RAG cns-figure-skill Output](../../examples/fig1_showcase/03_qrag_ours.png) |

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill to design a publication-grade ICLR / NeurIPS top-conference Figure 1 (single direct final draft, 170 mm width) for paper_text/qrag_2511_07328_text.txt ("Q-RAG: Long Context Multi-Step Retrieval via Value-Based Embedder Training", ICLR 2026 Oral).
```

</details>

#### 4. Spatially-Grounded Long Video Generation with Self Geometry Forcing ([arXiv:2612.21014](https://arxiv.org/abs/2612.21014))

*(Original paper Fig. 1 is a video-frame teaser; shown alongside the paper's architecture framework counterpart, Fig. 2.)*

| Original Paper (Framework Overview, Fig. 2) | `cns-figure-skill` Output (`gemini-4-neon-high`, Zero-Context) |
| :---: | :---: |
| ![Self Geometry Forcing Original Fig 2](../../examples/fig1_showcase/04_self_geom_orig_fig2.png) | ![Self Geometry Forcing cns-figure-skill Output](../../examples/fig1_showcase/04_self_geom_ours.png) |

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill to design a publication-grade CVPR / ICLR conference Figure 1 (single direct final draft; choose whatever physical column width, aspect ratio, structural framing, and palette best fit this paper's core architecture) for paper_text/2612_21014v1.txt ("Spatially-Grounded Long Video Generation with Self Geometry Forcing").
```

</details>

#### 5. Bridge RNAs Direct Programmable Recombination (*Nature* 2024, [10.1038/s41586-024-07552-4](https://doi.org/10.1038/s41586-024-07552-4))

*(The published Nature Fig. 1 mixes mechanism with empirical phylogenetic & binding assays; our prompt tested a **pure conceptual / zero-fabrication** Fig. 1 from mechanism text alone, combining vector base-pairing geometry with text-free transparent molecular icons.)*

| Original Paper (*Nature* Fig. 1, Open Access CC-BY) | `cns-figure-skill` Output (`gemini-helium-high` + `image-generator` icons, 183 mm) |
| :---: | :---: |
| ![Bridge RNA Original Fig 1](../../examples/fig1_showcase/05_bridge_rna_orig.png) | ![Bridge RNA cns-figure-skill Output](../../examples/fig1_showcase/05_bridge_rna_ours.png) |

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill to design a flagship Nature Figure 1 (183 mm double-column, pure conceptual/mechanistic — NO experimental data provided, zero fabrication) for "Bridge RNAs direct programmable recombination of target and donor DNA" (IS110 family recombinase):
1. Natural IS110 mobile element (LE/RE flanking a 2-nt CT core, recombinase + non-coding bridge RNA expressed upon circularization).
2. Bispecific dual-loop Bridge RNA base-pairing: Target-binding loop (TBL: LTG/RTG -> Target LT/RT) and Donor-binding loop (DBL: LDG/RDG -> Donor LD/RD) flanking matching 2-nt cores.
3. Three scarless zero-DSB programmable genome rearrangements: Insertion, Excision, and Inversion.
```

</details>

---

### Part B — Cross-Disciplinary & Multi-Model Conceptual Benchmarks (Cases 6–14)

#### 13. Quantum Hardware — Modular Cryogenic Quantum Interconnect via Microwave-to-Optical Transduction (*Nature*, `183 mm` · pure vector SVG · bespoke `cryo_slate_copper_teal` · **`claude-opus-5-5-high`**)

Dilution-refrigerator cross-section (`300 K → 4 K → 100 mK → 10 mK`) with mixing-chamber qubit/transducer inset and room-temperature fiber link (`a`), `LiNbO₃` micro-ring electro-optic transducer with energy-conservation diagram `ω_o = ω_p + ω_m` (`b`), and heralded remote Bell-state `|Ψ⁺⟩` entanglement protocol with `50:50` beam splitter and `D₁/D₂` detectors (`c`). Pure editorial vector HTML/SVG (`image_count=0`, `type3_count=0`).

![Modular Cryogenic Quantum Interconnect](../../examples/fig1_showcase/13_quantum_interconnect_opus55.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 1) to build 1 direct draft of a flagship Nature Figure 1 (183 mm double-column, lowercase bold a, b, c, pure editorial vector HTML/CSS + inline SVG, zero raster, strictly conceptual — zero fabricated curves or numeric ticks) for "Modular Cryogenic Quantum Interconnect via Microwave-to-Optical Transduction":
- Panel a: Cross-sectional dilution refrigerator cryostat (300 K flange -> 4 K stage -> 100 mK still -> 10 mK mixing chamber) housing a superconducting transmon qubit chip coupled via microwave resonator to an electro-optic transducer linked by room-temperature optical fiber to a remote cryostat node.
- Panel b: Zoom-in schematic of the electro-optic microwave-to-optical transducer cavity (omega_m microwave drive + optical pump omega_p -> optical sideband omega_o = omega_p + omega_m in a lithium niobate micro-ring / photonic cavity, bidirectional conversion).
- Panel c: Heralded remote entanglement protocol (two distant cryogenic nodes emit frequency-matched optical photons into a central 50:50 beam splitter and single-photon detectors D1/D2 to herald a remote Bell state |Psi+>).
```

</details>

#### 14. Photobiocatalysis — Artificial Leaf Z-Scheme Hydrogel Reactor (*Science*, `180 mm` · pure vector SVG · bespoke `chlorophyll_solar` · **`gpt-6.3-astra`**)

Leaf-venation cutaway zooming into an isometric four-layer hydrogel reactor (`Water channel`, `BiVO₄ / OEC` photoanode, proton-exchange membrane, biocatalytic photocathode; `A`), Z-scheme electron-relay diagram with balanced half-reaction `CO₂ + 2 H⁺ + 2 e⁻ → HCOO⁻ + H⁺` (`Conceptual / not to scale`; `B`), and mesoporous scaffold confining immobilized FDH with oxygen-shielded active site (`C`). Pure vector HTML/SVG (`image_count=0`, `type3_count=0`).

![Artificial Leaf Z-Scheme Photobiocatalysis](../../examples/fig1_showcase/14_artificial_leaf_gpt63.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 1) to build 1 direct draft of a Science Figure 1 (180 mm double-column, uppercase bold A, B, C, pure vector HTML/CSS + inline SVG, zero raster, strictly conceptual — zero fabricated curves or numeric ticks) for "Artificial Leaf Z-Scheme Photobiocatalytic Hydrogel Reactor":
- Panel A: Leaf-inspired isometric layered hydrogel reactor (water channel, BiVO4/OEC photoanode, proton-exchange membrane, biocatalytic photocathode) driven by sunlight.
- Panel B: Z-scheme electron relay from H2O/OEC through BiVO4/PSII and Photosystem I to NADPH/MV electron shuttle and immobilized FDH reducing CO2 to formate.
- Panel C: Cross-section of a mesoporous scaffold confining immobilized FDH to protect its oxygen-sensitive active site.
```

</details>

#### 6–9. Cross-Disciplinary Zero-Data Benchmarks (`gemini-4-neon-high`)

| 6. Earth & Ocean Science (*Science*, `180 mm` · `gemini-4-neon-high`) | 7. Condensed Matter Physics (*Nature*, `183 mm` · `gemini-4-neon-high`) |
| :---: | :---: |
| ![Deep-Ocean Carbon Pump](../../examples/fig1_showcase/06_earth_science_ours.png) | ![MATBG Moire Physics](../../examples/fig1_showcase/07_physics_matbg_ours.png) |

| 8. Neuroscience & Microbiome (*Cell*, `174 mm` · `gemini-4-neon-high` + `image-generator` icons) | 9. Verifiable Test-Time Reasoning (*NeurIPS/ICML*, `170 mm` · `gemini-4-neon-high`) |
| :---: | :---: |
| ![Gut-Brain Axis](../../examples/fig1_showcase/08_cell_gutbrain_ours.png) | ![LSR-Search Architecture](../../examples/fig1_showcase/09_ai_lsr_search_ours.png) |

<details>
<summary>Prompts used for Cases 6–9</summary>

```text
# 6. Earth & Ocean Science (Science, 180 mm)
Use $cns-figure-skill to design a publication-grade Science Figure 1 (180 mm double-column, uppercase bold A, B, C, 1 direct draft — strictly mechanistic/conceptual, zero fabricated numbers) for:
"Deep-Ocean Biological Carbon Pump & Mineral-Ballast Export Under Stratification":
- Surface euphotic zone: phytoplankton fix dissolved CO2 into POC; coccolithophores (CaCO3) and diatoms (opal) provide mineral ballast.
- Twilight zone (100-1000 m): heterotrophic bacteria & zooplankton remineralize unprotected aggregates (shallow DIC recycling), while ballasted aggregates transit fast through the oxycline into the bathypelagic (>1000 m) for centennial-millennial sequestration.
- Warming & stratification perturbation: stronger pycnocline reduces winter nutrient mixing, shifts community to smaller picophytoplankton with less ballast, and shoals remineralization depth.

# 7. Condensed Matter Physics (Nature, 183 mm)
Use $cns-figure-skill to design a Nature Figure 1 (183 mm double-column, lowercase bold a, b, c, pure vector SVG — zero fabricated data) for:
"Magic-Angle Twisted Bilayer Graphene (MATBG): Moire Superlattice, Flat Bands & Dual-Gate Tunable Correlated Phases" covering moire superlattice geometry (theta ~ 1.1 deg, AA/AB/BA domains), Brillouin zone folding into flat bands separated by gaps Delta from remote bands, and the dual-gate hBN/graphite Hall-bar cross-section.

# 8. Neuroscience & Microbiome (Cell, 174 mm)
Use $cns-figure-skill to design a Cell Figure 1 (174 mm double-column, uppercase bold A, B, C, embedding text-free transparent RGBA biological icons — zero fabricated data) for:
"Gut-Brain Vagus Nerve Microbiome-Metabolite Axis in Neuroinflammation" covering gut lumen SCFAs/indoles & tight-junction barrier vs. dysbiosis/LPS translocation, dual ascending vagal-afferent and humoral routes to the CNS, and homeostatic vs. reactive microglia states.

# 9. Verifiable Test-Time Reasoning (NeurIPS / ICML, 170 mm)
Use $cns-figure-skill to design a NeurIPS/ICML conference Figure 1 (170 mm width, pure editorial vector SVG — zero fabricated benchmarks) for:
"Sparse Latent-Routed Tree Search (LSR-Search) for Verifiable Test-Time Reasoning" depicting problem encoding into latent reasoning state z_t, top-k sparse expert router g(z_t) = Softmax(TopK(W_g z_t)), and iterative tree expansion with step-level process verifier pruning.
```

</details>

#### 10–12. Illustrated V3 Plate & Subject-Intrinsic Natural-Color Plates (`gemini-helium-high`)

##### 10. Earth & Climate — Global Ocean–Atmosphere–Cryosphere Tipping Cascade (*Science*, `180 mm` · V3 Illustrated Plate, AI-original `boreal_canopy` · `gemini-helium-high` + `image-generator` motifs)

![Earth Tipping Cascade Final V3 Plate](../../examples/fig1_showcase/10_earth_tipping_v3_ours.png)

| 11. Physiology & Metabolism — Gut–Liver–Brain Vagal Axis (*Nature*, `183 mm` · pure vector SVG, natural anatomical colors) | 12. Chemistry & Catalysis — Tandem Cu–Ag CO₂ Electrocatalysis (*Nature*, `183 mm` · pure vector SVG, metallic Cu/Ag & conceptual reaction profile) |
| :---: | :---: |
| ![Gut-Liver-Brain Vagal Axis](../../examples/fig1_showcase/11_anatomy_gut_liver_brain_ours.png) | ![Tandem Cu-Ag Electrocatalysis](../../examples/fig1_showcase/12_electrocatalysis_cu_ag_ours.png) |

<details>
<summary>Prompts used for Cases 10–12</summary>

```text
# 10. Earth Tipping Cascade (Science, 180 mm — 2-variant exploration gate)
Use $cns-figure-skill to explore 2 distinct conceptual Figure 1 variants for Science (180 mm double-column, pure conceptual — zero fabricated numbers):
"Global Ocean-Atmosphere-Cryosphere Tipping Cascade under Arctic Sea-Ice Loss":
(1) Arctic sea-ice albedo retreat & Greenland meltwater freshening, (2) AMOC weakening meridional overturning transect, (3) southward ITCZ shift, and (4) Amazon canopy dieback/fire carbon feedback closing back to Arctic warming.
Keep figures_final/palette.json unlocked until I confirm the chosen variant and palette.

# 11. Gut-Liver-Brain Vagal Axis (Nature, 183 mm — subject-native anatomical colors)
Use $cns-figure-skill to design a single direct draft Nature Figure 1 (183 mm double-column, lowercase bold a, b, pure vector SVG — zero fabricated data) for:
"Vagus-nerve-mediated gut-liver-brain metabolic axis controlling hepatic gluconeogenesis" covering portal GLP-1/lipid delivery, vagal afferent/NTS/DMV parasympathetic relay, and hepatocyte p-AMPK -> ACC/malonyl-CoA/CPT1 beta-oxidation in parallel with nuclear PEPCK (PCK1) / G6Pase (G6PC) suppression.

# 12. Tandem Cu-Ag CO2 Electrocatalysis (Nature, 183 mm — pure vector SVG)
Use $cns-figure-skill to design a Nature Figure 1 (183 mm double-column, lowercase bold a, b, pure vector SVG — zero fabricated data) for:
"Tandem Cu-Ag Electrocatalytic CO2-to-C2H4 Cascade" depicting Ag nanoparticle CO2 -> *CO activation, interfacial *CO spillover to stepped Cu facets for *OCCO coupling to C2H4, and a qualitative (not-to-scale) free-energy reaction sketch comparing isolated Cu vs. tandem Cu-Ag.
```

</details>

---

## Complete Mode 2 Results Showcase (R1–R12)

Every multi-panel results figure below was built end-to-end using **`cns_figure_kit.py`** (exact-millimeter Matplotlib, bundled TrueType `Nimbus Sans`, verified `Source_Data/` CSV loading, deterministic `export_and_audit(strict=True)` returning `ok: true`, `0` overlaps, `0` fallback fonts, and `0` warnings) across **4 journal presets** (*Nature* `183 mm`, *Cell* `174 mm`, *Science* `180 mm`, *ICLR* `170 mm`), **4 frontier models**, and **11 distinct curated palettes**.

> **Synthetic demonstration data.** To showcase Mode 2 layout craft, statistical annotation, and cross-figure palette continuity without redistributing third-party experimental datasets, every curve, dot, matrix, and statistic below is computed and loaded strictly from deterministic synthetic CSVs written to `Source_Data/` (zero hard-coded plot arrays).

#### R1. Materials & AI4Science — Out-of-Family Crystal Transfer Benchmark (*Nature*, `183 mm` · Anchor A Hero · `sapphire_amber` + ortho `cns_ortho_seq_teal` · `gemini-helium-high`)

Borderless out-of-family holdout-split mini-schematic (`a`), 7-model raw-fold dot-and-CI benchmark (`b`), orthogonal sequential-teal `6 × 6` transfer-MAE heatmap (`c`), and **Anchor A Hero** parity + residual scatter with marginal stacked histogram (`d`).

![GeoDiff-3D Nature Mode 2 Composite](../../examples/results_showcase/r01_materials_geodiff_nature.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Nature double-column Figure 2 (183 mm, lowercase bold a-d, locked sapphire_amber palette with orthogonal sequential teal heatmap) from synthetic Source_Data CSVs for "Zero-shot cross-family crystal property prediction by GeoDiff-3D":
(a) borderless out-of-family holdout-split mini-schematic (4 training families vs. held-out Perovskites & MOFs),
(b) 7-model formation-energy R^2 benchmark (n = 12 folds/model, raw points + mean ± SD + paired t P vs. EquiformerV2),
(c) 6x6 pairwise transfer MAE heatmap using orthogonal cns_ortho_seq_teal,
(d) Hero held-out parity scatter (n = 240 crystals) with ±MAE band, residual subplot, and marginal stacked histogram.
```

</details>

#### R2. Biomedical & Clinical Oncology — Anti-PD-1 Response & Progression-Free Survival (*Cell*, `174 mm` · Morandi Editorial · `moss_star_islet` · `gemini-helium-high`)

Borderless clinical sampling & therapy timeline (`A`), paired responder vs. non-responder CD8+ effector half-violins with patient trajectories and exact two-sided Wilcoxon `P` (`B`), collision-free differential expression volcano plot (`C`), and stepped Kaplan–Meier PFS curves with Greenwood 95% CI bands, Cox HR, log-rank `P`, and aligned `No. at risk` strip (`D`).

![Clinical Oncology Cell Mode 2 Composite](../../examples/results_showcase/r02_clinical_oncology_cell.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Cell double-column Figure 2 (174 mm, uppercase bold A-D, locked Morandi palette moss_star_islet) from synthetic Source_Data CSVs:
(A) compact borderless clinical sampling & anti-PD-1 response timeline (no boxed cards),
(B) paired Baseline vs. Week-4 CD8+ effector score shift (n = 14 Responders + n = 14 Non-responders, half-violins + raw paired trajectories + exact two-sided Wilcoxon signed-rank P),
(C) differential expression volcano plot (n = 1,200 genes, FDR = 0.05 & |log2FC| = 1 dashed lines, 6 collision-free markers),
(D) Kaplan-Meier PFS curves (High n = 48 vs. Low n = 46, Greenwood 95% CI, censored ticks, Cox HR, log-rank P, aligned No. at risk micro-table).
```

</details>

#### R3. Earth & Climate Physics — Multi-Basin Ocean Warming & Depth Anomaly (*Science*, `180 mm` · Anchor B Small-Multiples · `cobalt_flame` · `gemini-helium-high`)

**Anchor B (Homogeneous `2 × 3` Small-Multiple Grid)** with identical subplot dimensions, shared y-axis bounds, dashed zero and `2020` divider lines, collapsed interior ticks, and one shared perimeter legend (`A`), paired with a `0 °C`-centered diverging `6 × 5` basin-by-depth temperature-anomaly matrix rendered via `make_palette_diverging_cmap()` (`TwoSlopeNorm`) and a slim height-matched colorbar (`B`).

![Ocean Warming Science Mode 2 Anchor B](../../examples/results_showcase/r03_climate_basins_science.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Science double-column Figure 3 (180 mm, uppercase bold A-B, locked diverging palette cobalt_flame) from synthetic Source_Data CSVs:
(A) Anchor B homogeneous 2x3 small-multiple grid of 6 ocean basins (1980-2100 OHC anomaly, SSP2-4.5 vs. SSP5-8.5, n = 12 ensemble mean ± 95% CI, shared y-axis, collapsed interior ticks, single shared perimeter legend),
(B) 6x5 late-century basin-by-depth temperature-anomaly diverging matrix centered at 0 C via make_palette_diverging_cmap(pal) and TwoSlopeNorm with a slim height-matched colorbar.
```

</details>

#### R4. Cross-Figure Palette Continuity & Honest Missing Data — Mode 1 Fig. 1 → Mode 2 Fig. 2 (*ICLR*, `170 mm` · Single Locked `coral_slate` · `gemini-helium-high`)

One `figures_final/palette.json` locked during **Mode 1 HTML/SVG Fig. 1** is automatically inherited by **Mode 2 Matplotlib Fig. 2**, keeping every method's exact hue identical across figures. `Dense Transformer` terminates honestly at `64k` with an explicit `OOM (no data)` callout instead of bridging or imputing missing `128k` points (`NaN`).

| Fig. 1 — Mode 1 Hybrid Architecture & Teaser (HTML/SVG, locks `palette.json`) | Fig. 2 — Mode 2 Throughput & Peak GPU Memory (Matplotlib, inherits `palette.json` + honest OOM break) |
| :---: | :---: |
| ![SR-SSM ICLR Fig 1 Hybrid](../../examples/results_showcase/r04_iclr_srssm_fig1_hybrid.png) | ![SR-SSM ICLR Fig 2 Results](../../examples/results_showcase/r04_iclr_srssm_fig2_results.png) |

<details>
<summary>Prompts used (Fig. 1 → Fig. 2)</summary>

```text
# Step 1 — Mode 1 Fig. 1 (ICLR, 170 mm, locks figures_final/palette.json as coral_slate)
Use $cns-figure-skill to build an ICLR 170 mm hybrid Figure 1 for SR-SSM combining (a) the dual-path token-router / sparse-attention / selective-SSM architecture schematic and (b) a verified 128k LongBench accuracy & relative FLOPs teaser (from synthetic Source_Data).

# Step 2 — Mode 2 Fig. 2 (inherits the exact locked coral_slate palette)
Use $cns-figure-skill (Mode 2) to plot ICLR 170 mm Figure 2 (inference throughput and peak GPU memory across 4k-128k context, n = 5 runs/length) reusing figures_final/palette.json unchanged. Keep Dense Transformer 128k strictly NaN (OOM) — never bridge or impute the missing point.
```

</details>

#### R5. Single-Cell Transcriptomics — Atlas UMAP, Marker DotPlot, Cohort Composition & Myeloid Pseudotime (*Nature*, `183 mm` · `phylogeny_jewel` + ortho indigo · **`claude-opus-5-5-high`**)

2,100-cell UMAP with direct white-haloed centroid labels and corner L-shaped mini-axes (`a`), `7 × 10` marker dot plot with color-coded row chips, dot-area `% expressed` key, and orthogonal indigo `add_slim_colorbar` (`b`), alluvial-linked stacked cohort composition bars paired with patient-level Macrophage & Fibroblast box/strip plots (`n = 8` vs `n = 10`, exact two-sided Mann–Whitney `P = 4.6 × 10⁻⁵`; `c`), and myeloid pseudotime curves (`mean ± 95% CI`) with crossing guides and cell-density histogram track (`d`).

![Single-Cell Atlas Nature Mode 2 Composite](../../examples/results_showcase/r05_scrna_atlas_nature_opus55.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Nature double-column Figure 2 (183 mm, lowercase bold a-d, locked phylogeny_jewel palette) from deterministic synthetic single-cell Source_Data CSVs:
(a) Hero UMAP (n = 2,100 cells, 7 cell types, direct centroid labels, compact corner L-shaped mini-axes),
(b) 7x10 marker dot plot (area = % expressed, color = get_orthogonal_cmap(pal) mean z, italic gene labels, aligned size key + slim colorbar),
(c) Healthy (n = 8) vs. Fibrosis (n = 10) stacked composition bars paired with patient-level strip/box comparisons (exact two-sided Mann-Whitney P),
(d) 3 myeloid pseudotime program trajectories (mean ± 95% CI, n = 420 cells) with crossing cues and cell-density track.
```

</details>

#### R6. Solid-State Battery Electrochemistry — Rate Capability, Cycling, Nyquist EIS & Ragone (*Science*, `180 mm` · `harbor_olive` · **`gpt-6.3-astra`**)

Multi-rate charge/discharge voltage profiles (`0.2–5 C`; `A`), split-axis 500-cycle Coulombic efficiency & capacity-retention curves with replicate dots and shaded dispersion (`B`), equal-aspect Nyquist impedance spectra with high-frequency zoom inset (`C`), and log–log Ragone energy–power plot with iso-time guide lines and explicit `Synthetic demonstration` label (`D`).

![Solid-State Battery Science Mode 2 Composite](../../examples/results_showcase/r06_battery_echem_science_gpt63.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Science double-column Figure 2 (180 mm, uppercase bold A-D, locked harbor_olive palette) from deterministic synthetic solid-state battery Source_Data CSVs:
(A) multi-rate charge/discharge voltage profiles (0.2 C, 1 C, 3 C, 5 C; F-interphase vs. Baseline 1 C),
(B) split-axis 500-cycle stability showing Coulombic efficiency (top) and specific capacity retention (bottom) with raw replicate scatter and bands,
(C) equal-aspect Nyquist EIS spectra (pristine, F-interphase 500 cyc, baseline 500 cyc) with high-frequency inset,
(D) log-log Ragone energy vs. power comparison with iso-time lines (1 h, 10 min, 1 min) clearly marked as synthetic demonstration.
```

</details>

#### R7. Machine Learning — Compute-Optimal Scaling Laws, Pareto Frontier & Ablation Waterfall (*ICLR*, `170 mm` · `okabe_ito_cns` · **`gemini-4-neon-high`**)

Log–log power-law scaling fits (`1e19–1e23` FLOPs, `n = 3` seeds, bootstrap bands) with `11.9×` iso-loss compute-efficiency callout (`a`), accuracy–latency Pareto frontier with parameter-area bubble key (`b`), and broken-axis (`0 // 58–74%`) stepwise ablation waterfall with `n = 5` paired seed dots and 95% bootstrap CI (`Cumulative Δ = +9.2 pp`, `P < 10⁻⁴`; `c`).

![Scaling Laws Pareto and Ablations ICLR Mode 2 Composite](../../examples/results_showcase/r07_scaling_pareto_iclr_neon.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 2) to build an ICLR double-column Figure 3 (170 mm, lowercase bold (a)-(c), locked colorblind-safe okabe_ito_cns palette) from deterministic synthetic Source_Data CSVs:
(a) log-log compute-optimal scaling laws (4 architectures x 8 FLOPs budgets x n = 3 seeds, OLS power-law fits + bootstrap bands + iso-loss efficiency callout),
(b) accuracy-latency Pareto frontier (14 checkpoints, 1B-70B active params encoded by bubble area with reference key),
(c) wide broken-axis stepwise ablation waterfall (n = 5 paired seeds + 95% bootstrap CI + paired t-test cumulative delta).
```

</details>

#### R8. Systems Neuroscience — Delayed-Response Dynamics, PCA State Space & Cross-Temporal Decoding (*Cell*, `174 mm` · `dusk_plum_peach` + ortho teal · **`claude-opus-5-5-high`**)

Borderless delayed-response task timeline (`A`), stacked 20+20-trial single-neuron spike raster aligned with population PSTH (`n = 48` neurons, `mean ± s.e.m.`) over shared peach epoch shading (`B`), low-dimensional PCA trajectories with directional arrowheads and `Cue/Delay/Go` markers (`C`), and `26 × 26` cross-temporal choice decoding matrix with orthogonal teal colorbar and permutation-corrected `P < 0.01` contour (`D`).

![Neural Dynamics and Cross-Temporal Decoding Cell Mode 2 Composite](../../examples/results_showcase/r08_neuro_dynamics_cell_opus55.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Cell double-column Figure 2 (174 mm, uppercase bold A-D, locked Morandi palette dusk_plum_peach) from deterministic synthetic systems-neuroscience Source_Data CSVs:
(A) compact borderless delayed-response trial timeline (Fixation -> Cue 0.5 s -> Memory delay 1.3 s -> Go / Choice),
(B) stacked single-neuron spike raster (20 trials x Left/Right) sharing exact time axis with population PSTH (mean ± s.e.m., n = 48 neurons),
(C) low-D PCA neural trajectories (PC1 vs. PC2) with directional arrowheads and epoch markers,
(D) 26x26 cross-temporal choice decoding matrix using get_orthogonal_cmap(pal), epoch lines, P < 0.01 contour, and slim colorbar.
```

</details>

#### R9. Protein Engineering — DMS Landscape, Stability Prediction & Enzyme Kinetics (*Nature*, `183 mm` · `abyssal_teal` + ortho diverging · **`gpt-6.3-astra`**)

Borderless pure-vector screening workflow micro-schematic (`a`), `20 × 18` active-site deep mutational scanning enrichment matrix with `α1 / loop / β2` secondary-structure strip, wild-type dots, and orthogonal diverging colorbar (`b`), predicted vs. measured `ΔΔG` scatter (`n = 180`, Pearson `r = 0.860`, Spearman `ρ = 0.851`, top designs labeled; `c`), and Michaelis–Menten steady-state saturation curves with `n = 4` replicates and aligned `k_cat/K_M` fold-change column (`9.6×`, `8.0×`, `6.5× WT`; `d`).

![Protein DMS and Enzyme Kinetics Nature Mode 2 Composite](../../examples/results_showcase/r09_protein_dms_nature_gpt63.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Nature double-column Figure 2 (183 mm, lowercase bold a-d, locked abyssal_teal palette) from deterministic synthetic protein-engineering Source_Data CSVs:
(a) compact borderless screening workflow micro-schematic (Variant library -> Cell-free expression -> Microfluidic sort -> Deep sequencing),
(b) 20x18 DMS enrichment heatmap with orthogonal diverging colormap centered at 0, wild-type dots, and secondary-structure header bar,
(c) predicted vs. measured stability scatter (n = 180 variants, Pearson r & Spearman rho, non-overlapping top-design labels),
(d) Michaelis-Menten kinetics curves (WT + Des-1..3, n = 4 technical replicates, fitted k_cat/K_M fold-change column).
```

</details>

#### R10. Spatial Proteomics & Multi-Omics — Volcano, Signature Heatmap, TME Map & Hallmark Enrichment (*Cell*, `174 mm` · `cobalt_flame` + ortho teal · **`gemini-4-neon-high`**)

Differential proteome volcano (`1,450` proteins, 8 white-haloed biomarkers; `A`), block-structured `16 × 24` response signature heatmap with aligned cohort bar (`B`), `500 × 500 µm` single-cell spatial tumor microenvironment map with kernel-derived `Core` / `Invasive margin` contour and `100 µm` scale bar (`C`), and bidirectional Hallmark pathway lollipop chart encoding gene count via marker size and `−log₁₀(FDR)` via an aligned orthogonal teal colorbar (`D`).

![Spatial Proteomics Cell Mode 2 Composite](../../examples/results_showcase/r10_spatial_omics_cell_neon.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Cell double-column Figure 3 (174 mm, uppercase bold A-D, locked diverging palette cobalt_flame) from deterministic synthetic spatial-proteomics Source_Data CSVs:
(A) differential proteome volcano (1,450 proteins, FDR = 0.05 & |log2FC| = 1 guides, 8 collision-free biomarkers),
(B) 16x24 response signature Z-score heatmap (Responder n = 12 vs. Non-responder n = 12) with top cohort bar and slim colorbar,
(C) 500x500 um spatial tissue neighborhood map (n = 1,100 cells, Core vs. Invasive margin contour, 100 um scale bar),
(D) bidirectional Hallmark pathway enrichment lollipop chart (NES, gene-count size key, aligned orthogonal sequential -log10(FDR) colorbar).
```

</details>

#### R11. Quantum Condensed Matter — Electronic Phase Diagram, Resistive Transition, STS & `B_c2` (*Science*, `180 mm` · `iris_rose` + ortho teal · **`gpt-6.3-astra`**)

2D electronic phase diagram (`log₁₀(R_xx / Ω)`) with orthogonal deep-teal colorbar, phase boundaries, and optimal-doping crosshair (`A`), `R_xx(T)` curves across 5 densities with low-`T` `R_xx/R_N` inset marking `T_c = 2.4 K` (`B`), offset scanning tunneling conductance `dI/dV(V)` waterfall (`0.3–3.8 K`) with `±Δ/e` guides (`C`), and upper critical perpendicular magnetic field `B_c2(T)` with cooldown scatter and Ginzburg–Landau linear fit (`ξ_GL = 19.9 nm`, 95% CI band; `D`).

![Quantum Phase Diagram and Tunneling Spectroscopy Science Mode 2 Composite](../../examples/results_showcase/r11_quantum_phase_science_gpt63.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Science double-column Figure 2 (180 mm, uppercase bold A-D, locked iris_rose palette) from deterministic synthetic condensed-matter Source_Data CSVs:
(A) 2D electronic phase diagram (carrier density vs. displacement field, orthogonal sequential colormap, SC/correlated insulator/strange metal/Fermi liquid boundaries),
(B) R_xx(T) curves at 5 densities with low-T inset highlighting T_c = 2.4 K (50% R_N),
(C) offset dI/dV(V) tunneling spectroscopy waterfall (0.3-3.8 K) with ±Delta/e gap guides,
(D) perpendicular upper critical field B_c2(T) with 3-cooldown scatter, GL linear fit, 95% CI band, and fitted coherence length xi_GL.
```

</details>

#### R12. Multi-Cohort Microbiome Meta-Analysis — PCoA, Forest Plot, Correlation Matrix & External ROC (*Nature*, `183 mm` · `twilight_terracotta` · **`gemini-4-neon-high`**)

Beta-diversity PCoA (`n = 360`) with 95% confidence ellipses, marginal density sub-axes, and PERMANOVA annotation (`a`), 3-cohort random-effects forest meta-analysis across 10 italic signature species with aligned `I²` and `q` summary columns (`b`), `10 × 7` partial Spearman microbe–metabolite heatmap using `twilight_terracotta` diverging stops and FDR stars (`c`), and held-out external validation ROC curves (`Val-A + Val-B`, `n = 240`) with shaded 95% CI ribbons (`Combined AUROC = 0.89`; `d`).

![Multi-Cohort Microbiome Meta-Analysis Nature Mode 2 Composite](../../examples/results_showcase/r12_microbiome_meta_nature_neon.png)

<details>
<summary>Prompt used</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Nature double-column Figure 3 (183 mm, lowercase bold a-d, locked twilight_terracotta palette) from deterministic synthetic multi-cohort microbiome Source_Data CSVs:
(a) beta-diversity PCoA (n = 360, Control vs. Case 95% ellipses, top & right marginal densities, PERMANOVA R^2 & P),
(b) 10-species 3-cohort forest meta-analysis (pooled SMD ± 95% CI diamonds + right-aligned I^2 and q columns),
(c) 10x7 partial Spearman microbe-metabolite correlation heatmap with diverging stops, FDR significance stars, and slim colorbar,
(d) external cohort validation ROC curves (Combined, Microbiome, Metabolome) with 95% CI ribbons and computed AUROC.
```

</details>
