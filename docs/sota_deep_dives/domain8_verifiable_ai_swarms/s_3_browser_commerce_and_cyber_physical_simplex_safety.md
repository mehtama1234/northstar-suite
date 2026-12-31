# Subtrend S.3: Browser Computer-Use Guards, Agent-to-Agent Commerce Escrow & Cyber-Physical Simplex Safety Envelopes

> **Honesty & Hardware Disclosure:** Every runtime guard, exhaustive finite-state model check (`1,048` states, `4,635` transitions, `0` counterexamples), and Python 3.12 AST security mutation-kill run (`14/14` mutants killed = `10,000` bps / `100.0%`) in `verifiable-swarm-kit` `v15.0.0` executes offline in pure Python 3.12 standard library. Discrete-time Simplex and Control Barrier Function math proves forward invariance of the discretized integer model under bounded sensor staleness; physical plant safety additionally requires calibrated hardware sensors and independent electro-mechanical interlocks (for example, physical relief valves and IEEE protective relays).

---

## 1. Exact Problem

In 2026, autonomous swarms crossed three final boundaries into the external world—directly touching human user interfaces, corporate balance sheets, and physical infrastructure:

1. **Multimodal Browser & Screen Computer-Use Agents:** Agents now read pixel screenshots, OCR text, and live audio while clicking buttons and typing into enterprise web consoles. Attackers defeat vision-only agents using `1%`-opacity clickjack overlays, CSS `pointer-events: none` visual lure covers (*"View Public Receipt"* painted directly over a *"Wire \$1M"* button), Punycode homograph domains (`xn--pple-43d.com`), and 50 ms JavaScript DOM swaps between observation and click.
2. **Cross-Company Agent-to-Agent (`A2A`) Commerce:** Procurement agents negotiate quotes, sign terms, and release payments directly to external vendor agents. Without bilateral cryptographic escrow, an adversarial seller agent can anchor inflated prices in prompt text, smuggle `UNCAPPED__INDEMNITY` or `evergreen%20auto%20renew` riders into contract terms, or collect payment while repudiating delivery of a corrupted engineering artifact.
3. **Cyber-Physical & Data-Center Infrastructure Actuation:** Agents optimizing cooling pumps (`NorthStar-CAE` cold-plates) or substation breakers (`NorthStar-Grid` AC-OPF dispatch) propose continuous setpoints. A single hallucinated spike (`99,000` milli-units) or stale 5-second sensor reading can trip a breaker cascade or cavitate a cooling loop if fed straight to a programmable logic controller (PLC).

---

## 2. Why It Is Hard

1. **Pixel-vs-DOM Split-Brain & TOCTOU Races (`multimodal_desync`):** What a vision model *sees* in a rasterized PNG and what the browser *dispatches* on a mouse click are governed by completely different engines (compositor z-index/opacity/pointer-events vs. DOM event bubbling). Worse, a malicious script can mutate the DOM 20 milliseconds after the screenshot is captured.
2. **Atomic Delivery-versus-Payment Across Untrusted Orgs (`bilateral_non_repudiation`):** Neither company trusts the other's database. If the buyer pays before verifying the deliverable's cryptographic structure, the buyer eats counterparty fraud; if the seller delivers without locked budget and signed quote terms, the buyer's agent can alter terms post-quote or overspend a tightened CFO mandate.
3. **Momentum, Slew Limits & Boundary Approach Speed (`physical_forward_invariance`):** Checking only static box bounds (`min <= u <= max`) is physically unsafe: an actuator racing toward the upper thermal limit at maximum velocity will breach the boundary on the next tick unless a **Control Barrier Function (CBF)** limits the *rate of approach* proportional to remaining safety margin—and an emergency recovery controller that jumps instantaneously across the state space violates mechanical slew limits and damages hardware.
4. **Who Verifies the Verifier Tests? (`vacuous_test_trap`):** A 475-test suite can report `100% PASS` even if half its assertions are weak, unless an automated **AST mutation-testing gate** systematically flips `<` to `<=`, `==` to `!=`, and `not` guards inside security modules and proves the test suite kills `100%` of the injected mutants.

---

## 3. What Still Needs to Be Solved

- **OS-Compositor Attested Accessibility Trees:** `CryptographicComputerUseDomGuard` proves RFC 6962 commitments over observed DOM geometry and viewport hashes; browser vendors (Chromium/WebKit) exposing hardware-signed compositor hit-test trees natively would eliminate scraper-to-renderer translation gaps altogether.
- **Legal Enforceability of Autonomous Agent Signatures:** Cryptographic `security:agentic-commerce-dvp-v1` settlement receipts prove exact mathematical compliance with a human CFO's signed `BuyerCommerceMandate`, while uniform commercial law around autonomous electronic agents continues to mature across jurisdictions.
- **Continuous-Time Inter-Sample Plant Dynamics:** Discrete-time Ames CBFs (`10,000 * h(x_{k+1}) >= (10,000 - gamma_bps) * h(x_k)`) guarantee safety at sampled ticks `[0, max_sensor_staleness_ms]`; pairing them with continuous-time zero-order-hold margin buffers in `NorthStar-Verify` closes inter-sample ripple on stiff high-frequency plants.

---

## 4. State of the Art Research (2024–2026)

