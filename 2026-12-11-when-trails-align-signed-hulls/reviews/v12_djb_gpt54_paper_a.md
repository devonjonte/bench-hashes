I’ll inspect the Lean file for internal consistency and, if the toolchain is present, try to compile it and check theorem/axiom claims.

{"cmd":["bash","-lc","cd /home/agent/blincs-paper-wb-wt/lean && lean --version && lean ArxSignedHulls.lean"],"timeout_ms":120000}

{"cmd":["bash","-lc","cd /home/agent/blincs-paper-wb-wt/lean && lean ArxSignedHulls.lean | sed -n '1,200p'"],"timeout_ms":120000}

{"cmd":["bash","-lc","cd /home/agent/blincs-paper-wb-wt/lean && lean ArxSignedHulls.lean > /tmp/lean_out.txt 2>&1; cat /tmp/lean_out.txt | sed -n '1,200p'"],"timeout_ms":120000}

{"cmd":["bash","-lc","sed -n '1,200p' /tmp/lean_out.txt"],"timeout_ms":120000}

{"cmd":["bash","-lc","wc -c /tmp/lean_out.txt; xxd -l 256 /tmp/lean_out.txt"],"timeout_ms":120000}

{"cmd":["bash","-lc","cat >/tmp/testprint.lean <<'EOF'\n#eval 1+1\n#print Nat.add\nEOF\nlean /tmp/testprint.lean > /tmp/testprint.out 2>&1; cat /tmp/testprint.out"],"timeout_ms":120000}

I’m going to do a small independent brute-force check of the paper’s Wallén/Boolean formulas on tiny widths to see whether the stated signs and normalization match exhaustive evaluation.

{"cmd":["bash","-lc","python3 - <<'PY'\nfrom itertools import product\n\ndef cor_add(n,a,b,g):\n    tot=0\n    for x in range(1<<n):\n        for y in range(1<<n):\n            z=(x+y)&((1<<n)-1)\n            ax=bin(a&x).count('1')&1\n            by=bin(b&y).count('1')&1\n            gz=bin(g&z).count('1')&1\n            tot += -1 if (ax^by^gz) else 1\n    return tot/(4**n)\n\ndef theorem(n,a,b,g):\n    u=[0]*n\n    u[n-1]=0\n    for i in range(n-1,0,-1):\n        ai=(a>>i)&1; bi=(b>>i)&1; gi=(g>>i)&1\n        u[i-1]=u[i]^ai^bi^gi\n    for i in range(n):\n        ai=(a>>i)&1; bi=(b>>i)&1; gi=(g>>i)&1\n        if u[i]==0 and not (ai==bi==gi):\n            return 0\n    exp=0\n    for i in range(n):\n        if u[i]==1:\n            exp ^= (((a>>i)&1)^((g>>i)&1)) & (((b>>i)&1)^((g>>i)&1))\n    wt=sum(u)\n    return ((-1)**exp) * (2**(-wt))\n\nfor n in [1,2,3,4]:\n    for a,b,g in product(range(1<<n), repeat=3):\n        c=cor_add(n,a,b,g)\n        t=theorem(n,a,b,g)\n        if abs(c-t)>1e-12:\n            print('mismatch',n,a,b,g,c,t)\n            raise SystemExit\nprint('all ok')\n\n# check ch and maj normalized formulas\n\ndef cor1(f, alphas):\n    tot=0\n    for inp in product([0,1], repeat=len(alphas)):\n        lhs=sum(a&x for a,x in zip(alphas,inp))&1\n        out=f(*inp)\n        tot += -1 if (lhs ^ out) else 1\n    return tot/(2**len(alphas))\n\nch=lambda e,f,g:(e&f)^((1-e)&g)\nmaj=lambda a,b,c:(a&b)^(a&c)^(b&c)\nfor ae,af,ag in product([0,1], repeat=3):\n    c=cor1(ch,[ae,af,ag])\n    t=(((-1)**(ae*af))/2) if (af^ag)==1 else 0\n    if abs(c-t)>1e-12:\n        print('ch mismatch',ae,af,ag,c,t)\nfor aa,ab,ac in product([0,1], repeat=3):\n    c=cor1(maj,[aa,ab,ac])\n    t=(((-1)**(aa*ab*ac))/2) if (aa^ab^ac)==1 else 0\n    if abs(c-t)>1e-12:\n        print('maj mismatch',aa,ab,ac,c,t)\nprint('ch/maj ok')\nPY"],"timeout_ms":120000}

