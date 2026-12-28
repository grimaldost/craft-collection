# The closing report

Due when a series ends, a study is delivered or the reader asks for it; with `closing_report`
set to `"asked"`, only when they ask. A series, where the project has no word for it, is
two or more pull requests planned together.

Write it for a reader who saw nothing of the work, in their language.

## First screen

The four fields of a report (**Outcome**, **Decisions**, **Next**, **Ask**, or the labels the
settings give). The sections below follow in this order; each is left out, heading and all,
when it is empty.

## What was promised, and whether it was delivered

- Goes: one row per change: delivered or not, what it changes for the reader, and an example.
- Does not: commits, file lists and counts of work, which stay in the pull requests.

## What went wrong

- Goes: each failure, and what prevents it from happening again.
- Does not: the steps of finding its cause.

## How it was checked, and what was not

- Goes: each thing run or read with its result, then what nobody verified.
- Does not: a check that did not run, listed among those that did.

## What was left out

- Goes: what was found or asked for and not done, and where it waits now.
- Does not: a promise that was not delivered, which is a row of the first section.

## What was chosen without the reader

- Goes: each choice made in their place; those against something they had said come first, each
  in full.
- Does not: an open decision, which stays with the decisions of the first screen until it is
  answered or withdrawn.

## Glossary

- Goes: every name the report uses, with what it is in plain words.
- Does not: a name the report never uses.

## Where it lives

Where the harness has a tool that makes private documents and `panel.link` is true, the report
is a document there; otherwise it is a Markdown file, `<date>-<slug>.md`, in the panel's
`reports/` folder, or in `<panel.root>/reports/` when there is no panel. It never goes in the
project's repository: it is written for one reader. What a message still needs past its limit,
once it was cut, goes to the same place. Both keys are in [`settings.md`](settings.md). A private
document is one that only the reader's account opens.

A panel lists it: add a line under Reports and documents in `panel.md`, linking
`reports/<date>-<slug>.md` or the document, and run `page`. With a panel or without, the
message gives its link or path. That message is a turn reply like any other: what ended for the
reader, not the report again.
