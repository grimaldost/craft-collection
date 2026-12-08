# Pre-mortem pass — round 1 (saved verbatim by the caller)

- Spec: docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md
- Date: 2026-12-06
- Reviewer: pre-mortem-review@0.25.0 (fresh subagent, non-author)
- Spec-hash: 44bd8e1511012a68889a5ae0db0cba25d9c2e6a072437ee36d76b1b71be96cde
- Redaction: the two home-directory paths in the pass's opening paragraph are written with `~/`
  (the repository's private-refs hook refuses a home path). Round-2 redaction (FM-14 of the
  round-2 pass): the series folder's home path is written `<series>` and the owner's feedback
  store `<feedback>/` (the triage file names are kept); nothing else differs from the returned output.

---
Pre-mortem, round 1 (blind, non-author). Spec: docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md @ 99fd3b0 (sha256 9a602a1e…ce97d, the value pinned in series.toml:23), base 179981b. Series read: <series> (series.toml, prompts/pr00..pr05.md, oracles/*.py). Directives were read from ~/.claude/plugins/cache/keel/keel/0.25.0/src/keel/templates/pre-mortem-prompt.md. Profile: the header has no `Profile:` field, so no profile sheet applies. No vocabulary was pasted, so this pass raises no noun findings. Both lenses were applied: the design pass and the SERIES checklist.

```yaml
- id: FM-1
  severity: MAJOR
  evidence: >
    §3 Change (spec lines 191-202) names the main checkout's file in every mv "when that file exists and is open".
    It gives no test that the worktree file is a copy, and it does not require the main file to be in the state that justified the mv.
    Staleness is read from the worktree file's own mtime (plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:309, :1442).
    The terminal state is read from the worktree file's own content (anchor_inject.py:668, list_stale at :326-331).
    The anchor.md sentence (§3, spec line 201) has no condition either.
    The oracle covers only a main file and a copy in identical states (series oracles/t418a_worktree_close.py:133-161).
  failure: >
    A worktree session can rename another session's live anchor in the main checkout and end that run's re-injection.
    Example: a worktree created over 24 h ago holds a stale copy, while the main anchor is fresh and its run is live.
    The stale pointer then prints `mv <main abs path>`.
    Another route: a worktree session's own anchor that shares a name with a main file gets the mv aimed at main, and the "may also rename the copy" clause leaves its own file open.
  smallest_fix: >
    §3: the owner pointer may always name the main path (it prints no mv).
    A printed mv names the main file only when that file meets the same predicate by its own state: stale by its own mtime, or terminal or parked by its own content.
    In that case the command renames both files ("must", not "may"). Otherwise the output is today's.
    Add a test, and an oracle case, with a fresh live main file and a 48 h copy: no mv may name the main file.
    In anchor.md, make the sentence conditional on the same check.
  blast_radius: "anchor_inject.py close paths and commands/anchor.md only"
  disconfirming_test: "In oracle case 2, leave the main run.md fresh (age 0) and age only the copy. A fix written to the current §3 prints an mv of the main file."
  consumed_input: "the worktree file's mtime and content (anchor_inject.py:309, :668), read where the mv target is the main file"
  target_section: "section 3"

- id: FM-2
  severity: MAJOR
  evidence: >
    §2 and §3 change behaviour that is documented in places neither section lists.
    plugins/session-workflow/README.md:145-147 says "an anchor untouched for >24h degrades to a one-paragraph pointer".
    plugins/session-workflow/README.md:126-130 says the owner pointer carries "the cursor's newest line ... the close command".
    plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md:141-143 and :150-154 say the same.
    The module docstring says it too: anchor_inject.py:12, :18-21 and :56-62.
    The spec's Output artifacts list (line 8) leaves these files out.
    Every prompt says "Work only in the files the section names", and pr02.md/pr03.md name none of them.
  failure: "0.31.3 ships with README, anchor-spec.md and the docstring stating the stale-pointer and owner-pointer behaviour the release has just changed."
  smallest_fix: >
    Add the README SessionStart paragraph (lines 116-151), references/anchor-spec.md "What the injection does with all this", and the anchor_inject.py module docstring
    to the §2 and §3 Change text, to the Output artifacts, and to the Files line of pr02.md and pr03.md.
  disconfirming_test: "After PR03, grep README.md and anchor-spec.md for '>24h degrades' / 'untouched for 24h injects as a short pointer'. Any hit without the owner exception confirms this mode."
  target_section: "section 2; section 3; Output artifact(s)"

- id: FM-3
  severity: MAJOR
  evidence: >
    Every touched test module runs from an explicit `__main__` call list:
    plugins/session-workflow/hooks/test_owner_acts_gate.py:2264,
    plugins/session-workflow/skills/compaction-survival/scripts/test_anchor_ownership.py:614,
    plugins/session-workflow/skills/compaction-survival/scripts/test_anchor_inject.py:2414.
    CONTRIBUTING.md:207-209: a test that no runner block reaches is dead code.
    pr04.md requires "register it in the file's run list"; pr01.md, pr02.md and pr03.md do not.
    The DoD (spec line 313) asks only "watched fail".
    The oracles stay outside the tree, so these repo tests are the only guards that last.
  failure: >
    The new §1, §2 and §3 tests are seen failing when called directly and are then never run by scripts/run_tests.py.
    The fixes ship with coverage that reads as present but never runs.
  smallest_fix: >
    Add to "Rules for every PR" in each prompt, and to the DoD: each new test goes in its module's `if __name__ == '__main__':` call list.
    A new module such as test_anchor_worktree.py ships a `__main__` block that calls every test and prints `ok:`.
    The commit body names the run_tests.py line that ran it.
  disconfirming_test: "After each PR, grep the module's __main__ block for the new test's name."
  target_section: "Definition of Done; prompts pr01/pr02/pr03"

- id: FM-4
  severity: MAJOR
  evidence: >
    §3 adds a `git rev-parse` call inside anchor_inject.py, and nothing in the spec scrubs GIT_* from that call's environment.
    The pre-push stage runs the suite (.pre-commit-config.yaml:128-132), and git exports GIT_DIR to its hooks.
    evals/harness/test_git_env_isolation.py:1-20 records this exact class: green when run directly, red inside `git push`.
    pr03.md asks only to "clear GIT_* in the environment of any git your tests start".
    The anchor_inject subprocess the tests start inherits the test environment (test_anchor_ownership.py:69-77 copies os.environ).
  failure: >
    Under `git push`, the hook's git call answers for the outer craft-collection repository, so the main anchor resolves to a missing path.
    The worktree tests then go red only at the pre-push of the integration branch, after every convoy gate was green.
  smallest_fix: >
    §3: the hook's own git child runs with every GIT_* variable removed (the repository's `startswith('GIT_')` scrub).
    One test sets GIT_DIR to a decoy repository and still gets the main checkout's anchor.
  disconfirming_test: "Run the new worktree test with GIT_DIR=<some other repo>/.git exported. If the fix does not scrub, the test goes red."
  consumed_input: "os.environ inherited by anchor_inject.py's subprocess.run(['git', ...]) (the hook's child env)"
  target_section: "section 3"

- id: FM-5
  severity: MINOR
  evidence: >
    §3 says that when git "takes more than 2 s ... the output is today's", but no oracle or named test exercises a slow git.
    The oracle runs only a real, fast git (oracles/t418a_worktree_close.py:54-61).
    The bound is not stated as per-call or total, and there are two calls.
  failure: >
    unverified-offline: on Windows, subprocess.run(timeout=) can block past the timeout while a git wrapper's child still holds the pipes.
    The fail-open bound would then exist in prose only.
  smallest_fix: "§3: the 2 s is the total for both calls. One test puts on PATH a git shim that sleeps, and asserts today's output with the hook returning in under ~3 s."
  disconfirming_test: "A PATH shim `git` that sleeps 10 s, then time the SessionStart arm in a linked worktree."
  target_section: "section 3"

- id: FM-6
  severity: MINOR
  evidence: >
    §2 says "Telemetry keeps its fields; the outcome of this case is `full`" but does not give the `stale` value.
    The record takes `stale` from the `pointer` variable (anchor_inject.py:1467, :1027).
    Tests pin pairs of fields: full with stale false (plugins/session-workflow/skills/compaction-survival/scripts/test_anchor_hook_records.py:189), pointer with stale true (:205).
  failure: "Implementers pick different values, and later usage reports misread owned stale injections."
  smallest_fix: "§2: state the record as `outcome: full`, `tier: full`, `stale: true` (the age fact), or explicitly as `stale: false`."
  disconfirming_test: "Read the last log record after an owned stale injection."
  target_section: "section 2"

- id: FM-7
  severity: MINOR
  evidence: >
    pr00.md:14 writes a placeholder summary ("Corrections; the summary is written when the series closes.").
    The release oracle checks only the version and the heading (series oracles/release_0_31_3.py:14-19).
    The §6 closing steps run outside any convoy PR.
  failure: "The placeholder summary ships in the released CHANGELOG."
  smallest_fix: "§6 acceptance: before the PR to main, the placeholder sentence is absent and `### Fixed` holds one entry per row (6)."
  disconfirming_test: "grep the [0.31.3] section for 'the summary is written when the series closes'."
  target_section: "section 6"

- id: FM-8
  severity: MINOR
  evidence: >
    §5 Problem: the `${CLAUDE_PLUGIN_ROOT}` substitution was measured for a slash-command load.
    compaction-survival is mostly loaded by the model through the Skill tool, and the §5 oracle checks text only (series oracles/t325a_t311b_skill_text.py:24-41).
    The claim that "every other copyable command in the plugin uses the `${CLAUDE_PLUGIN_ROOT}` form" is overstated:
    commands/anchor.md:38, :99, :117 and references/anchor-spec.md:170 use `<this-plugin>` / `<plugin>`.
  failure: "unverified-offline: if the Skill-tool load does not substitute the variable, the 'runnable' commands still fail from other directories. The release text would claim a fix that only text was checked for."
  smallest_fix: "§5 Problem: say which load path was measured and narrow the 'every other' claim. Optionally add one observed Skill-tool load to the PR05 commit body."
  disconfirming_test: "Load compaction-survival through the Skill tool in a session and read whether the body shows the substituted absolute path."
  target_section: "section 5"

- id: FM-9
  severity: MINOR
  evidence: >
    §1 asks to "Update the statements of the hole" and the Goal says the reader "no longer resolves a UNC or device path".
    _remote_or_device tests only the text prefix (plugins/session-workflow/hooks/owner_acts_gate.py:1085).
    A mapped drive letter that points at a server that does not answer still resolves on disk (inferred, not measured).
    The 1 MB string hole is a non-goal (spec line 70).
  failure: "The README is rewritten to read as if the 10 s time hole were closed."
  smallest_fix: "§1: the README and docstrings state what still remains (the 1 MB double-quoted string; a path not in UNC form whose resolution reaches a network)."
  disconfirming_test: "Read the PR01 README diff for an unqualified 'never keeps the hook past 10 s'."
  target_section: "section 1"

- id: FM-10
  severity: MINOR
  evidence: >
    §3 names the parked block and the concurrent-tracks warning (anchor_inject.py:830, :670) as mv sites.
    Neither the oracle (series oracles/t418a_worktree_close.py) nor the §3 test text names a case for them.
  failure: "Two of the five mv sites ship without any check."
  smallest_fix: "§3 tests: name one parked-anchor case and one terminal-other-open case in a linked worktree."
  disconfirming_test: "grep the PR03 tests for 'parked:' plus 'git worktree add'."
  target_section: "section 3"

- id: FM-11
  severity: MINOR
  evidence: >
    The §6 merge and tag are public, irreversible acts.
    §4's own new rule says a brief names approved owner acts "each quoted with the question it answered".
    §6 cites only CONTRIBUTING.
  failure: "The executing session re-asks at merge time, or acts on authority that is not quoted."
  smallest_fix: "§6: quote the owner's 2026-12-06 request authorizing the PR, the merge and the release cut ('abrir a pr e o merge', 'corte'), with its date."
  disconfirming_test: "Read §6 for a dated owner quote."
  target_section: "section 6"
```

## What failed, in prose

**The most likely failure is FM-1.** §3 decides staleness and done-ness from the worktree's copy, then points the rename at the main checkout's file. The copy's mtime is the worktree's creation time (the spec measured this itself), so it says nothing about the main file. Two things can go wrong:
- **A live run loses its anchor.** A worktree older than a day makes its copy look stale while the main anchor is a live run. The stale pointer would print a rename of that live file. The rename is the only close signal the hook honours (plugins/session-workflow/skills/compaction-survival/SKILL.md:109-110), so the main run would stop getting its anchor back.
- **No content check.** Nothing compares the two files, so the worktree session's own anchor cannot be told apart from a copy.

The oracle sets both files to the same state, so it cannot see either case.

**FM-2 and FM-3 come from the prompts' own scope rule.** "Work only in the files the section names" stops PR02 and PR03 from fixing the README, anchor-spec.md and docstring text they make false. The same prompts never ask that new tests be added to the explicit `__main__` lists, which is the dead-coverage pattern CONTRIBUTING warns about.

**FM-4 is this repository's recorded GIT_DIR incident, repeating.** The convoy gate runs the suite directly and passes; the pre-push run of the same suite fails.

**The questions you asked:**
- **Do the acceptance tests fail on the base?** Yes. I traced each oracle against the base code, and every one fails there with the FAIL count the spec records:
  - release: 2
  - t491a: 3 (both spy lists are non-empty, and there is no UNC entry)
  - t495a: 4 (the "~48h ago" check already passes on the base pointer, so 3 body failures plus the CHANGELOG)
  - t418a: 7
  - t434a: 4
  - t325a/t311b: 7

  Each oracle also tests the actual problem, not a stand-in, except that t418a only covers main and copy in the same state (FM-1). The t325a oracle checks text only (FM-8).
- **Does any step depend on an act only the owner can perform?** No. No step falls in a family the owner-acts gate governs: `gh pr merge` and `claude plugin tag` are neither `claude plugin` install/update nor a governed write (owner_acts_gate.py:20-30). The merge, push and tag are covered by the owner's request for this run; FM-11 asks only that it be quoted.
- **Does anything touch another repository?** No. harness-kit reads the gate in-tree (harness-kit/packs/owner-acts/owner_acts_rule.py:34, :116-117, which drops shell-write acts). The series folder and the feedback docs sit outside the tree and are only read.

The fixes are small edits to the spec and prompts, but four MAJOR modes remain, so another round is due after the fold.

```yaml
cleared:
  - claim: "_same_path is the only on-disk resolve on the frozen copy's shell path"
    cite: "plugins/session-workflow/hooks/owner_acts_gate_0_31_0.py:75 (module load, local __file__), :702 (the only other); governed_home.py:39 expanduser only (plugins/session-workflow/hooks/governed_home.py:39)"
  - claim: "patching the loaded module's _same_path reaches every caller"
    cite: "frozen governed_target looks the name up at call time (owner_acts_gate_0_31_0.py:718); the gate uses only reader.shell_acts (plugins/session-workflow/hooks/owner_acts_gate.py:1353, :1754)"
  - claim: "the shell-write arm only logs, so no verdict loosens"
    cite: "plugins/session-workflow/hooks/owner_acts_gate.py:1711; harness-kit/packs/owner-acts/owner_acts_rule.py:117"
  - claim: "_remote_or_device and the _no_remote_resolve / sibling test exist as cited"
    cite: "plugins/session-workflow/hooks/owner_acts_gate.py:1081; plugins/session-workflow/hooks/test_owner_acts_gate.py:1728, :1770"
  - claim: "the §4 replacement sentence is the triage row's wording, verbatim"
    cite: "<feedback>/craft-collection/2026-11-17-triage-craft-collection-delta.md:399"
  - claim: "the D8 lift (decision 5, option a) is recorded"
    cite: "<feedback>/keel/2026-11-28-triage-keel-delta.md:515"
  - claim: "every quoted line anchor matches the base tree"
    cite: "anchor_inject.py:331, :670, :830, :862, :906, :1450; test_anchor_ownership.py:250; phase-briefs.md:153; compaction-survival/SKILL.md:83, :87, :99; README.md:305; plugin.json:4; CHANGELOG.md:9"
  - claim: "release discipline diffs from the merge base, so origin/main moving mid-series does not break it"
    cite: "scripts/check_release_discipline.py:219-222"
  - claim: "the phase-briefs reference has no reference-budget ceiling; the SKILL.md word budget is 1225"
    cite: "scripts/reference_budget.json:1-3; scripts/word_budget.json:16"
```

Unverified-offline: 3
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.25.0
