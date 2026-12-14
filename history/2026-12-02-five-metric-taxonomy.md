# 2026-12-02 — five-metric taxonomy decision

Base commit: 21d9e32e050111f237097402c48f345f7f330838. Branch exp-a/u2-gpt-followup.
User requested a five-metric scheme and new numbers to eliminate confusion.

Decision: M1 Semantic (old M1/M2/M7), M2 Local (old M4), M3 Global (old M6), M4 Diversity (old M5), M5 Robustness (old M3). Semantic is a preservation condition, not a diversity dimension. The new Diversity measures Local and Global differences across valid generations of the same fixed semantic input. M1 includes separate content fidelity and training integrity; no averaging old scores. M2/M3 engines unchanged. M5 will reuse verified Semantic on independent stress inputs.

Changed official docs/metrics.md, README.md, SKILL.md and HANDOFF.md. Archived exact old spec/workflow/handoff. Old code, results, filenames and tests preserved to avoid breaking reproductions. No new CLI or calculation implemented or tested in this session. Next implement and validate M1; only then integrate other metrics. Known old semantic and robustness defects remain open. See [official specification](../legacy/docs/metrics.md).
