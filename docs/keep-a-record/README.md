# Keep a record

The record is a private repository of yours, `<your login>/learning`, with one TOML file per subject. The tool finds it from your signed-in `gh`, so no file or variable on the machine names it. You need [uv](https://docs.astral.sh/uv/) and `gh auth login`.

## Create the record and start a subject

```sh
gh repo create learning --private
uvx --from "git+https://github.com/tommystandards/learning-standards#subdirectory=packages/learning" \
  learning start rust tommystandards/rust-standards
```

`learning start` prints `Started rust in rust.toml: 24 concepts from tommystandards/rust-standards:standards/guide/concepts.toml` and commits `rust.toml`, which holds only its header. The second argument is the language publisher, `OWNER/REPO` or `OWNER/REPO:PATH` when its map is not at `standards/guide/concepts.toml`.

To use another repository, pass `--record OWNER/REPO` to every command.

## Learn and be quizzed

With the [plugin enabled](../enable-plugin/README.md), ask your agent to teach you a concept (`learning:explain`) or to quiz you (`learning:quiz`). From a terminal:

```sh
learning next rust       # the open question, else the next review or concept
learning ask rust        # open its question
learning show rust --areas
```

The agent judges each checklist point and runs `learning record`, which appends one event and prints the concept's new status and next review date. No command accepts a status or a verdict.

## Check the record in CI

Add this workflow to the record repository as `.github/workflows/verify.yml`. Replace `COMMIT` with the full SHA of the learning-standards commit to run.

```yaml
name: Verify
on: [push, pull_request]
permissions:
  contents: read
jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: astral-sh/setup-uv@1c37ad07a6a961277cf70c0d37d6f313000f5884
      - run: uv tool run --isolated --python 3.12 --from "git+https://github.com/tommystandards/learning-standards.git@COMMIT#subdirectory=packages/learning" learning verify
        env:
          GH_TOKEN: ${{ github.token }}
```

`learning verify` checks that every file parses, every commit only appended text, every verdict recomputes from its checks, and every concept and check id exists in the map at the commit the question cited. It needs the full history (`fetch-depth: 0`). The workflow token reads public publisher repositories only.

## Never edit the files by hand

A hand edit that changes earlier text, sets a verdict that its checks do not give or cites an unknown concept fails `learning verify`. To correct a mistaken answer, record a new one.
