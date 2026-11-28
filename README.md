# Operational aircraft maintenance routing

Reproducibility materials for *Branching Priorities and Combinatorial Benders Decomposition for the Operational Aircraft Maintenance Routing Problem: A Computational Study* (COMP6704). The objective is to minimize unused pre-maintenance flight minutes for aircraft requiring maintenance. Archived runs and fresh solves are stored separately.

The report names the integrated 0–1 model ILP-Default, ILP-MEF and ILP-MEF-RT. These correspond to Default, P1 and P2 in the existing MILP/ implementation directory and archived run metadata. The strengthened Benders master also uses continuous auxiliary balance variables for VI-4.

## Inspect the reported results

- [Case inventory for Table 3](Cases/index.csv) lists the 12 seven-day synthetic Excel instances, fleet sizes, maintenance requirements and feasible flight connections.
- [Report crosswalk for Tables 4–7](evidence/report_crosswalk.csv) maps each case/method entry to its raw summary. Times use end-to-end wall seconds. Matches compare the objective and time at the displayed two-decimal precision. Repeated baseline entries occur in multiple tables.
- [Run index](evidence/run_index.csv) identifies the source upload, batch, strategy, capacity, validation status, bounds, timing and result directory. Inspect the corresponding folder in [archive](archive) for settings, solver logs, branching orders, progress or iteration CSVs, and saved schedules where available. Convert backslashes in historical result_dir fields to slashes on Unix.
- The archive contains 113 case/strategy records from 36 timestamped batches, including completed time-limited runs, additional capacities, repeat runs and three interrupted records. Interrupted records are diagnostic. Duplicate uploads are consolidated by run ID; incomplete log-only attempts and earlier same-name development instances are excluded. The 84 saved solutions were independently checked using the distributed workbooks and the route validator.
- The updated report gives 3.91 s for M03 ILP-MEF (3.91138 s in the archive). The crosswalk records the earlier draft value of 2.91 s. An optimality-time comparison requires both methods to prove optimality.
- Table 7 specifically uses **Early** delivery under P1 and P2. The corresponding non-Early XL trials are supplementary. A final MP timeout can coexist with a previously validated incumbent; use objective, validation, bound and the iteration history together.

## Environment and quick checks

Use Python 3.9+ compatible with your installed IBM ILOG CPLEX runtime. Install its **licensed full-size Python API** for numerical replays. Archived settings record CPLEX package 22.1.0.0; the included original requirements pin a different CPLEX version (22.2.0.1). To reproduce with an existing licensed installation, keep its CPLEX binding and install the modelling and workbook packages:

```sh
python -m pip install docplex==2.32.264 "openpyxl>=3.1,<4"
python -c "import cplex; print(cplex.Cplex().get_version())"
```

For verification alone, install openpyxl and run from the repository root:

```sh
python verify_cases.py
python verify_results.py
```

The first checks witness schedules and regenerates Cases/index.csv. The second checks coverage, routing, maintenance capacity and objective values of saved solutions; proof status comes from the solver logs and bounds. The optional design/generate_cases.py produces design/cases.json. Solvers read the supplied Excel workbooks directly.

## Reproduce a table entry

```sh
python replay.py 4 M03 P1
python replay.py 5 L01 Enhanced_VI4
python replay.py 6 L03 CB2
python replay.py 7 XL01 XL2
```

Choose a table/case/method combination from the crosswalk. The launcher reads archived parameters, uses the consolidated solver code and writes a new timestamped folder under replays/. Runtime varies with host, CPLEX version and load. Historical batches span several code revisions; the distributed version includes the subsequent stopping and residual-budget fixes. Original evidence remains available for historical results.

| Report method | Entry point | Strategy / branching |
|---|---|---|
| Integrated ILP, Default / MEF / MEF-RT | MILP/main.py | Default / P1 / P2 |
| C&B, C&B+VI | CB/main.py | Strong / Enhanced_VI4, default MP branching |
| C&B+VI+MEF, C&B+VI+MEF-RT | CB_P1/main.py, CB_P2/main.py | Enhanced_VI4, MP P1 / P2; SP default |
| XL combined methods | CB_XL_Early/main.py | Enhanced_VI4_Early; MP_BRANCH P1 / P2 |

To run a batch use e.g. `python CB/main.py`. Set CASES, STRATEGIES, CAPACITIES and solver settings at the top of the corresponding main.py. Basic, Enhanced, Enhanced_ALL and supported Early variants are available in CB as supplementary strategies. P1 prioritizes maintenance-entry arcs. P2 also prioritizes pre-maintenance arcs of aircraft with smaller remaining flight-time allowances. Enhanced_VI4 adds VI-1, VI-2 and VI-4. Early first slices the master solve and sends an integer candidate for SP verification; the iteration file identifies actual handoffs. The SP uses default branching.

The main comparisons use C=1 for S/M, C=2 for L and C=3 for XL; the budgets are 1,800 s for S/M/L and 3,600 s for Table 7. Archived settings are authoritative for individual seeds, thread counts and time limits. Shared model, parser and validator code are in shared/.

## Cite the code

After uploading this directory to GitHub, copy the **commit permalink** (repository URL with /tree/ and the reviewed commit SHA) into the report footnote or end of the abstract. A suitable footnote is “Code, synthetic instances and archived solver results are available at [commit permalink].” The assignment rubric allocates 10% to code readability and reproducibility.
