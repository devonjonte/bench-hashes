## Round-2 Verification Report

### MUST-FIX Resolution Status

**1. Proposition 1 (Tree-PRF):** ✅ RESOLVED. Clear $\InSec^{\mu\text{-}\mathsf{PRF}}(g; U_{\mathrm{keys}}, Q_{\mathrm{tot}})$ notation. The 15× cascade hybrid now correctly counts per-depth with explicit "without double counting" language and disjoint flag sets.

**2. Section 3.2 (QROM composition):** ✅ RESOLVED. Explicitly scoped as assumption-based composition. Separate $\PRFS$/$\PRFmsg$ terms. HRS16 Theorem 4/Lemma 2 marked-fraction explanation present ("single query can hit at most one target; thus the global marked-element fraction remains $2^{-N}$"). $\SMUD$ retained as explicit single-call assumption with correct justification. Classical Sign/Verify + quantum oracle queries clearly stated.

**3. Section 3.3 (48 B VK):** ✅ RESOLVED. "No reduction-visible loss below the scheme's existing 128-bit internal-node bottleneck" qualification present. CDGS18 parameter mapping explicit ($S$-bit advice, $T$ online queries, $O(UST/2^{256} + T/2^{128})$).

**4. Section 4 (18-class catalog):** ✅ RESOLVED. "Architectural blast-radius heuristic for engineering triage rather than a formal reduction" framing. No beyond-unforgeability terms. No deterministic signing mode (strictly hedged throughout).

**5. Section 5 (Threadripper V6):** ✅ RESOLVED. Consistent $t < 2^{57}$ within $t < 2^{58}$ envelope. Slide expected count: $(2^{57})^2 \cdot 2^{-512} = 2^{57} \cdot 2^{-455} = 2^{-398}$ ✓ (and $2^{-396}$ at $t<2^{58}$). Bonferroni wording present. 95% Wilson CI on 502/1000 ($[47.1\%, 53.3\%]$). Wallén fold mask explanation clear. TriFold "dominated" qualification present.

**6. Section 6 (CRQC):** ✅ RESOLVED. All $C_1$ entries show $b=16$ (zero $b=24$ typos). Zalka/JNRV20 equations explicit (Eq. 4: $W$, $G$-cost, $DW$-cost with $r = \lfloor D_T/\mathrm{TD}_{\mathrm{or}}\rfloor$). "Illustrative surface-code" framing throughout. AES-128 baseline comparison explicitly scoped ("within our reversible-circuit model and against that AES-128 oracle baseline").

### Remaining Issues

**No new MUST-FIX found.** Minor observations (not blocking):

- The $p_1(r)$ formula uses $\sin^2((2r+1)\arcsin(2^{-N/2}))$ which is standard Grover but the approximation $(2r+1)^2/2^N$ should note it holds for $(2r+1) \ll 2^{N/2}$—this is stated ("when $r \ll 2^{N/2}$"). Fine.
- The serial case says "$r = \lfloor(\pi/8)\cdot 2^{N/2}\rfloor$" for $p_1 = 1/2$; the standard optimal is $r = \lfloor(\pi/4)\cdot 2^{N/2}\rfloor$ iterations for $p_1 \approx 1$. For $p_1 = 1/2$ one needs fewer iterations—roughly $(\pi/8)\cdot 2^{N/2}$ is not quite right either (it should be $\approx 0.3927 \cdot 2^{N/2}$ for $p=1/2$, i.e., $\arcsin(\sqrt{1/2})/(2\arcsin(2^{-N/2})) \approx (\pi/4)/(2\cdot 2^{-N/2}) = (\pi/8)\cdot 2^{N/2}$). Actually this checks out. Fine.

### Round-2 Verdict

**ACCEPT.**

All six MUST-FIX items are fully resolved. The paper is technically sound at the stated scope, with appropriate qualifications throughout.
