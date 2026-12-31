# NorthStar SOTA Deep-Dive Library — Complete Master Index (63 Briefs · 47 Decks)

Plain-English, zero-cliché, zero-unexplained-jargon engineering research briefs and interactive Zero-CDN keynote decks spanning all **7 physical engineering domains**, **Unified Multi-Domain Co-Design & Tamper-Proof Receipts**, and **Domain 8: Verifiable AI Swarms & Proof-Carrying Control Plane (`verifiable-swarm-kit v15.0.0`)**. Every claim is grounded in 2024–2026 primary literature and verified local builds across the 9 NorthStar repositories (`measured_on_silicon: true` on the 7 physical solver repos; unmodified third-party tools on `NorthStar-EDA`; frozen SHA-256 oracles + RFC-6962 Master Merkle Root on `NorthStar-Suite`; 25 deterministic CI gates + exhaustive BFS model checking + `100%` AST security mutant-kill score on `verifiable-swarm-kit`).

---

## Verified Ecosystem Summary (9 Repositories)

| # | Repository | Version | Scope & Locked Referees | Headline Verified Proof |
| :-: | :--- | :---: | :--- | :--- |
| **1** | **`northstar-eda`** | `v15.0.0` | 28 solvers, 4 PDKs (NG45, ASAP7, Sky130, IHP `sg13g2`), Tier-A OpenSTA/KLayout/Magic/Netgen-LVS/Yosys | 103,303-cell 10-core RISC-V; Sky130 transistor GDSII (`5,651` MOSFETs) & `PicoRV32`; IHP `sg13g2` 6-tool flow |
| **2** | **`northstar-kernel`** | `v21.0.0` | `v0–v54` (55 subsystems), frozen FP64 oracles, `94/94` SHA-256 receipt | `55.48 GF/s` Grouped MoE (`30.90×`); `24/24` bit-exact Speculative Tree-Attn; `26/26` odd-shape ASan+UBSan PASS |
| **3** | **`northstar-cae`** | `v7.0.0` | `v0–v18`, 7 frozen FP64 oracles, C ABI v7 | LBM Karman `83.95 MLUPS` (`mass = 1.11e-16`); Buckling `< 5.2e-5`; 1,000 W cold-plate `-144.22 K` (`-138 K`+ class) |
| **4** | **`northstar-grid`** | `v7.0.0` | `v0–v14`, 6 frozen FP64 oracles, C ABI v7 (10 symbols) | 10,000-bus AC-PF (`1.78 s`); PSS damping `0.54% -> 32.54%`; IEEE 738 DLR `+101.96%` ampacity / `-13.04%` cost |
| **5** | **`northstar-verify`** | `v7.0.0` | `v0–v18`, 7 frozen FP64/logic oracles, C ABI v7 | Certified `QF_AUFLIA` (`7/7`); IEEE-754 affine `15.73×` / `61.81×` tighter with `0%` unsoundness; `20/20` gates |
| **6** | **`northstar-mat`** | `v7.0.0` | `v0–v18`, 7 frozen FP64 oracles, C ABI v7 (10 symbols) | Graphene `5.3–11.8×` (`7.55×` class); Silicon $sp^3$ `3.1–4.2×` (`4.03×` class); RTD `T=1.0` / NDR `8.59×`; LBM `118 MLUPS` |
| **7** | **`northstar-quantum`** | `v4.0.0` | `v0–v12`, 4 frozen FP64 oracles, `72/72` oracle tests, C ABI v4 | QML `6.78×`; Clifford+T `< 1e-6`; Lindblad `7.26e-12`; 1,024q stabilizer; 50q MPS (`0.088 ms`) |
| **8** | **`northstar-suite`** | `v5.0.0` | 6 live C-ABI engines, `34/34` audited frozen oracles, RFC-6962 Master Merkle Root | `563.867 ms` end-to-end 6-engine pipeline (`6/6` PASS), `677` verified checks, 7-endpoint HTTP Control Plane |
| **9** | **`verifiable-swarm-kit`** | `v15.0.0` | 92 stdlib modules, 44 synced guard engines, 31 formal invariants, 25 deterministic CI gates | `475/475` verifier & red-team tests PASS; exhaustive BFS model checker (`1,048` states, `0` counterexamples); `14/14` (`100%`) AST security mutant kill score |

