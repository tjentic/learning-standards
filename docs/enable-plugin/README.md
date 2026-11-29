# Enable the learning plugin

The plugin supplies the skills `learning:explain` and `learning:quiz`. It has no session hook and loads no conventions, so enabling it costs nothing until the learner asks to learn or to be quizzed. The skills run the `learning` tool, which needs [uv](https://docs.astral.sh/uv/) and a signed-in [gh](https://cli.github.com/) on the host.

To try the local checkout in Claude Code, pass its path:

```sh
claude --plugin-dir /path/to/learning-standards
```

Ask Claude to quiz you on a concept, or invoke `/learning:quiz`.

## Install from the marketplace

**Claude Code.**

```sh
claude plugin marketplace add tjentic/learning-standards
claude plugin install learning@tjentic-learning --scope local
```

Open a fresh session in the project.

**Codex.**

```sh
codex plugin marketplace add https://github.com/tjentic/learning-standards.git
codex plugin add learning@tjentic-learning
```

The Codex install enables the plugin for your user. To scope it to one trusted project, set `enabled = false` under `[plugins."learning@tjentic-learning"]` in the user config, and `enabled = true` under the same table in the project's `.codex/config.toml`. Start or resume a session, then select `learning:quiz` from the skill picker.

## Select it in a project

A project selects the plugin the way it selects any publisher: it declares the marketplace and enables the plugin in the host's project settings.

```json
{
  "extraKnownMarketplaces": {
    "tjentic-learning": {
      "source": { "source": "github", "repo": "tjentic/learning-standards" }
    }
  },
  "enabledPlugins": { "learning@tjentic-learning": true }
}
```

That is `.claude/settings.json` for Claude Code. For Codex, use `.codex/config.toml`:

```toml
[marketplaces.tjentic-learning]
source_type = "git"
source = "https://github.com/tjentic/learning-standards.git"

[plugins."learning@tjentic-learning"]
enabled = true
```

## Install the command for a terminal

The skills find the tool inside the plugin. To run `learning` in a plain terminal too, install it:

```sh
uv tool install "git+https://github.com/tjentic/learning-standards#subdirectory=packages/learning"
learning --help
```

Next, [keep a record](../keep-a-record/README.md).
