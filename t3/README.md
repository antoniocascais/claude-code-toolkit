# T3 Code

## Providers

`settings.json.example` enables these providers and sets idle compaction to
`onReturn`.

| Provider | Driver | Model preference |
| --- | --- | --- |
| Codex | Built-in `codex` | Provider default |
| Claude | Built-in `claudeAgent` | Provider default |
| Mistral Vibe | ACP Registry, automatic distribution | `mistral-5-0-flash` first in the picker |

After applying the settings, open **Settings → Providers** on each environment.
Install any missing agents, sign in and choose usage permissions there. The
template records which providers to enable. Installation and authentication
stay local to each environment.

## Context window

In each browser profile, open **Settings → Appearance → Thread details** and
enable **Context window**. This shows context usage in the thread UI.

`client-settings.json.example` records this preference for reference. The web
client saves it in local storage under `t3code:client-settings:v1` for each
site. Copying the server template won't change it. Avoid replacing the entire
local storage entry, which includes other UI preferences.

## Install server settings

Close T3 Code and stop any background instance before editing its files.
From the toolkit root, install the template if the settings file is missing:

```bash
mkdir -p "$HOME/.t3/userdata"
target="$HOME/.t3/userdata/settings.json"
if [ -e "$target" ] || [ -L "$target" ]; then
  printf 'Keeping %s\n' "$target"
else
  install -m 600 "t3/settings.json.example" "$target"
fi
```

For an existing installation, merge the entries you want into your existing
`settings.json`. Preserve other providers, project overrides and permission choices.
Restart T3 Code to load the settings.

Keep live files outside this public repository. T3 can write machine-specific
settings and provider configuration back to them. Review changes individually
before updating the example. Leave credentials, databases, logs and caches local.
