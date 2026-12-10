# Cheffed recipe links

Link-preview pages for the Cheffed family recipe web app. Each recipe has a page at
`/r/<recipe-id>/` with its name, photo and details for WhatsApp/Telegram previews,
and it forwards straight to that recipe in Cheffed.

Full rebuild: `python3 tools/build.py <data.json>` (the Sheet's whole data tab as JSON), then commit.

Nightly rebuild (only new, edited or deleted recipes): see the `--plan` / `--update`
steps at the top of `tools/build.py`. `tools/state.json` records each recipe's
"updated" value from the last build. Only commit when the build changed files.