{"cmd":["bash","-lc","python3 - <<'PY'\nfrom itertools import product\n\ndef cor_add(n,a,b,g):\n    tot=0\n    for x in range(1<<n):\n        for y in range(1<<n):\n            z=(x+y)&((1<<n)-1)\n            ax=bin(a&x).count('1')&1\n            by=bin(b&y).count('1')&1\n            gz=bin(g&z).count('1')&1\n            tot += -1 if (ax^by^gz) else 1\n    return tot/(4**n)\n\ndef theorem(n,a,b,g):\n    u=[0]*n\n    u[n-1]=0\n    for i in range(n-1,0,-1):\n        ai=(a>>i)&1; bi=(b>>i)&1; gi=(g>>i)&1\n        u[i-1]=u[i]^ai^bi^gi\n    for i in range(n):\n        ai=(a>>i)&1; bi=(b>>i)&1; gi=(g>>i)&1\n        if u[i]==0 and not (ai==bi==gi):\n            return 0\n    exp=0\n    for i in range(n):\n        if u[i]==1:\n            exp ^= (((a>>i)&1)^((g>>i)&1)) & (((b>>i)&1)^((g>>i)&1))\n    wt=sum(u)\n    return ((-1)**exp) * (2**(-wt))\n\nok=True\nfor n in [1,2,3,4]:\n    for a,b,g in product(range(1<<n), repeat=3):\n        c=cor_add(n,a,b,g)\n        t=theorem(n,a,b,g)\n        if abs(c-t)>1e-12:\n            print('mismatch',n,a,b,g,c,t)\n            ok=False\n            raise SystemExit\nprint('all ok')\n\n# check ch and maj normalized formulas\n\ndef cor1(f, alphas):\n    tot=0\n    for inp in product([0,1], repeat=len(alphas)):\n        lhs=sum(a&x for a,x in zip(alphas,inp))&1\n        out=f(*inp)\n        tot += -1 if (lhs ^ out) else 1\n    return tot/(2**len(alphas))\n\nch=lambda e,f,g:(e&f)^((1-e)&g)\nmaj=lambda a,b,c:(a&b)^(a&c)^(b&c)\nfor ae,af,ag in product([0,1], repeat=3):\n    c=cor1(ch,[ae,af,ag])\n    t=(((-1)**(ae*af))/2) if (af^ag)==1 else 0\n    assert abs(c-t)<1e-12, (ae,af,ag,c,t)\nfor aa,ab,ac in product([0,1], repeat=3):\n    c=cor1(maj,[aa,ab,ac])\n    t=(((-1)**(aa*ab*ac))/2) if (aa^ab^ac)==1 else 0\n    assert abs(c-t)<1e-12, (aa,ab,ac,c,t)\nprint('ch/maj ok')\nPY"],"timeout_ms":120000}

