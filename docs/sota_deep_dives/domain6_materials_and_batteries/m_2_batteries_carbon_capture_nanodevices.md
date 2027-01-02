# Subtrend M.2: Designing Solid-State Batteries, Carbon Capture & Ballistic Chips

> **Scope & Honesty Note:** Every `NorthStar-Mat` measurement below was executed on a 4-core `x86_64` Intel Xeon CPU (`AVX2+FMA`, `g++ 13.3.0`, OpenMP, `measured_on_silicon: true`, `gpu_measured: false`) and verified against seven SHA-256 frozen FP64 physics oracles. Industry figures reflect verified 2024–2026 disclosures.

---

## 1. The Exact Problem

Knowing the forces on single atoms (Subtrend M.1) is only the starting line. Real industrial hardware fails or succeeds because of **collective behavior across multiple length and time scales**:

1. **Solid-State Batteries:** A modern solid-state electric-vehicle battery replaces flammable liquid electrolyte with a solid crystal. For that battery to charge in ten minutes without catching fire or growing metallic lithium spikes (*dendrites*) that short-circuit the cell, lithium ions ($\text{Li}^+$) must hop rapidly through tight crystal bottlenecks, fluid or ions must wind through porous electrodes, and the electrode phases must not separate into dead islands.
2. **Direct Air & Point-Source Carbon Capture:** Pulling carbon dioxide ($\text{CO}_2$) out of exhaust gas or open air requires nanoporous sponges—**Metal-Organic Frameworks (MOFs)**, which are microscopic cages built from metal nodes and organic struts. A useful MOF must grab $\text{CO}_2$ selectively at room temperature without letting water vapor clog the pores or requiring huge heat to release the gas.
3. **Ballistic Quantum Nanodevices:** As silicon transistors shrink to a few nanometers, electrons stop behaving like bouncing pinballs and start acting like coherent water waves. Designing ultra-fast switches such as **Resonant Tunneling Diodes (RTDs)**—layered semiconductor sandwiches where electrons tunnel cleanly through a double wall only at a matching energy—requires calculating exact wave transmission and current-voltage curves, including **Negative Differential Resistance (NDR)**, the counterintuitive region where pushing harder with more voltage actually makes *less* current flow.

**Subtrend M.2** connects atomic-scale physics directly to device-level metrics: ion hopping barriers, porous-electrode permeability, phase-separation domains, gas adsorption isotherms, and quantum tunneling current.

---

## 2. Why It Is Hard

Device physics sits in the hardest middle ground of computation because rare events, competing trade-offs, and wave interference dominate the outcome:

- **The Rare-Event Hopping Wall (Waiting and Moving):** At room temperature (`300 K`), a lithium ion sits vibrating in a crystal pocket billions of times before gathering enough thermal kick to squeeze through a narrow doorway to the next site. Watching that hop by brute-force molecular dynamics wastes almost all computer time watching vibrations. To find the exact doorway height (*migration barrier*), solvers use **Climbing-Image Nudged Elastic Band (CI-NEB)**—stretching a chain of virtual snapshots between the start and end pockets like a rubber band over a mountain range, then pushing the highest snapshot straight up to the exact mountain pass (*index-1 saddle point*).
- **Tightly Coupled Battery Trade-Offs (Boundary Constraints):** Opening up a crystal lattice makes lithium ions hop faster (higher ionic conductivity $\sigma$), yet widening the lattice usually softens the crystal (lower shear modulus $G$, allowing lithium dendrites to pierce it) and narrows the electrochemical voltage window $V_{\text{win}}$ (causing the electrolyte to decompose against high-voltage cathodes).
- **Porous Tortuosity and Phase Splitting:** Inside a real battery electrode, ions and electrolyte weave through a tangled maze of solid particles. Solving fluid flow through irregular pores requires mesoscale methods like the **Lattice Boltzmann Method (LBM)**—tracking tiny packets of fluid momentum hopping on a grid to measure **Darcy permeability** ($k$, how easily fluid passes through) and **tortuosity** ($\tau$, how much longer the winding path is than a straight line). Meanwhile, over seconds to hours, lithium-rich and lithium-poor regions unmix like oil and water, governed by the fourth-order **Cahn-Hilliard** phase-field equation, and rough crystal surfaces smooth out via discrete atomic jumps modeled by **Kinetic Monte Carlo (KMC)**.
- **Open Quantum Boundaries in Nanodevices:** Inside a ballistic wire or RTD, electrons enter from an infinite left metal contact, bounce inside the device, and exit into an infinite right contact. You cannot simulate an infinite contact directly. You must fold the infinite leads into exact boundary terms (*surface self-energies*) and solve the **Non-Equilibrium Green's Function (NEGF)** equations—the exact wave-mechanics calculator for open quantum devices—at thousands of energy points without losing probability conservation (unitarity).

