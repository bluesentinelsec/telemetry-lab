# TTP source review

Walk the amended Windows Sigma roster in terminal Vim. From the repository root, use Python 3.8+ and Vim 8+.

```sh
python3 tools/ttp-review/review.py --list
python3 tools/ttp-review/review.py
```

The list shows all 56 selected rules in the published order, with their IDs, event families, titles, and implementation status. The default walkthrough visits the 41 implemented rules. Each opens five successive Vim sessions: the pinned rule YAML, then its C, C++, Go, and Rust entry points. Use `--all` to also open the 15 rule-only cases and see the recorded reason each lacks a program.

## Reviewing and pausing

- Write `# REVIEW: ...` in YAML or `// REVIEW: ...` in source. Use `:wq` to save and advance or `:q` to advance without edits.
- When an entry point calls shared code, run `:ReviewHelpers`. Press Enter on a location to open that file. Matching operation branches appear first. Use `:lclose` to close the locations window and `:wqa` to save and advance to the next scheduled file. Comments in a shared file will be visible to all cases that use it.
- To pause, save with `:w`, then exit with `:cq`. The terminal prints the current rule ID. Restart at its YAML with `python3 tools/ttp-review/review.py --from-rule RULE_UUID`. Include `--all` to restart at a rule-only case.
- Program and helper edits are in the checkout and appear in `git diff`. Editable YAML copies persist under `tools/ttp-review/.review/rules/<source-sha256>/<rule-id>.yml` in this worktree. To collect inline prompts from both locations:

  ```sh
  rg -n --no-ignore 'REVIEW:' tools/ttp-review/.review/rules ttp-composite/windows
  ```

## Pinned rules and offline use

On first use, the reviewer downloads the Hayabusa release specified in the Windows harness manifest, verifies the ZIP and individual rule SHA-256 digests, and copies the original YAML bytes into the ignored review directory. Subsequent reviews reuse annotated copies. To work offline from the first review, pass the release ZIP:

```sh
python3 tools/ttp-review/review.py --archive /path/to/hayabusa-4.1.0-win-x64.zip
```

Listing the roster works offline before any rules have been copied. Rule licensing and attribution are recorded in the [harness license](../../ttp-composite/windows/harness/RULE-LICENSE.md).

## Extending the reviewer

`windows_composites.py` joins the amended roster, native scope, and pinned inventory by rule ID and checks the case directories against the harness manifest. `walkthrough.py` handles the editor sequence for an ordered collection of cases and source files. A future Linux or primitives catalog can supply its own paths and helper locations. The reviewer only opens files, so no compiler, lab deployment, or Windows host is required.

```sh
python3 -m unittest discover -s tools/ttp-review -v
```
