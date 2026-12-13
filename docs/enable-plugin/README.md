# Enable the learning plugin

The plugin supplies the skills `learning:explain` and `learning:quiz`. It has no session hook and loads no conventions. An agent doesn't teach or quiz unasked while it builds. Afterwards it offers a [lesson on the finished change](../../plugins/learning/skills/tasks/explain/SKILL.md#while-you-write-code), and the learner can ask to learn or to be quizzed at any time. The skills run the `learning` tool, which needs [uv](https://docs.astral.sh/uv/) and a signed-in [gh](https://cli.github.com/) on the host.

To try the local checkout in Claude Code, pass its path:

```sh
claude --plugin-dir /path/to/learning-standards/plugins/learning
```

Ask Claude to quiz you on a concept, or invoke `/learning:quiz`.

## Install from the marketplace

Every tjentic plugin is installed from one marketplace, `tommystandards/marketplace`, as `<name>@tjentic`. The marketplace pins the commit of each plugin, so you get the version it has reviewed.

**Claude Code.**

```sh
claude plugin marketplace add tommystandards/marketplace
claude plugin install learning@tjentic --scope local
```

Open a fresh session in the project.

**Codex.**

```sh
codex plugin marketplace add tommystandards/marketplace
codex plugin add learning@tjentic
```

The Codex install enables the plugin for your user. To scope it to one trusted project, set `enabled = false` under `[plugins."learning@tjentic"]` in the user config, and `enabled = true` under the same table in the project's `.codex/config.toml`. Start or resume a session, then select `learning:quiz` from the skill picker.

## Select it in a project

A project selects the plugin by name only: it declares the `tjentic` marketplace and enables `learning@tjentic` in the host's project settings. The project holds no version. The marketplace's pin decides it.

```json
{
  "extraKnownMarketplaces": {
    "tjentic": {
      "source": { "source": "github", "repo": "tommystandards/marketplace" }
    }
  },
  "enabledPlugins": { "learning@tjentic": true }
}
```

That is `.claude/settings.json` for Claude Code. For Codex, use `.codex/config.toml`:

```toml
[marketplaces.tjentic]
source_type = "git"
source = "https://github.com/tommystandards/marketplace.git"

[plugins."learning@tjentic"]
enabled = true
```

`repo-standards apply . --select learning` from [plugin-template](https://github.com/tommystandards/plugin-template) writes both files for you.

## Register a new plugin

This repository no longer publishes a marketplace of its own. The plugin is listed in [`plugins.toml`](https://github.com/tommystandards/marketplace/blob/main/plugins.toml) in `tommystandards/marketplace`, which pins the commit clients install.

## Install the command for a terminal

The skills fetch the tool from this repository's Git location when `learning` is not on `PATH`. To run `learning` in a plain terminal too, install it:

```sh
uv tool install "git+https://github.com/tommystandards/learning-standards#subdirectory=packages/learning"
learning --help
```

Next, [keep a record](../keep-a-record/README.md).