{"cmd":["bash","-lc","python3 - <<'PY' > /tmp/pycheck.out\nfrom itertools import product\n\ndef cor_add(n,a,b,g):\n    tot=0\n    for x in range(1<<n):\n        for y in range(1<<n):\n            z=(x+y)&((1<<n)-1)\n            ax=bin(a&x).count('1')&1\n            by=bin(b&y).count('1')&1\n            gz=bin(g&z).count('1')&1\n            tot += -1 if (ax^by^gz) else 1\n    return tot/(4**n)\n\ndef theorem(n,a,b,g):\n    u=[0]*n\n    u[n-1]=0\n    for i in range(n-1,0,-1):\n        ai=(a>>i)&1; bi=(b>>i)&1; gi=(g>>i)&1\n        u[i-1]=u[i]^ai^bi^gi\n    for i in range(n):\n        ai=(a>>i)&1; bi=(b>>i)&1; gi=(g>>i)&1\n        if u[i]==0 and not (ai==bi==gi):\n            return 0\n    exp=0\n    for i in range(n):\n        if u[i]==1:\n            exp ^= (((a>>i)&1)^((g>>i)&1)) & (((b>>i)&1)^((g>>i)&1))\n    wt=sum(u)\n    return ((-1)**exp) * (2**(-wt))\nfor n in [1,2,3,4]:\n    for a,b,g in product(range(1<<n), repeat=3):\n        c=cor_add(n,a,b,g)\n        t=theorem(n,a,b,g)\n        if abs(c-t)>1e-12:\n            print('mismatch',n,a,b,g,c,t)\n            raise SystemExit\nprint('all ok')\n\ndef cor1(f, alphas):\n    tot=0\n    for inp in product([0,1], repeat=len(alphas)):\n        lhs=sum(a&x for a,x in zip(alphas,inp))&1\n        out=f(*inp)\n        tot += -1 if (lhs ^ out) else 1\n    return tot/(2**len(alphas))\nch=lambda e,f,g:(e&f)^((1-e)&g)\nmaj=lambda a,b,c:(a&b)^(a&c)^(b&c)\nfor ae,af,ag in product([0,1], repeat=3):\n    c=cor1(ch,[ae,af,ag])\n    t=(((-1)**(ae*af))/2) if (af^ag)==1 else 0\n    if abs(c-t)>1e-12:\n        print('ch mismatch',ae,af,ag,c,t)\n        raise SystemExit\nfor aa,ab,ac in product([0,1], repeat=3):\n    c=cor1(maj,[aa,ab,ac])\n    t=(((-1)**(aa*ab*ac))/2) if (aa^ab^ac)==1 else 0\n    if abs(c-t)>1e-12:\n        print('maj mismatch',aa,ab,ac,c,t)\n        raise SystemExit\nprint('ch/maj ok')\nPY\ncat /tmp/pycheck.out"],"timeout_ms":120000}

I’ll see whether the repository actually contains the cited CNFs/certificates/manifests, since the paper asks the reader to trust exact digests.

{"cmd":["bash","-lc","cd /home/agent/blincs-paper-wb-wt && find . -maxdepth 3 | sed -n '1,200p'"],"timeout_ms":120000}

{"cmd":["bash","-lc","cd /home/agent/blincs-paper-wb-wt && for f in WHEN_TRAILS_ALIGN.tex lean/ArxSignedHulls.lean data SHA256SUMS BLAKE3SUMS; do [ -e \"$f\" ] && echo EXISTS:$f || echo MISSING:$f; done"],"timeout_ms":120000}

{"cmd":["bash","-lc","cd /home/agent/blincs-paper-wb-wt && test -e data"],"timeout_ms":120000}

{"cmd":["bash","-lc","cd /home/agent/blincs-paper-wb-wt && test -e definitely_nonexistent_file_12345"],"timeout_ms":120000}

Verdict: MAJOR REVISIONS

Short version: the Lean core is real and mostly good; the paper’s mathematical story is interesting; the truncation labeling is better than average. But the submission still overstates what is formally/mechanically established, and the headline SAT/DRAT claims are not auditable from the provided material.

What checks out
- Lean file: `lean/ArxSignedHulls.lean` compiles under Lean 4.34.1 as advertised.
- The 13 advertised theorem names are present:
  1. `wallen_signed_step_exact`
  2. `wallen_nbit_walsh_exact`
  3. `wallen_mod2n_exact`
  4. `wallenBitSign_neg_iff`
  5. `coherent_extension_positive`
  6. `generalized_lsb_carry_fork_iff`
  7. `active_bit0_breaks_involution`
  8. `carrySumBit1_eq_maj3`
  9. `chained_carry_bit1_balanced`
  10. `involution_hull_sum_zero`
  11. `sha256_ch_walsh_exact`
  12. `sha256_maj_walsh_exact`
  13. `const_add_walsh_bit`
- The abstract algebra is coherent:
  - Theorem 1’s Wallén sign formula matches exhaustive low-width brute force.
  - Proposition 1’s `Ch`/`Maj` formulas are correct.
  - Theorem 2’s bit-0 parity law is correct: the sign flip condition is independent of `tap_0` and is exactly the stated parity condition.

Main problems

1. Theorem 1 is not fully mechanized in the form claimed
- Lean proves an exact unnormalized Walsh sum recurrence:
  - `wallen_nbit_walsh_exact`
  - `wallen_mod2n_exact`
