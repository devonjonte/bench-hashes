Round-2 verdict: ACCEPT

I checked each prior MUST-FIX against the revised text. All six are now resolved to review-bar level. I do not see a remaining soundness, factual, or arithmetic bug that still rises to MUST-FIX severity.

1. Proposition 1 / Tree-PRF
Resolved.
- The notation is now explicit: \(\InSec^{\mu\text{-}\mathsf{PRF}}(g;U_{\mathrm{keys}},Q_{\mathrm{tot}})\) is defined before the proposition.
- The split into outer-key and continuation domains is clear.
- The 15-step BCK96 cascade accounting no longer double-counts: the proof conditions on internal-CV collision failure, then charges at most one \(\InSec^{\mu\text{-}\mathsf{PRF}_{\mathrm{cont}}}(\fB;Q_{\mathrm{ch}},Q_{\mathrm{ch}})\) per depth \(k=1,\dots,15\), explicitly “summing to \(15\times\) without double counting.”

2. Section 3.2 / QROM composition
Resolved.
- The scope is now correctly limited to assumption-based composition: quantum queries only to idealized \(\mathrm{BLAKE3f}/\mathrm{BLAKE3}\), with classical \(\Sign/\Verify\).
- \(\PRFS\) and \(\PRFmsg\) are separated as distinct terms.
- The HRS16 use is materially corrected: Theorem 4 / Lemma 2 is invoked for the marked-fraction argument, with the key point stated correctly that distinct public salts keep the global marked fraction at \(2^{-N}\), not \(p/2^N\).
- \(\SMUD\) is now explicitly isolated as a single-call assumption, and the text correctly says HRS16 gives search bounds rather than this distinguishing bound.

3. Section 3.3 / 48-byte VK
Resolved.
- The claim is now qualified as “no reduction-visible loss below the scheme’s existing 128-bit internal-node bottleneck.”
- The CDGS18 mapping is explicit enough: public idealized oracle, 256-bit per-user salt \(P_u\), offline advice \(S\) fixed before salts, \(T\) online queries, and resulting \(O(UST/2^{256}+T/2^{128})\).

4. Section 4 / 18-class catalog
Resolved.
- The table is now framed as an “architectural blast-radius heuristic,” not as a formal reduction.
- The organizing lens is explicitly honest-signer \(\mathsf{SUF\text{-}CMA}\).
- I did not find a reintroduction of deterministic signing mode; hedged signing remains mandatory throughout.
- I also did not see a new out-of-scope beyond-unforgeability term contaminating the catalog’s core claims.

5. Section 5 / Threadripper Study V6
Resolved.
- The counter range is consistent: \(t<2^{57}\), explicitly within the \(t<2^{58}\) seek envelope.
- The slide-count arithmetic is now correct:
  \[
  (2^{57})^2 2^{-512}=2^{57}2^{-455}=2^{-398},
  \]
  and analogously \(2^{-396}\) for the full \(t<2^{58}\) envelope.
- Bonferroni language is present and correctly scoped.
- The Xu/Z3 contrast now includes the requested 95% Wilson CI for \(502/1000\).
- The Wallen linear-mask explanation is materially clearer: the fold \(y_i=s_i\oplus s_{i+8}\) forces coupled masks across distinct diagonal quarter-round exits.
- TriFold dominance is now qualified properly: dominated on the measured metrics/cost model, with a stated caveat about possible advantages outside those metrics.

6. Section 6 / CRQC
Resolved.
- I found no stray \(b=24\) typo; all \(C_1\) references use \(b=16\).
- The Zalka/JNRV20-style equations for \(r,W,G,DW\) are explicit and numerically consistent with Table 5.
- The physical layer is now correctly framed as modeled / illustrative surface-code costing, not proof.
- The AES-128 comparison is scoped to the stated reversible-circuit model and, in the key comparison paragraph, specifically under \(\mathsf{MAXDEPTH}\).

Bottom line
This revision fixes the substantive Round-1/earlier Round-2 blockers. The remaining issues, if any, are editorial or preference-level, not soundness-level. On the stated EUROCRYPT/CRYPTO/IEEE S&P verification bar for this companion-paper role, I would clear it.
