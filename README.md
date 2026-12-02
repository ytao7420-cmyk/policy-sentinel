# PolicySentinel

A GenLayer Intelligent Contract that settles a **proposed action** against an official public policy, terms, or robots.txt page.

A caller freezes an official https policy URL and a proposed action. When `adjudicate` runs, GenLayer validators independently render that page and use Optimistic Democracy comparative consensus (`gl.eq_principle.prompt_comparative`) to agree on `PERMITTED`, `PROHIBITED`, or `AMBIGUOUS`. The contract stores that agreed verdict. It does not consult a hostname or keyword table, and an LLM is not used only to explain a precomputed result.

This is an evidence reading of a public policy page. **It is not legal advice, not a license, and not an authorization.**

## Live deployment (Studionet, chain 61999)

- Contract: [`0x7E0142C5E1FBD3d0aD83BBC8f84E7f962c8AcbA3`](https://explorer-studio.genlayer.com/address/0x7E0142C5E1FBD3d0aD83BBC8f84E7f962c8AcbA3)
- Deploy transaction: [`0xcbab56c325e662d9f2913b92c8b3a9032c791377fd5a28dc608f7ba0adb515b5`](https://explorer-studio.genlayer.com/tx/0xcbab56c325e662d9f2913b92c8b3a9032c791377fd5a28dc608f7ba0adb515b5) — `FINALIZED`, `MAJORITY_AGREE`, leader execution `SUCCESS`
- Deployer: `0xcd1DabF73cC80EDeE8BA664c34A5d636b6e407f9`
- Contract source SHA-256: `b3da7438904fb4659daf14707486108ec16e0549188394dca7ba8e853e00740c`
- RPC: `https://studio.genlayer.com/api`
- Explorer: https://explorer-studio.genlayer.com
- Source: https://github.com/ytao7420-cmyk/policy-sentinel

Verified on-chain read-back after the consensus writes finalized:

| Case | Action vs source | Verdict | Consensus write | Status |
| --- | --- | --- | --- | --- |
| `ps-1` | A generic `User-agent: *` crawler may fetch `/downloads/` vs [python.org robots.txt](https://www.python.org/robots.txt) | `PERMITTED` | [`0x43f2080617c98dbf30a8c39f01b87fba8cc03995adb7195d697b99ce8a778a12`](https://explorer-studio.genlayer.com/tx/0x43f2080617c98dbf30a8c39f01b87fba8cc03995adb7195d697b99ce8a778a12) | `FINALIZED` / `MAJORITY_AGREE` / leader `SUCCESS` |
| `ps-2` | The HTTrack crawler may fetch any path, including `/` vs the same official robots.txt | `PROHIBITED` | [`0x6bbce32df7300dcef4bde9e9cdc179cb0588e98ea5c24ae02c0a4cbe7804b69b`](https://explorer-studio.genlayer.com/tx/0x6bbce32df7300dcef4bde9e9cdc179cb0588e98ea5c24ae02c0a4cbe7804b69b) | `FINALIZED` / `MAJORITY_AGREE` / leader `SUCCESS` |

`get_case` on both ids returns `SETTLED` plus the validator-agreed rationale and source quote. The same official robots.txt produced opposite verdicts for two proposed actions, which is what comparative consensus produced — not a hostname or keyword table. Full receipts are in `artifacts/evidence.json`.

## Architecture

```
open_case        ->  freeze official https policy + proposed action (verdict empty)
adjudicate       ->  each validator: web.render + exec_prompt
                 ->  prompt_comparative requires an identical verdict label
                 ->  store SETTLED + the agreed verdict, quote, and rationale
get_case / views ->  public read-back of that consensus state
```

Details: [docs/architecture.md](docs/architecture.md).

## Reproduce tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

The Python tests run the contract against a local stub. They prove input validation, the one-shot settlement path, and — critically — that a robots.txt page containing `Disallow` still stores `PERMITTED` when consensus returns that label.

## Repository layout

- `contracts/policy_sentinel.py` — Intelligent Contract
- `tests/` — contract tests
- `artifacts/` — deployment and evidence records (no keys)
- `docs/` — architecture notes

## Disclaimer

PolicySentinel does not authenticate page authorship, does not move funds, and does not replace counsel. Demo cases use official public policy and robots.txt pages.