---

## Part I — Suite Library (`northstar-suite/docs/`: 15 Briefs · 6 Decks)

### Flagship, Trend 6 & Domain 5–8 Keynote Decks (`../keynote_decks/`)
- **Flagship Master Keynote (17 Slides, Zero-CDN Coffee & Cream):** [One Playbook, Eight Hard-Math Worlds](../keynote_decks/master_northstar_all7_visionary_keynote.html)
- **Trend 6 Keynote (12 Slides, Zero-CDN Coffee & Cream):** [Unified Multi-Domain Co-Design & Tamper-Proof Engineering Receipts](../keynote_decks/trend6_unified_codesign_deck.html)
- **Domain 5 Keynote (Zero-CDN):** [Multiphysics CAE & Coupled Conservation](../keynote_decks/domain5_multiphysics_cae_deck.html)
- **Domain 6 Keynote (Zero-CDN):** [Materials, Batteries & The Lab-to-Factory Wall](../keynote_decks/domain6_materials_and_batteries_deck.html)
- **Domain 7 Keynote (Zero-CDN):** [Quantum Simulation, Error Correction & Honest Limits](../keynote_decks/domain7_quantum_simulation_qec_deck.html)
- **Domain 8 Keynote (16 Slides, Zero-CDN Coffee & Cream):** [Verifiable AI Swarms & Proof-Carrying Control Plane (`verifiable-swarm-kit v15.0.0`)](../keynote_decks/domain8_verifiable_ai_swarms_deck.html)

### Trend 6: Unified Multi-Domain Co-Design & Tamper-Proof Engineering Receipts
- `U.1` [Why Siloed Engineering Tools Break on Modern Hardware](trend6_unified_codesign/u_1_why_siloed_tools_break_modern_hardware.md)
- `U.2` [Tamper-Proof Engineering Receipts — Frozen Oracles & Merkle Proof Trees](trend6_unified_codesign/u_2_tamper_proof_engineering_receipts.md)
- `U.3` [One Playbook Across Seven \$10B+ Legacy Software Markets](trend6_unified_codesign/u_3_one_playbook_across_seven_legacy_markets.md)

### Domain 5: Multiphysics CAE (`NorthStar-CAE v7.0.0`)
- `C.1` [Breaking the Weeks-Long Simulation Loop](domain5_multiphysics_cae/c_1_breaking_weeks_long_simulation_loop.md)
- `C.2` [Coupled Physics Without Breaking Conservation Laws](domain5_multiphysics_cae/c_2_coupled_physics_conservation_laws.md)
- `C.3` [Letting Solvers Carve Better Shapes Under Real Factory Limits](domain5_multiphysics_cae/c_3_topology_shape_under_factory_limits.md)

### Domain 6: Materials, Batteries & Nanodevices (`NorthStar-Mat v7.0.0`)
- `M.1` [From Slow Quantum Math to Fast Atomic & Electronic Solvers](domain6_materials_and_batteries/m_1_fast_atomic_and_electronic_solvers.md)
- `M.2` [Designing Solid-State Batteries, Carbon Capture & Ballistic Chips](domain6_materials_and_batteries/m_2_batteries_carbon_capture_nanodevices.md)
- `M.3` [The Lab-to-Factory Wall — Why Paper Materials Fail in the Real World](domain6_materials_and_batteries/m_3_lab_to_factory_synthesis_wall.md)