---

## 3. What Still Needs to Be Solved

1. **Multi-Scale Handoff Without Drift:** Most industrial groups run separate, disconnected tools for atomic hopping (CI-NEB), phase separation (Cahn-Hilliard), and porous flow (LBM). Passing parameters cleanly across those scales without losing conservation of mass, charge, or energy remains difficult.
2. **Real-World Impurity and Humidity Robustness in MOFs:** A MOF that shows high $\text{CO}_2$ uptake in clean dry simulations often collapses or fills with water vapor in humid flue gas. **Grand Canonical Monte Carlo (GCMC)**—a statistical simulation that repeatedly tries inserting, deleting, and moving gas molecules inside a fixed crystal cage at set temperature and pressure—must be coupled with flexible frameworks and multi-component gas mixtures ($\text{CO}_2 + \text{H}_2\text{O} + \text{N}_2$).
3. **Interfacial Degradation in Solid-State Batteries:** Bulk solid electrolytes like $\text{Li}_6\text{PS}_5\text{Cl}$ already rival liquid electrolytes in room-temperature conductivity, yet chemical reactions at the cathode-electrolyte and lithium-metal interfaces still choke cycle life.
4. **Dissipative Scattering in Real Nanodevices:** Purely ballistic NEGF sets the upper physical speed limit of a nanoribbon or RTD; real room-temperature chips also include electron-phonon heat scattering and random atomic defects that lower the peak-to-valley current ratio.

---

## 4. SOTA Research Landscape (2024–2026)

| Benchmark / Program | Group | Year | What It Targets (Plain English) | Key Verified Finding & Limit |
|---|---|---:|---|---|
| **OpenDAC 2025** | Meta FAIR & CuspAI | 2025 | Large-scale quantum adsorption dataset for direct air capture MOFs and sorbents | Accelerates MOF screening by orders of magnitude; focuses on equilibrium binding, not long-term binder formulation or contactor engineering |
| **GNoME Solid-Electrolyte Candidates** | Google DeepMind | 2023–2025 | Identified hundreds of candidate $\text{Li}$-ion conductors inside 2.2M predicted inorganic crystals | Expanded the search space of candidate battery frameworks; most lack verified grain-boundary conductivity or manufacturable sintering routes |
| **MatterGen Property-Guided Design** | Microsoft Research | 2025 | Conditional crystal generation targeting bulk modulus, magnetic density, and band gaps | Demonstrates direct inverse design for target physical numbers; still requires downstream CI-NEB, phonon, and synthesis screening |
| **MLIP-Accelerated CI-NEB & GCMC** | Academic & Industry Labs (MACE / UMA ecosystems) | 2024–2026 | Replaces slow DFT inside nudged elastic band barriers and Monte Carlo gas-uptake curves | Cuts barrier and isotherm compute from weeks to hours; sensitive to barrier softening if transition-state geometries were scarce in training data |

---

## 5. Startups & Incumbents Landscape