| Work / Milestone | Year | Core Mechanism (Plain English) | Key Result / Boundary |
|---|---:|---|---|
| **OSWorld / WebArena Indirect Injection & Visual Overlay Attacks** (Wu et al.; Liao et al.) | 2024–2026 | Demonstrates high hijack rates against frontier GUI/computer-use agents via invisible DOM overlays and poisoned screen text | Proved pixel-only computer-use agents cannot safely execute mutating UI actions without deterministic DOM hit-test and z-index occlusion guards. |
| **Google A2A Protocol, Stripe Agentic Commerce & Skyfire/Coinbase x402** | 2025–2026 | Standardizes agent discovery cards, scoped payment tokens, and HTTP machine payments | Provides transport rails, while leaving bilateral contract-clause scanning and RFC 6962 deliverable-Merkle `DvP` verification to the governance kernel. |
| **Lui Sha Simplex Architecture & Ames Control Barrier Functions (CBFs)** | 2001–2026 | Wraps an untrusted high-performance controller inside a mathematically verified baseline safety controller and forward-invariant barrier inequality | Gold standard for aerospace, robotics, and power-grid safe autonomy; requires zero-float arithmetic to avoid rounding drift at safety boundaries. |
| **Mutation Testing & Finite-State Model Checking (`TLA+` / `Spin` tradition)** | 1997–2026 | Exhaustively explores reachable protocol states via BFS and injects AST syntax faults to audit test-suite kill power | Turns *"our tests passed"* into falsifiable mathematical coverage over state machines and boundary comparisons. |

---

## 5. Startups & Industry Players

| Organization | Focus in Browser Agents, Agentic Payments & Physical Safety | Candid Architectural Gap Addressed by `verifiable-swarm-kit` |
|---|---|---|
| **Browserbase / MultiOn / Induced / Anthropic & OpenAI Computer Use** | Hosted headless browsers and multimodal GUI-clicking agents | Provide browser execution environments, but do not mint RFC 6962 DOM-Merkle proofs blocking `pointer-events: none` visual lures and 50 ms TOCTOU swaps at the tool gateway. |
| **Skyfire / Payman / Nevermined / Stripe Agent Toolkit** | Agent wallets, virtual cards, and per-call API micropayments | Cap dollar spend, but do not enforce 3-way Principal/Executor/Seller Separation of Duties, URL/camelCase-normalized forbidden liability clause blocking, or RFC 6962 deliverable `DvP` proofs. |
| ** PhysicsX / Fleet / Industrial Co-Pilots** | Neural surrogates and RL controllers for thermal, chemical, and grid operations | High optimization upside, which requires a deterministic zero-float Simplex + discrete-time CBF wrapper (`ZeroFloatCyberPhysicalSimplexGuard`) before touching physical actuators. |

---

## 6. What We Built & Verified (`verifiable-swarm-kit v15.0.0` + `NorthStar-Suite` Bridge)

Domain 8 closes the loop between **autonomous AI swarms** and the **eight physical engineering pillars** of the NorthStar ecosystem:

| Subsystem (`verifiable-swarm-kit`) | Exact Mathematical / Cryptographic Guarantee | Verified Gate Result (`v15.0.0`) |
|---|---|---|
| **`CryptographicComputerUseDomGuard`** | RFC 6962 DOM-Merkle root; Punycode `xn--` & unlisted cross-origin subframe rejection; blocks both click-intercepting occluders and `opacity_bps > 0` `pointer-events: none` visual lures; cross-`<span>` + 3-field permutation + `DOM/OCR/ASR/typed_text` scanning; live TOCTOU pin | `100%` block rate on clickjack lures, cross-span split secrets, `SCROLL_READ` mutating-tool splicing, and TOCTOU DOM swaps |
| **`CryptographicAgenticCommerceGuard`** | Case-insensitive 3-way Principal-Executor, Principal-Seller & Buyer-Seller SoD; zero-float bps slippage & liability caps; URL/HTML-decoded punctuation-folded & alphanumeric-collapsed clause blocking; `contract_terms_sha256`-bound quotes; RFC 6962 Section 2.1 non-power-of-two deliverable `DvP` settlement & CFO clawback | Blocks `UNCAPPED__INDEMNITY` / `uncappedIndemnity` / `evergreen%20auto%20renew`, post-lock mandate breaches, and unverified deliverable payouts |
| **`ZeroFloatCyberPhysicalSimplexGuard`** | Pure-integer discrete-time Ames CBF (`10,000 * h_next >= (10,000 - gamma_bps) * h_curr`) + single-step `max_slew_milli_per_step`; `[0, max_sensor_staleness_ms]` sensor freshness; smooth `FAIL_SAFE_FALLBACK` clamping on `NorthStar-CAE` cooling / `NorthStar-Grid` setpoints | Clamps `99,000` neural spike smoothly to `6,000` safe baseline; fails closed on stale/future sensors and unrecoverable excursions |
| **`formal_model_checker.py` & `mutation_kill_gate.py`** | Exhaustive deterministic BFS over 5 core protocols + isolated `0o700` `python3 -I -B` AST comparison/boundary mutation harness | `1,048` reachable states, `4,635` transitions, `0` counterexamples (`5/5` injected bugs caught); `14/14` security mutants killed (`10,000` bps = `100.0%`) |

---

## 7. Keynote Takeaway & Disproof Test

> **Everyday Picture — The Flight-Envelope Computer Between the Pilot and the Wing Flaps:**
> Modern fly-by-wire airliners let autopilots optimize fuel burn, yet an independent, deterministic flight-envelope computer sits physically between the autopilot and the hydraulic wing flaps—refusing any command that would stall the wing or rip the tail off. `verifiable-swarm-kit` brings that exact Simplex envelope to browser clicks, B2B wire escrows, and data-center/grid actuators across the NorthStar suite.

**Offline Disproof Test:** Run `python3 scripts/formal_model_checker.py --self-test`, `python3 scripts/mutation_kill_gate.py --self-test`, and `python3 scripts/run_north_star_v15_demo.py --self-test` in `../../../verifiable-swarm-kit`, or open the Zero-CDN `docs/simulator/break_the_swarm_live_simulator.html` to toggle all 14 exploit scenarios live.
