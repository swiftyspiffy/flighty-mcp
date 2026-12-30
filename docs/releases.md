# Releasing flighty-mcp

Use independent MCP versions. A fix for the same Flighty schema can ship as
the next MCP patch. Keep the README's **Schema Support** line tied to the
Flighty iOS version and build.

## GitHub release notes

Use this format for every GitHub release, including MCP patches that support
the same Flighty iOS version. Title the release
`v<MCP version> — Flighty iOS <app version> (build <number>)`.
Copy the template below into `docs/releases/v<MCP version>.md`, replace the
placeholders and publish that file as the release body. See
[v0.2.0](releases/v0.2.0.md) for a completed example.

```markdown
## Compatibility

**flighty-mcp v{MCP version}** supports the schema from **Flighty iOS {app version} (build {number})**.

<sub>Flighty iOS {app version} released on [{Month D, YYYY}](https://apps.apple.com/us/app/flighty-live-flight-tracker/id1358823008)</sub>

## What changed

- **{Feature or fix}.** {What changed for users and how to enable it if needed.}

## Prompts to try

| Feature | Ask your assistant |
| --- | --- |
| {Feature} | “{Copyable prompt}” |

To pin this release in Docker, use `ghcr.io/swiftyspiffy/flighty-mcp:{MCP version}`. For Python, run `uv tool install "flighty-mcp=={MCP version}"`.
```

Keep each paragraph and bullet on one source line. GitHub Releases renders
line breaks inside a bullet, so let the reader’s screen determine where text
wraps. Check the published page for unintended breaks.

1. **Compatibility** — Name the MCP version, matching Flighty iOS version
   and build. Check the README and `APP_CONTRACT` against the tested build.
   Verify the linked date for that exact iOS version in the
   [US App Store version history](https://apps.apple.com/us/app/flighty-live-flight-tracker/id1358823008).
   Keep the original iOS release date when only the MCP version changes.
2. **What changed** — Summarize user-visible changes since the previous
   release. Flag opt-ins, changed defaults, limits and any upgrade steps.
3. **Prompts to try** — Include copyable requests for each new user-facing
   capability. Label prompts that write to the account. Use fictional
   examples and distinguish estimates from confirmed data.

## Publication checklist

1. Update the MCP version in `pyproject.toml` and `src/flighty_mcp/__init__.py`.
   Run `uv lock`, review the diff and run the project checks listed in the README.
2. Push the tested commit to `main`. After CI passes, tag that same commit
   with `v<MCP version>` and push the tag.
3. Verify the versioned image for both platforms and the matching wheel
   and source distribution on [PyPI](https://pypi.org/project/flighty-mcp/).
   Publish the GitHub release from that tag using the reviewed title and notes.

## PyPI releases

On a version tag push, `.github/workflows/ci.yml` checks that the tag matches
`v` followed by the version in `pyproject.toml`. The existing checks job
builds the wheel and source distribution. Once the checks, Python test
matrix and container job pass, a separate GitHub-hosted job downloads the
`python-distributions` artifact and publishes only the two matching files.
Pull requests, pushes to `main` and manual runs never publish to PyPI.
The `[skip cd]` commit marker skips both publishers.

The [PyPI Trusted Publisher](https://docs.pypi.org/trusted-publishers/using-a-publisher/)
must match `swiftyspiffy/flighty-mcp`, workflow `ci.yml` and environment
`pypi`. Restrict the environment to tags matching `v*`. Only the PyPI job
has `id-token: write`. It needs no stored PyPI token or repository checkout.

### First PyPI upload of 0.3.0

The [original release](https://github.com/swiftyspiffy/flighty-mcp/releases/tag/v0.3.0)
predates the PyPI job. Keep the existing `v0.3.0` tag in place. Later commits
on `main` changed the server without changing its package version.

After the publishing workflow is merged, push the one-time tag
`v-pypi-0.3.0` at the reviewed merge commit. Choose a commit without
`[skip ci]` or `[skip cd]`. This triggers a **public upload**
using the original [v0.3.0 CI run](https://github.com/swiftyspiffy/flighty-mcp/actions/runs/51627948750)
for commit `9a013a393d3555d21d388ccb7a62bbae9e5d254e`. The workflow verifies
both files against recorded SHA-256 hashes. The tag skips rebuilding the
Python distributions and publishing a Docker image. It does not create
another GitHub release.

GitHub currently lists March 24, 2027 as the artifact expiration date.
If either file is unavailable or its hash differs, stop and investigate.
Never substitute a build from `main` for the original release.
After publication, verify both file hashes on PyPI and use ordinary
`v<MCP version>` tags for subsequent releases.

## Container releases

The CI workflow publishes `ghcr.io/swiftyspiffy/flighty-mcp` only after the lint,
type, Python test matrix and container checks pass. Pull requests never publish.
Docker actions are pinned to full commit IDs. Authentication uses the workflow's
short-lived `GITHUB_TOKEN` with `packages: write`, not a saved registry password.

Published platforms: `linux/amd64` and `linux/arm64`.

| Trigger | Image tags |
| --- | --- |
| Push to `main`, or manually run CI on `main` | `latest`, `sha-<full commit>` |
| Push a version tag, for example `v0.2.0` | `0.2.0`, `sha-<full commit>` and `latest` for stable versions |

The container workflow does not create Git tags or GitHub releases.

### First container publication

GitHub creates new container packages as private. Publishing a repository does not
automatically make its container package public. Before advertising the image for
anonymous downloads, the owner must manually open the
[package settings](https://github.com/users/swiftyspiffy/packages/container/flighty-mcp/settings)
and change the package visibility to public. The workflow does not change visibility.

See [GitHub's container registry documentation](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry).

The Docker build context only includes application source, package metadata,
README and license. Account tokens and diagnostic attachments must never be
passed to builds. The private deployment fork is not published by this workflow.