- It does not package the paper’s full normalized correlation statement, nor the nonzero iff, as a single formal theorem.
- The paper currently says “Theorem 1 … mechanized” in a way that reads stronger than the code supports.
- Fix: say explicitly that Lean proves the unnormalized Walsh sum identity; the correlation formula follows by the standard division by `4^n` plus the zero/nonzero factor analysis.

2. Proposition 1 mixes mechanized and unmechanized parts
- The `Ch` and `Maj` identities are in Lean.
- The 32-bit constant-addition Walsh inversion is not in Lean; only the 1-bit kernel `const_add_walsh_bit` is.
- The current proposition title and surrounding prose make this look more formalized than it is.
- Fix: separate “kernel-checked 1-bit inversion identity” from “standard 32-bit extension used in the implementation”.

3. Theorem 2 is formalized only at the abstract kernel level; the BLAKE3 closure argument is not
- Lean proves:
  - the bit-level iff sign law, and
  - a generic finite-space involution cancellation theorem.
- Lean does not prove the cipher-specific “structural closure of the bit-0 flip” for the BLAKE3 topology.
- That closure fact is central to the application. Right now it is a hand argument in prose.
- Fix: either formalize a concrete BLAKE3 closure lemma, or clearly downgrade this part from “proved” to “manually verified topology argument”.

4. DRAT-trim certification claims are not auditable from the supplied files
- I cannot verify:
  - the five certificate digests,
  - the CNF sizes,
  - the `s VERIFIED` claims,
  - the all-weights zero claims for SHA-256 / Keccak,
  - the BLAKE3 `w<=52/56` UNSAT claims.
- The TeX mentions an archive and a future DOI, but neither is part of what I was given to audit here.
- In a paper whose contribution is “machine-checked DRAT-certified exactness”, this is not optional.
- Fix: provide the actual CNFs, DRATs, verifier logs, and manifests in the artifact at review time.

5. Appendix B claims self-contained reproducibility, but it is not self-contained
- The appendix says the headline claims are independently checkable “without external files”.
- But several key endpoints are omitted and deferred to JSON:
  - full `Γ_out` for `BLAKE3_HR3`
  - the `HR4` endpoints `ep0`–`ep3`
  - full `Γ_in` for `Keccak400_2r_h0`
- That sentence is false as written.
- Fix: either include the full endpoint masks in the appendix, or stop claiming self-contained reproducibility.

6. The “minimum break weight” wording is too strong
- The paper says it queries SAT/DRAT “for the minimum weight at which an involution breaks”.
- But what is actually shown in the text is a lower certified cap (`UNSAT through w<=52/56`) and a larger cap where SAT appears (`w<=56/60`).
- That does not establish a minimum unless intermediate caps are excluded, and this exclusion is not documented here.
- Fix: replace “minimum weight” by “certified lower bound on the first possible break, plus a witness under a larger cap”, unless you provide the missing intermediate UNSAT checks.

What is good about the claim discipline
- Reduced-round scope is explicit.
- Partial-shell values are usually labeled as partial.
- Exact-zero claims are mostly separated from shell-truncated claims.
- The SHA-256 `K`-flip discussion is reasonably honest about heuristic tail estimation.

Minor items
- The appendix’s axiom table should be generated mechanically from `#print axioms`, not transcribed manually. At least one entry (`const_add_walsh_bit`) looks suspiciously over-annotated.
- Theorem 1 proof has a minor notation wobble: `Φ(...)` vs. `Φ_i`.
- 12-hex digest prefixes are fine as labels, not as serious verification identifiers. Give full digests in the artifact/manifests.
- If “all weights” means unconstrained CNF after blocking known trails, say that uniformly every time.

Bottom line
- The Lean algebraic core is real and useful.
- The paper is close to being careful, but not careful enough yet at the formal/experimental boundary.
- The biggest issue is not the math; it is the verification packaging and a few overstatements about what was proved versus what was argued.

Final verdict: MAJOR REVISIONS

Remaining minor items if revised
- tighten Theorem 1 wording around normalization,
- split Proposition 1 into formalized vs. standard extension parts,
- remove the “without external files” claim unless Appendix B is completed,
- provide actual DRAT artifacts and full digests,
- soften “minimum break weight” unless fully established.
