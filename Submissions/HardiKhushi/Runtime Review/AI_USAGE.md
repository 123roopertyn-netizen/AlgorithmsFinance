# Runtime review: instructions and contributions

The user requested a runtime comparison of the `Assignment1` directories in
HardiKhushi, LiuHaina and WelscherYannick, with 10k and 100k inputs, rankings and
a dashboard, entirely under HardiKhushi's `Runtime Review` folder.

An initial ambiguous response was clarified as a request to stop. No benchmarks
ran then. A later execution attempt was declined, and that attempt also ran no
benchmarks. The user subsequently clarified that the counts describe order-book
input sizes and explicitly instructed the assistant to proceed. That renewed
authorization covers preparation, execution, evidence and dashboard work.

The assistant selected a common synthetic generator, five workload scenarios,
three seeds, five measured repeats after a full-stream warmup, serial execution
and a shared 10-second per-trial deadline. Both supplied implementation versions
are included; the revised engines form the primary student ranking. The method
and timeout rules are assistant choices, not requirements quoted from the user
or assignment. Input event count includes cancellations and market sells and is
distinct from simultaneous resting-book depth.

AI contributions are the comparison harness, immutable source/fixture copies,
measurement execution, saved-data aggregation and independent verification,
dashboard design and interaction checks, report and reproduction documentation.
The students' engine code is not revised. Matching results, input immutability
and source fingerprints are checked rather than inferred from reported speed.
No fabricated measurements or estimated completion times for stopped trials
are included.

During execution, the user explicitly requested distinguishing Version A from
Version B. Exports now carry explicit A/B labels, and the dashboard includes
side-by-side A/B times as well as separate and combined rankings. The user then
requested a plain text results file and explicitly authorized committing the
Runtime Review folder after completion. That authorization does not include
other staged changes, a push, or publication.

Browser inspection caught a headless-Chrome screenshot issue: a requested 390px
window produced a 500px layout viewport with a clipped image. The browser check
was corrected to request and verify a matching 500px narrow viewport. Desktop
and narrow checks were rerun, with the actual widths retained in evidence.

Git rejected the requested folder-only commit in the existing working tree
because a pre-existing merge is unfinished. To preserve that merge and the
9,029 unrelated staged entries, the review commit uses a separate local branch
and isolated temporary worktree. It does not complete, abort or reset the merge.

The user subsequently requested the GitHub pull request. Publication to the
existing `khushihardi/AlgorithmsFinance` fork and a PR to
`cogeorg/AlgorithmsFinance` are now authorized. The original review branch's
older base would include 97 unrelated files in a three-dot PR comparison, so
the publication branch starts from current `origin/main` and includes only the
review folder. Original runtime measurements and engine copies are unchanged.
