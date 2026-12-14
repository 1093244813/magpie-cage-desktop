# magpie-cage-desktop

Unofficial Linux desktop packaging of Magpie for Claude-Cage.

The `Release latest Magpie` workflow runs every six hours and can be started
manually from the Actions tab. It reads the latest official `magpie-releases`
tag, downloads both Linux desktop executables, verifies the upstream
`SHA256SUMS`, and publishes:

- `magpie-<version>-linux-amd64.tar.gz`
- `magpie-<version>-linux-arm64.tar.gz`
- `release-assets.json`

The plugin resolver reads the latest tag from `releases.atom` and then that
release's `release-assets.json`, so a new upstream release is picked up without
rebuilding the plugin.

To run the same flow locally:

```sh
GH_TOKEN=$(gh auth token) \
GITHUB_REPOSITORY=1093244813/magpie-cage-desktop \
python scripts/release_latest.py
```
