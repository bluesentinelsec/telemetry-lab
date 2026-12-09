# TTP composites

Each composite is a standalone native program targeting one exact, unmodified
Falco rule (Linux) or Sigma-derived rule (Windows). There are **89 Linux cases**
and **56 Windows cases** in each of C, C++, Go, and Rust, across eight runtime
configurations per platform. Every entry-point source opens with the same
header, described under [Source header](#source-header).

```
ttp-composite/
  linux/
    c/<case>/main.c
    cpp/<case>/main.cpp
    go/<case>/main.go
    rust/<case>/main.rs
    harness/                 # Falco catalog, rules, runners, qualification
  windows/
    c/<case>/main.c
    cpp/<case>/main.cpp
    go/<case>/main.go
    rust/<case>/main.rs
    harness/                 # Sigma catalog, runners, qualification
```

## Source header

Every entry point begins with a comment block of this shape:

```
TTP composite: reverse_shell

Rule under test
  Name:     Redirect STDOUT/STDIN to Network Connection in Container
  Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
  Fires on: A dup of file descriptor 0, 1 or 2 onto a network (IPv4 or IPv6)
            socket, by a process inside a container.

Behavior
  1. Listen on 127.0.0.1:4444.
  2. Fork a child that connects to the listener, duplicates the socket onto
     stdin, stdout and stderr, and executes /bin/sh.
  3. Send "printf 'SHELL_OK'; exit" through the socket and read the reply
     back.

Remarks
  ...
```

- **Rule under test** names the rule exactly as the catalog does (Windows adds
  the Sigma rule ID), gives the pinned ruleset, and restates the rule's
  condition in plain words. The rule text itself is not copied.
- **Behavior** lists what the program does, as the operating system sees it.
- **Remarks** is present only when a reader would otherwise be misled: what
  the harness supplies that the rule depends on (a file name the program runs
  under, a fixture, a privilege), or a step one language performs differently.

The text is identical in the four languages of a case;
`linux/harness/test_source_layout.py` checks that, and that the rule name and
ID match the catalog. The header says nothing about the expected outcome
because it is the same for every case: the program is built to meet the intent
of its rule, so the rule is expected to alert, and the measurement is whether
the linked runtime changes that. Each program also accepts a control mode
(`--control` on Linux, `control` on Windows) in which it starts and exits
without performing the behavior; the harness runs it to show that an alert
comes from the behavior and not from running the program.

Case names describe the fixed operation, such as `sensitive_read`,
`registry_run_key`, `unicode_child_arguments`, and `raw_owned_volume_read`.
Every case maps one-to-one to a target in the [Linux manifest](linux/harness/manifest.json)
or [Windows selection](windows/harness/selection.json). The original pilots have
been removed; these directories are the complete measured suites.

Language `internal/` directories hold shared code and fixture helpers. The Linux
`internal/negative` startup baseline and `internal/fixture_prepare` setup are
support programs, not rule-targeted cases. `--control` runs the same measured
executable with its tested operation disabled. Build outputs retain the existing
`<configuration>/coverage/` artifact format consumed by the experiment harness.

The runners independently verify behavior, attribute exact target rules, run
same-binary controls, and gate on collector health. A valid target-rule miss is a
measured outcome. The Go reverse shell still performs the verified exchange but
misses Falco's socket-duplication predicate because it relays through pipes.
Multiple target rules can describe overlapping mechanisms; the 123 cases are not
123 independent attack mechanisms or complete intrusions.

See [scope and configurations](SCOPE.md), [Linux suite](linux/harness/README.md),
[Windows suite](windows/harness/README.md), and [experiment collection](../scripts/experiment/README.md).