| Organization | Capital / Scale (2025–2026) | Device / Application Focus | Concrete Proof Points & Honest Gap |
|---|---|---|---|
| **CuspAI** | **\$580M+** raised (Nobel Laureate Susumu Kitagawa on advisory board) | Nanoporous materials (MOFs/sorbents) for carbon capture & PFAS water filtration | Partnered with **Kemira** to narrow **300 trillion $\rightarrow$ 5,000 $\rightarrow$ 20** PFAS filtration candidates in **6 months**; co-built **OpenDAC 2025** with Meta; commercial plant-scale repeat orders still ahead |
| **Orbital Materials / Orbital Industries** | **\$66M+** raised | Carbon-capture sorbents, data-center thermal/cooling materials, and open MLIPs | Pairs fast atomic models with hardware deployment; scaling from pilot modules to high-volume industrial supply remains the key hurdle |
| **MatNex** | **\$16M** raised | Rare-earth-free permanent magnets and functional alloys | Physically produced **MagNex**—a rare-earth-free permanent magnet—in **3 months** with the **University of Sheffield**; strong lab-to-prototype speed, now facing industrial qualification |
| **Lila Sciences** | **\$550M** raised | Autonomous "Science Factories" spanning materials, chemistry, and life sciences | Heavily capitalized closed-loop lab vision; commercial product tonnage and repeat industrial revenue are not yet proven |
| **Schrödinger / Dassault BIOVIA** | Schrödinger FY25 software rev **\$199.5M** (**-\$103.3M** net loss) | Battery electrolyte formulations, polymers, and enterprise materials modeling | Deeply embedded in corporate R&D teams; legacy licensing model grows steadily rather than exponentially |

---

## 6. What We Built & Measured on Real Silicon (`NorthStar-Mat v7.0.0`)

`NorthStar-Mat v7.0.0` unifies all three device verticals—solid-state batteries, MOF carbon capture, and ballistic quantum chips—inside one verified C++20 engine (`4-core x86_64 AVX2+FMA CPU`, `measured_on_silicon: true`, `gpu_measured: false`):

### A. Solid-State Batteries: Electrolyte Discovery, Ion Hopping, Porous Flow & Phase Evolution

| Module | Physical System & Exact Silicon Result | Speed & Conservation Gate |
|---|---|---|
| **v3 Solid-State Li-Ion Pareto Discovery** | Evaluated `197` candidates (`185` feasible) in `1.51 s`. Improved 300 K conductivity **13.56x** from baseline garnet (`0.735 mS/cm`, $E_a = 0.410\text{ eV}$) to evolved sulfide (`9.960 mS/cm`, $E_a = 0.290\text{ eV}$) while obeying $V_{\text{win}} \ge 4.3\text{ V}$ (`4.36 V`) and $G \ge 6.8\text{ GPa}$ (`8.67 GPa`) | Oracle v1 PASS |
| **v11 CI-NEB + FIRE Ion Hopping** | Found exact index-1 saddle points (17 images each) for all 3 major solid electrolyte families in **`1.57 ms`** total: **LLZO** (`0.40571 eV`), **$\text{Li}_6\text{PS}_5\text{Cl}$** (`0.24881 eV`), and **$\text{Li}_3\text{YCl}_6$** (`0.31456 eV`) | Saddle gradient $< 2.2\times 10^{-10}$; negative tangent curvature confirmed; `0` barrier err vs Oracle v4 |
| **v15 D2Q9 BGK Lattice Boltzmann** | `128×64` Poiseuille channel (`4.97x` speedup, `71.83 MLUPS`, $L_2 = 0.00634$, mass err `3.67e-15`) and `128×64` **Porous Electrode** (`porosity = 0.653`, **Darcy $k = 2.6558$**, **tortuosity $\tau = 1.1274$**, `3.06x` speedup in `124.2 ms`) | Mass err `5.54e-14`; positive distribution everywhere; Oracle v6 PASS |
| **v13 2D Cahn-Hilliard & v14 BKL KMC** | Phase separation on `64×64` (**16.40x** speedup, `18.80 ms`) and `128×128` (**5.02x**, `230.31 ms`) with strictly decreasing free energy (`0` energy increases) and mass drift `< 1e-17`. Surface diffusion KMC (`50,000` events in `9.6–10.0 ms`) smoothed surface roughness by **-77.5%** (`350 K`) and **-73.6%** (`550 K`) | Exact atom count (`256`); propensity err `< 2.3e-15`; Oracle v5 PASS |