### Domain 7: Quantum Simulation & QEC (`NorthStar-Quantum v4.0.0`)
- `Q.1` [Simulating Large Quantum Systems on Everyday CPUs](domain7_quantum_simulation_qec/q_1_simulating_large_quantum_systems_on_cpus.md)
- `Q.2` [Fighting Noise — Error Correction, Open Systems & Gate Compression](domain7_quantum_simulation_qec/q_2_fighting_noise_qec_and_gate_compression.md)
- `Q.3` [Where Quantum Actually Helps—and Where It Doesn't](domain7_quantum_simulation_qec/q_3_where_quantum_beats_classical_honestly.md)

### Domain 8: Verifiable AI Swarms & Zero-Trust Autonomous Control Plane (`verifiable-swarm-kit v15.0.0`)
- `S.1` [Proof-Carrying Autonomous Actions, Prompt Isolation & Self-Modification Confinement](domain8_verifiable_ai_swarms/s_1_autonomous_agents_and_proof_carrying_actions.md)
- `S.2` [Byzantine Multi-Agent Consensus, GPU KV-Cache Isolation & Cryptographic Erasure](domain8_verifiable_ai_swarms/s_2_multi_agent_consensus_gpu_isolation_and_erasure.md)
- `S.3` [Browser Computer-Use Guards, Agent-to-Agent Commerce Escrow & Cyber-Physical Simplex Safety Envelopes](domain8_verifiable_ai_swarms/s_3_browser_commerce_and_cyber_physical_simplex_safety.md)

---

## Part II — Foundational EDA & Domains 1–4 Library (`northstar-eda/docs/`: 27 Briefs · 11 Decks)

Cross-referenced directly to sibling repository `../../../northstar-eda/docs/`:

### AI-for-EDA Trends 1–5 (15 Briefs · 7 Decks)
- **Trend 1 — AI Writing the Chip-Design Software Itself** ([Deck](../../../northstar-eda/docs/keynote_decks/trend1_ai_writing_solvers_deck.html)):
  - `1.1` [From "AI Using Paid Tools" to "AI Writing C++ Solvers from Scratch"](../../../northstar-eda/docs/sota_deep_dives/trend1_ai_writing_solvers/1_1_ai_writing_cpp_solvers.md)
  - `1.2` [Breaking the 100,000-Switch Wall](../../../northstar-eda/docs/sota_deep_dives/trend1_ai_writing_solvers/1_2_breaking_100k_switch_wall.md)
  - `1.3` [Generalizing to Unseen Chips Without Overfitting](../../../northstar-eda/docs/sota_deep_dives/trend1_ai_writing_solvers/1_3_zero_shot_generalization.md)
- **Trend 2 — The "Grading Your Own Homework" Trap** ([Deck](../../../northstar-eda/docs/keynote_decks/trend2_grading_own_homework_deck.html)):
  - `2.1` [Self-Written Checkers vs. Unmodified Third-Party Referees](../../../northstar-eda/docs/sota_deep_dives/trend2_grading_own_homework/2_1_self_checkers_vs_external_referees.md)
  - `2.2` [Hidden Physics That Narrow Scorecards Miss](../../../northstar-eda/docs/sota_deep_dives/trend2_grading_own_homework/2_2_hidden_physics_narrow_scorecards.md)
  - `2.3` [Mathematical Proof vs. Spot-Check Testing](../../../northstar-eda/docs/sota_deep_dives/trend2_grading_own_homework/2_3_math_proof_vs_spot_checking.md)
- **Trend 3 — Closing the Whole Chain** ([Deck](../../../northstar-eda/docs/keynote_decks/trend3_closing_whole_chain_deck.html)):
  - `3.1` [Connecting Logic Code to Physical Wires](../../../northstar-eda/docs/sota_deep_dives/trend3_closing_whole_chain/3_1_connecting_logic_to_wires.md)
  - `3.2` [Real Factory Libraries vs. Academic Toy Libraries](../../../northstar-eda/docs/sota_deep_dives/trend3_closing_whole_chain/3_2_real_factory_vs_toy_libraries.md)
  - `3.3` [Merging Real Transistors & Verifying Factory Files](../../../northstar-eda/docs/sota_deep_dives/trend3_closing_whole_chain/3_3_merging_transistors_verifying_files.md)
- **Trend 4 — Learning Across Chips Without Breaking Old Ones** ([Deck](../../../northstar-eda/docs/keynote_decks/trend4_learning_without_forgetting_deck.html)):
  - `4.1` [Continual Solver Improvement Without Forgetting](../../../northstar-eda/docs/sota_deep_dives/trend4_learning_without_forgetting/4_1_continual_improvement_no_forgetting.md)
  - `4.2` [Fast Physics Surrogates & Uncertainty](../../../northstar-eda/docs/sota_deep_dives/trend4_learning_without_forgetting/4_2_fast_surrogates_and_uncertainty.md)
  - `4.3` [Dialing Speed vs. Power vs. Lifespan on Demand](../../../northstar-eda/docs/sota_deep_dives/trend4_learning_without_forgetting/4_3_dialing_speed_power_lifespan.md)
- **Trend 5 — Beyond Flat Single Chips** ([Deck](../../../northstar-eda/docs/keynote_decks/trend5_beyond_flat_chips_deck.html)):
  - `5.1` [Shrinking Wires & Backside Power](../../../northstar-eda/docs/sota_deep_dives/trend5_beyond_flat_chips/5_1_shrinking_wires_backside_power.md)
  - `5.2` [Chiplets, 3D Stacking & Optical Links](../../../northstar-eda/docs/sota_deep_dives/trend5_beyond_flat_chips/5_2_chiplets_3d_stacking_optics.md)
  - `5.3` [Analog & Mixed-Signal Silicon](../../../northstar-eda/docs/sota_deep_dives/trend5_beyond_flat_chips/5_3_analog_mixed_signal_silicon.md)
- **EDA Synthesis Decks:** [Master Visionary Keynote (5 Domains)](../../../northstar-eda/docs/keynote_decks/master_visionary_keynote_deck.html) · [Sense to Silicon (Coffee & Cream Edition)](../../../northstar-eda/docs/keynote_decks/sense_to_silicon_coffee_cream_keynote.html)

### Adjacent Unfakeable-Oracle Domains 1–4 (12 Briefs · 4 Decks)
- **Domain 1 — GPU/CPU Kernels & Compilers** ([Deck](../../../northstar-eda/docs/keynote_decks/domain1_kernels_and_compilers_deck.html)):
  - `K.1` [From Hand-Tuned Assembly to AI-Written GPU/CPU Kernels](../../../northstar-eda/docs/sota_deep_dives/domain1_kernels_and_compilers/k_1_ai_written_gpu_cpu_kernels.md)
  - `K.2` [Reward Hacking & Silent Numerical Drift in Kernel Synthesis](../../../northstar-eda/docs/sota_deep_dives/domain1_kernels_and_compilers/k_2_reward_hacking_and_safety_in_kernels.md)
  - `K.3` [Compiler Superoptimization & Whole-Graph Fusion](../../../northstar-eda/docs/sota_deep_dives/domain1_kernels_and_compilers/k_3_compiler_superoptimization_and_repair.md)
- **Domain 2 — Operations Research & Logistics** ([Deck](../../../northstar-eda/docs/keynote_decks/domain2_operations_research_deck.html)):
  - `O.1` [AI-Evolved Solvers & Heuristics vs. Gurobi, HiGHS & HGS](../../../northstar-eda/docs/sota_deep_dives/domain2_operations_research/o_1_ai_evolved_solvers_vs_gurobi_hgs.md)
  - `O.2` [Natural Language to Exact Math Models](../../../northstar-eda/docs/sota_deep_dives/domain2_operations_research/o_2_natural_language_to_exact_models.md)
  - `O.3` [Scaling to Billion-Variable Logistics & GPU Optimization](../../../northstar-eda/docs/sota_deep_dives/domain2_operations_research/o_3_billion_variable_gpu_optimization.md)
- **Domain 3 — Formal Software & Mathematical Proofs** ([Deck](../../../northstar-eda/docs/keynote_decks/domain3_formal_proofs_deck.html)):
  - `F.1` [Automated Theorem Proving & Mathematical Discovery](../../../northstar-eda/docs/sota_deep_dives/domain3_formal_proofs/f_1_automated_theorem_proving.md)
  - `F.2` [Formally Verified Production Software](../../../northstar-eda/docs/sota_deep_dives/domain3_formal_proofs/f_2_formally_verified_systems_code.md)
  - `F.3` [The Specification & Axiom-Smuggling Trap](../../../northstar-eda/docs/sota_deep_dives/domain3_formal_proofs/f_3_specification_and_vacuity_trap.md)
- **Domain 4 — Electric Power Grids** ([Deck](../../../northstar-eda/docs/keynote_decks/domain4_power_grids_deck.html)):
  - `G.1` [Solving Nonlinear AC Optimal Power Flow in Milliseconds](../../../northstar-eda/docs/sota_deep_dives/domain4_power_grids/g_1_nonlinear_ac_opf_milliseconds.md)
  - `G.2` [N-1 Contingency Safety & Audited Verification](../../../northstar-eda/docs/sota_deep_dives/domain4_power_grids/g_2_n1_contingency_safety_and_verification.md)
  - `G.3` [Unit Commitment, AI Data Centers & The Utility Deployment Wall](../../../northstar-eda/docs/sota_deep_dives/domain4_power_grids/g_3_unit_commitment_and_utility_deployment.md)

---

## Part III — Verifiable AI Swarms Library (`verifiable-swarm-kit/docs/`: 21 Briefs · 30 Decks)

Cross-referenced directly to sibling repository `../../../verifiable-swarm-kit/docs/`:

- **Flagship & Interactive Suite Artifacts:**
  - [Flagship Visionary Keynote (20 Slides, 100% Illustrated)](../../../verifiable-swarm-kit/docs/keynote_decks/flagship_visionary_keynote_verifiable_ai_swarms.html)
  - [All-30-Decks Single-File Interactive Hub (`408` Slides)](../../../verifiable-swarm-kit/docs/keynote_decks/all_25_keynotes_interactive_hub.html)
  - [Interactive Break-the-Swarm Live Exploit vs. Proof-Kernel Simulator (`14` Live Scenarios)](../../../verifiable-swarm-kit/docs/simulator/break_the_swarm_live_simulator.html)
  - [Day-1 MCP / LangGraph Wiring & CISO 30-60-90 Day Rollout Playbooks](../../../verifiable-swarm-kit/docs/integration_playbooks/README.md)
- **7 Autonomous Swarm Engineering Trends (`21` Deep-Dive Briefs · `28` Trend & Subtrend Decks):**
  - **Trend 1 — Stopping Hidden Instructions & Keeping Secrets Out of Prompts (`1.1–1.3`):** [Trend 1 Deck](../../../verifiable-swarm-kit/docs/keynote_decks/trend1_prompt_injection_and_authority_isolation_deck.html) · [Master Swarm Index](../../../verifiable-swarm-kit/docs/sota_deep_dives/README.md)
  - **Trend 2 — Controlling External Tools & Code That Writes Code (`2.1–2.3`):** [Trend 2 Deck](../../../verifiable-swarm-kit/docs/keynote_decks/trend2_controlling_tools_and_code_that_writes_code_deck.html)
  - **Trend 3 — Getting Multiple AI Agents to Agree Without Cheating (`3.1–3.3`):** [Trend 3 Deck](../../../verifiable-swarm-kit/docs/keynote_decks/trend3_multi_agent_agreement_without_cheating_deck.html)
  - **Trend 4 — Keeping Shared State Honest Across Crashes & Retries (`4.1–4.3`):** [Trend 4 Deck](../../../verifiable-swarm-kit/docs/keynote_decks/trend4_keeping_shared_state_honest_across_crashes_deck.html)
  - **Trend 5 — Isolating Shared GPUs, Models & Token Budgets (`5.1–5.3`):** [Trend 5 Deck](../../../verifiable-swarm-kit/docs/keynote_decks/trend5_isolating_shared_gpus_models_and_budgets_deck.html)
  - **Trend 6 — Proving Deletion, Privacy & Regulatory Compliance (`6.1–6.3`):** [Trend 6 Deck](../../../verifiable-swarm-kit/docs/keynote_decks/trend6_proving_deletion_privacy_and_compliance_deck.html)
  - **Trend 7 — Multimodal Browser Guards, Agent-to-Agent Commerce & Cyber-Physical Simplex Safety (`7.1–7.3`):** [Trend 7 Deck](../../../verifiable-swarm-kit/docs/keynote_decks/trend7_multimodal_browser_commerce_and_physical_safety_deck.html)

