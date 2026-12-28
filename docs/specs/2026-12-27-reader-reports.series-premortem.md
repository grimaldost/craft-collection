Spec-hash: 621566dda35ca5e2cd39372ef982e2c459a5a7d47d7084049d54125e18a75c46

docs/specs/2026-12-27-reader-reports.series-premortem.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

Paths under `judges/`, `prompts/`, `ops/` and `series.toml` are relative to S; the others are relative to the repository root. I ran nothing: every finding comes from reading the source. pr01 comes first because it is being built.

```yaml
# ---------- PR01, being built now
- id: FM-1
  severity: MAJOR
  evidence: "judges/pr01.py:64, :62, :48-57, :109; docs/specs/2026-12-27-reader-reports.md:129-150, :164"
  failure: "The judge wants things neither text says: a problem when $READER_REPORTS_FILE names an absent file, a byte-order mark read past, 'maybe' and a two-label `fields` refused, the '?' or full stop kept in a title. A builder may treat absent as 'the defaults, no problem', and plain utf-8 turns a BOM into 'not JSON'."
  smallest_fix: "Add after prompts/interfaces.md:17 and send to the pr01 builder: 'Settings are read as UTF-8 with or without a byte-order mark. A file named by $READER_REPORTS_FILE that does not exist is a problem that names it; an absent default file is none. A value outside the listed ones, or `fields` without exactly four labels, is a problem like a wrong type. A title keeps its question mark, or the full stop of its first sentence.'"
  disconfirming_test: "Run judges/pr01.py on a build that opens with encoding='utf-8' and returns [] for an absent file: lines 62 and 64 fail."
  target_section: "§1"
- id: FM-2
  severity: MAJOR
  evidence: "judges/pr01.py:30, :53; docs/specs/2026-12-27-reader-reports.md:173-175"
  failure: "If the transcript sample names one false message, or has under 200, the spec orders the default `observe`. The judge accepts only `on`."
  smallest_fix: |
    Drop 'check': 'on' from `want`; at line 53 write b[0]['check'] == ck; after line 32 add:
    ck = got[0]['check'] if isinstance(got, list) else None
    entry = text('plugins/session-workflow/CHANGELOG.md').split('\n## ', 2)[1]
    check(ck == 'on' or (ck == 'observe' and 'observe' in entry), f'check ships on, or observe and the CHANGELOG says so: {ck}')
  disconfirming_test: "The builder's sample count: 200 or more read and none falsely named closes this. If observe ships, pr03's rigs need the switch at `on`."
  target_section: "§1"
- id: FM-3
  severity: MAJOR
  evidence: "docs/specs/2026-12-27-reader-reports.md:148; prompts/interfaces.md:11-17; judges/pr01.py (no case)"
  failure: "Nobody is told who applies SESSION_WORKFLOW_REPORT_FORM. PR01 can leave it out and pass; PR03 then has to put it in two scripts."
  smallest_fix: "Add to prompts/interfaces.md:17: '`load_settings` applies SESSION_WORKFLOW_REPORT_FORM: `settings[\"check\"]` is `on`, `observe` or `off` (`0` gives `off`), and the variable wins. Compare it with == or in, so that check_gate_claims.py can read the guard.' Add to judges/pr01.py: x = run(SHOW, home, SESSION_WORKFLOW_REPORT_FORM='0'); check(isinstance(x, list) and x[0]['check'] == 'off', 'the switch wins')"
  consumed_input: "scripts/check_gate_claims.py:221-237 reads only ast.Compare nodes on the env read"
  disconfirming_test: "Search the finished report_form.py for the variable."
  target_section: "§1"
- id: FM-4
  severity: MAJOR
  evidence: "judges/pr01.py:100-111"
  failure: "`numbered_decisions` is tried only with the default labels. A build that hard-codes 'Decisions' passes, and a reader with renamed fields loses every decision in silence."
  smallest_fix: |
    After judges/pr01.py:111 add:
    check(ask('numbered_decisions', '**Resultado** x\n\n**Decis\u00f5es**\n1. **Fica ou sai?** Recomendo sair.\n\n**A seguir** y', pt) == ['Fica ou sai?'], 'the second field under its own name')
  disconfirming_test: "The added line on the finished build."
  target_section: "§1"
- id: FM-5
  severity: MINOR
  evidence: "prompts/common.md:25-26; prompts/pr01.md:8; ops/unstyled_sample.py:14"
  failure: "The common rule says never read the real ~/.claude; the sample script reads ~/.claude/projects. A careful builder skips the sample."
  smallest_fix: "Add to prompts/pr01.md:8: 'This one read of the local transcripts is allowed; the rule in common.md is for tests.'"
  disconfirming_test: "The builder's report has a count."
  target_section: "§1"

# ---------- PR02
- id: FM-6
  severity: MAJOR
  evidence: "prompts/pr02.md:8; plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:229; judges/pr03.py:106"
  failure: "`linked_folder` searches `here.parents`, which leaves out the folder itself: it was written for `.claude/anchors`. Given a session folder that is the worktree's root, it finds no `.git` and returns None. pr02's judge has no worktree case, so the miss shows only in PR03."
  smallest_fix: "Add to prompts/pr02.md:8: 'It reads only the parents of its argument: pass a child of the folder (cwd / \"x\") and take `.main_dir.parent`. Test the worktree root and a folder below it.'"
  disconfirming_test: "linked_folder(<worktree root>) returns None."
  target_section: "§2"
- id: FM-7
  severity: MAJOR
  evidence: "judges/pr02.py:135, :106, :51, :97; docs/specs/2026-12-27-reader-reports.md:195-196, :217-221"
  failure: "`show` with one broken panel must exit 0, but the spec says a file that cannot be parsed stops the command with exit 2. `open gamma` uses a folder never created, which a build may refuse. An unknown question key and a non-https link in `sent` must be refused, and no text says so."
  smallest_fix: "Line 135: r[0] in (0, 2). Before line 106: (T / 'g').mkdir(). Add to prompts/interfaces.md:36: 'An unknown key in a question, and a link to `sent` that is not https, are bad input (exit 2).'"
  disconfirming_test: "A build that follows spec:195 literally, run at line 135."
  target_section: "§2"

# ---------- PR03
- id: FM-8
  severity: BLOCKER
  evidence: "judges/pr03.py:121-122; plugins/session-workflow/hooks/hooks.json:9-17"
  failure: "Every entry has `command: uv` and names its script in `args`. The judge looks for panel.py in `command`, so every right wiring fails."
  smallest_fix: |
    hj = json.loads(text(P + 'hooks/hooks.json')); line = lambda h: ' '.join([h['command'], *h.get('args', [])])
    ss = [(e.get('matcher', ''), line(h)) for e in hj['hooks'].get('SessionStart', []) for h in e['hooks'] if 'panel.py' in line(h)]
  disconfirming_test: "Run the old expression with 'anchor_inject.py' on today's hooks.json: it gives []."
  target_section: "§3"
- id: FM-9
  severity: BLOCKER
  evidence: "judges/pr03.py:21-22, :102, :104; docs/specs/2026-12-27-reader-reports.md:306-308"
  failure: "Each rig writes `panel.root` to its settings file, so a setting differs from the default and session-start must print it. Lines 102 and 104 want silence."
  smallest_fix: |
    s.led, s.form, s.pan = s.d / 'ledger', s.d / 'form', s.home / '.local/share/session-workflow/panels'
    (s.home / '.claude/reader-reports.json').write_text(json.dumps(conf), encoding='utf-8')   # no conf.setdefault('panel', ...)
  disconfirming_test: "A build that prints differing settings, run at line 102."
  target_section: "§3"
- id: FM-10
  severity: MAJOR
  evidence: "judges/pr03.py:87-91; plugins/session-workflow/hooks/final_block_gate.py:319-320"
  failure: "Ledger times have whole seconds. An ask, its closing and the next ask can fall in the same second, so 'only asks recorded before it' fails with < at line 88 or with <= at line 89, by chance. (unverified-offline)"
  smallest_fix: |
    Import time, and replace Rig.panel with:
    def panel(s, *a):
        wait = 1.1 if a[0] in ('answer', 'withdraw', 'reopen') else 0
        time.sleep(wait); r = s.call(PANEL, *a); time.sleep(wait); return r
  disconfirming_test: "Run lines 83-94 twenty times on one right build."
  target_section: "§3"
- id: FM-11
  severity: MAJOR
  evidence: "judges/common.py:14, :41; plugins/session-workflow/hooks/final_block_gate.py:38; docs/portability.md:38"
  failure: "The private-name scan refuses `toolframe` in any added line. PR03 must rewrite the docstring that holds it, and new prompt-origin cases need the key. The repository itself calls it 'a separate public project'."
  smallest_fix: "Delete r'toolframe', from PRIVATE."
  blast_radius: "The hygiene check of all five judges."
  disconfirming_test: "Reflow final_block_gate.py:36-39, commit, run the judge."
  target_section: "§3"
- id: FM-12
  severity: MAJOR
  evidence: "judges/pr03.py:66; docs/specs/2026-12-27-reader-reports.md:304"
  failure: "With the switch at 0 the judge wants no state file. The spec says only that it silences."
  smallest_fix: "Add to prompts/interfaces.md:60: 'With `off` or `0` the check writes nothing there.'"
  disconfirming_test: "A silent build that still records lengths, run at line 66."
  target_section: "§3"
- id: FM-13
  severity: MAJOR
  evidence: "series.toml:88, :113, :138; prompts/pr03.md:6; prompts/pr04.md:9; ops/gate.py:44"
  failure: "hooks/test_report_form_check.py (PR03) and scripts/test_closing_report_text.py (PR04) run in no gate list and no judge. gate.py says nothing when a filter matches no module, so a missing or red file passes."
  smallest_fix: |
    series.toml:88 add: hooks/test_report_form_check.py scripts/test_parity_seams.py
    series.toml:113 add: scripts/test_closing_report_text.py
    series.toml:138 add: evals/harness/test_red_proofs.py
    ops/gate.py after line 44, same indent:
    bad += [f'no module matches {o}' for o in a.only if not any(o in str(t).replace('\\', '/') for t in tests)]
  blast_radius: "The gate check of every phase; a filter with no module turns it red."
  disconfirming_test: "Run the pr03 check with that test file deleted: green today."
  target_section: "§3, §4"

# ---------- PR04
- id: FM-14
  severity: MAJOR
  evidence: "judges/pr04.py:13-24; prompts/pr04.md:6-8"
  failure: "The judge wants exact words, fixed heading words in order, at most 110 added words and at most 6 changed lines in phase-briefs.md. The brief says none of it. A heading such as 'Sections, each left out when empty' also breaks the order check."
  smallest_fix: "Add to prompts/pr04.md: 'The six headings (##, ### or `1.`) hold, in order: promised; went wrong; checked; left out; without the reader; glossary. No other heading or numbered line uses those words. Keep these words of the spec: saw nothing, empty, example, two or more pull requests, panel.link, panel.root, did not write. phase-briefs.md grows by at most 110 words and changes at most 6 existing lines.'"
  disconfirming_test: "A template that says 'a reader who has not seen the work' fails line 18."
  target_section: "§4"

# ---------- PR05
- id: FM-15
  severity: BLOCKER
  evidence: "judges/pr05.py:8-9; judges/common.py:60-61; docs/specs/2026-12-27-reader-reports.md:462-464; prompts/common.md:35"
  failure: "`plugins` is [], so release discipline must exit 0. The branch changes the plugin and may not move the version, so it exits 1. The CHANGELOG checks are skipped too."
  smallest_fix: "Line 9: end the call with [], ['session-workflow'], budgets=True) and drop plugin.json and marketplace.json from the allowed list."
  disconfirming_test: "check_release_discipline.py --base <base> on any commit that edits step-digest.md."
  target_section: "§5"
- id: FM-16
  severity: MAJOR
  evidence: "judges/pr05.py:23, :31; docs/portability.md:67; plugins/session-workflow/README.md:87-88"
  failure: "The search is for 'five short forms'. Both files say 'five forms', so pages left as they are pass."
  smallest_fix: "Line 31: r'five (short )?forms|has no field labels|without field labels'; the same first term in line 23."
  disconfirming_test: "Run line 31 on the base: neither file is named."
  target_section: "§5"
- id: FM-17
  severity: MAJOR
  evidence: "judges/pr05.py:17-22; prompts/pr05.md:6"
  failure: "The brief says 'in your words'; the judge wants the spec's words, often in one sentence. 'Without a panel, explain every one' fails for lack of 'all'."
  smallest_fix: "Add to prompts/pr05.md:6: 'Keep these words of §5, each group in one sentence: labels, English; risk, oldest; approval, no options; own line, tables; three, panel; without a panel, all; money, privacy; pull request, report. Keep also: no recommendation, no count, other languages, another session, takes away, I chose, hard to undo, direct answer, next-step box, reuse, coined, clock, anchor.'"
  disconfirming_test: "Run RULES on a paraphrase that a reviewer accepts."
  target_section: "§5"

# ---------- series
- id: FM-18
  severity: MINOR
  evidence: "ops/bases.json:1; judges/common.py:8, :35; judges/pr02.py:9"
  failure: "pr02 to pr05 hold pr01's base. If one is not updated, the base check still passes, and PR02's allowed list hides PR01's files."
  smallest_fix: "Set the four later values to \"\" until each branch is cut; the assertion at common.py:8 then stops the judge."
  disconfirming_test: "Run pr02's judge before the update."
  target_section: "PR ↔ section manifest"
- id: FM-19
  severity: MINOR
  evidence: "prompts/pr01.md:7; prompts/pr03.md; prompts/pr02.md:10; judges/pr02.py:89, :153; judges/pr03.py:123"
  failure: "PR01 is told PR03 will make the six labels agree, and PR03 is not told. No named task writes the holdout pr02's judge reads. `<b>` or a shifted heading level fails; so does '13' for 'thirteen'."
  smallest_fix: "prompts/pr03.md: 'A test compares the six labels of report_form.py with `_LABELS`.' Name the holdout's writer in series.toml. Line 89: accept 'b' or 'strong' and any of h3 to h5. pr03.py:123: accept 'thirteen' or '13 hook'."
  disconfirming_test: "Search prompts/pr03.md for 'labels'."
  target_section: "§2, §3"

cleared:
  - "The spec is on PR01's base: docs/specs/2026-12-27-reader-reports.md is in wt/pr01, so judges/pr05.py:10 can read it."
  - "A skill folder without SKILL.md trips none of the index, budget or validator gates (scripts/gen_agents_md.py:106, scripts/word_budget.py:110, scripts/validate_plugins.py:145)."
  - "PR01's allowed list covers what the gates I read make it touch; the one forced entry is scripts/red_proofs.json (evals/harness/test_red_proofs.py:56-61)."
  - "Release discipline gives exactly one line on PR01 to PR04 (scripts/check_release_discipline.py:154-167)."
```

**Asked for, and covered by no judge** (ranked by cost to the reader)
1. §3: a 0.34.0 ledger read as it is. A break loses open decisions. Add a pr03 rig that starts from a stored old ledger.
2. §3: the three gate modules may change only the cases on text owed in full. Nothing checks that other cases were not weakened; the reviewer should diff them.
3. §3: the `hooks.json` description and the plugin README still say each ask is "owed in full, once" after a day. Add a search for `owed in full` to pr03's judge.
4. §2: the age line past 24 hours is covered only by the builder's own test.
5. §2: the name `reports` is refused. Add `'reports'` to the list at `judges/pr02.py:41`.
6. §2: `show` with a character outside cp1252 in a question's name, on a Windows console.
7. §2: the defaults in `settings.md`. The judge looks only for the key names.
8. §3: the recorded message lengths.

`main_calls_every_test` (`judges/common.py:77`) is defined and no judge calls it, so a test that never runs goes unseen.

**Two builders at once.** The order holds. PR03 and PR04 both edit the plugin's `CHANGELOG.md`, under the same heading, so expect a conflict there (unverified-offline). `scripts/red_proofs.json` is on both lists, but PR04 adds no script and should not need it. The rest is apart: PR03 has the hook, `panel.py`, `settings.md` and both READMEs; PR04 has `SKILL.md`, the template and `phase-briefs.md`. Nobody judges the merge PR05 starts from, so run the pr03 and pr04 gate lists on it before cutting PR05.

**What to do now.** Send the pr01 builder the added lines of FM-1, FM-3 and FM-5, and fix pr01's judge (FM-2 to FM-4) before it runs. FM-8, FM-9 and FM-15 refuse every right build, so they must be folded before those judges run; they do not stop PR01. The spec's header declares no profile, so I applied no profile sheet. I have no vocabulary findings.

Unverified-offline: 2
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.28.0