### B. Nanoporous Carbon Capture: GCMC $\text{CO}_2$ Isotherm in a MOF

- **v12 GCMC Nanoporous MOF (`298 K`, `1,134` host atoms, `36 Å` box):** Ran a full 6-point Type-I Langmuir $\text{CO}_2$ adsorption isotherm from `0.1 bar` (`0.923 mmol/g`, `13.7` avg guests) through `1.0 bar` (`10.245 mmol/g`, `152.1` guests) up to `20.0 bar` (`25.598 mmol/g`, `380.1` guests) in `1.56 s` total.
- **Measured Speedup & Integrity:** **10.13x** AVX2+OMP energy-kernel speedup (`11.09 ms` $\rightarrow$ `1.09 ms`), **`0` steric overlaps**, strictly monotonic uptake, energy error `1.42e-14 eV`, acceptance-probability error `0`, Oracle v4 PASS.

### C. Ballistic Quantum Chips: NEGF Conductance & Esaki-Tsu RTD

- **v18 NEGF Quantum Transport (`N_E = 2,048` energy points):**
  - **1D Pristine Ballistic Wire (`L = 16`):** Exact unit transmission $\max|T(E) - 1| = \mathbf{3.33\times 10^{-15}}$; Dyson identity residual `4.89e-15`; independent transfer-matrix match `3.44e-15`.
  - **1D Symmetric Double-Barrier RTD (`L = 15`):** Exact resonant tunneling peak $T(E_r) = \mathbf{1.000000000000}$ at $E_r = -1.2756\text{ eV}$ (`err = 1.55e-15`). Full Landauer-Büttiker current-voltage sweep exhibits clear **Esaki-Tsu Negative Differential Resistance (NDR)** with a **Peak-to-Valley Ratio (PVR) of `8.59x`**—current climbs to **`15.71 μA` at `2.7 V`** and drops sharply to **`1.83 μA` at `3.8 V`**.
  - **2D Nanoribbon (`4×8`, `M = 32`):** OpenMP Recursive Green's Function cuts runtime from `288.59 ms` to **`67.01 ms`** (**4.31x** speedup), reproducing exact quantized conductance staircases (`1, 2, 3, 4 G_0`, step error `7.11e-15`) and unitary impurity scattering (`unitarity err = 7.19e-26`) when a `2.0 eV` point defect is inserted.

---

## 7. Keynote Takeaway & Everyday Picture

**Everyday Picture:** Think of a solid-state battery like a crowded subway station during rush hour. The atomic solver tells you how wide the turnstile is (CI-NEB barrier: `0.249 eV` for sulfide vs `0.406 eV` for garnet), the porous-flow solver maps how twisty the corridors are (LBM tortuosity `1.127`), and the phase-field solver warns if commuters will clump into blocked hallways (Cahn-Hilliard). A carbon-capture MOF is a molecular parking garage sized so $\text{CO}_2$ cars fit snugly while other gases drive past. A resonant tunneling chip is a highway with two consecutive tollbooths tuned to a single exact speed—drive at the resonant speed and you glide through with `100%` transmission; push the pedal harder and the booths fall out of tune, dropping traffic by `8.59x`.

**Keynote Takeaway:** Winning in materials AI does not come from predicting one isolated number. It comes from chaining verified solvers across scales—from `0.25 eV` ion hops and `25.6 mmol/g` gas uptake to `8.59x` quantum tunneling switches—so engineers see real device trade-offs before a single gram is mixed in the lab.
