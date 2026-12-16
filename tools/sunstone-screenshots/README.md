# Sunstone Screenshot Automation

This directory is an initial local framework for replacing Sunstone screenshots in
the OpenNebula documentation. It is intentionally split into small layers:

- an inventory scanner that finds image references in `content/**/*.md`
- a manifest that records which documentation image is produced by which recipe
- Playwright recipes that drive Sunstone and save replacement screenshots
- a static visual QA report for current-vs-replacement review

The provisioning backend creates a frontend VM on a local OpenNebula installation,
using a preinstalled miniONE template or installing miniONE over SSH, and supplies
the resulting Sunstone connection to the capture runner. Groups can also declare
dedicated target VMs, as used by Cluster Provisioning. See VM Provisioning below.

## Quick Group Launcher

At the end of a group run, the output includes a ready-to-copy `review` command
for that run's images. It also appears after capture or teardown failures so you
can inspect any images already captured. The command selects an available port.

Run a group by its folder name and choose an output subfolder:

```bash
python3 tools/sunstone-screenshots/run-group.py service-and-hosts labs --check
python3 tools/sunstone-screenshots/run-group.py service-and-hosts labs --debug
python3 tools/sunstone-screenshots/run-group.py control-plane-basics labs --debug --keep-open-on-failure
```

Definitions live under `groups/<version>/`. The default is `7.6.0`; use
`--version 7.4.2` for maintenance work:

```bash
python3 tools/sunstone-screenshots/run-group.py service-and-hosts labs --version 7.4.2 --check
python3 tools/sunstone-screenshots/run-pipeline.py --version 7.4.2 --check
```

Each release contains independent manifests, recipes, provisioning settings,
guest scripts, `pipeline.json` and `inventory.csv`. Update the matching release
directory when behavior changes. The 7.6.0 definitions initially copy 7.4.2,
including its VM template and miniONE settings; adjust those settings when the
7.6.0 lab is ready. `--version` selects definitions; it does not change the lab
settings stored in that release's provision files.

Review commands printed by the launchers include the matching inventory. For
manual review, use `review --version 7.4.2` (also supported by `review-commit`),
or select a custom CSV with `--inventory`. When reusing a maintenance lab, pass
the same `--version` along with `--reuse`.

The launcher resolves paths from the repository, so it also works when invoked
by its absolute path from another working directory. Each new run creates
`.sunstone-screenshots/<subfolder>/<group>-YYYYMMDD-HHMMSS/`, using Madrid time.
Nested subfolders such as `labs/enterprise` are supported. A numeric suffix
avoids reusing an existing directory when two runs have the same timestamp.
Change the `OUTPUT_ROOT` constant in `run-group.py` to move the output root.
The existing provisioner creates the run directory and its parent folders.

For live miniONE installation runs, the launcher loads single-line `NAME=value` assignments from the
repository's `.env` file, including `OPENNEBULA_EE_TOKEN`. Quotes, comments and
an optional `export` prefix are supported; values already exported in the
terminal take precedence. Values are read as data without shell expansion or
execution. Ordinary preinstalled runs do not read `.env` or require the repository
token. A group that explicitly sets `oneform_token_env` loads that variable for
OneForm node installation; its frontend still uses the preinstalled image.
The token is never printed. When the group's provisioning settings
use `ssh_local_user`, the launcher prompts with `sudo -v` and automatically
enables `--keep-sudo-alive` in the same process. `--check` validates the group
offline without loading `.env`, prompting for sudo or creating directories.

The launcher accepts `--check`, `--debug`, `--keep-open-on-failure`, `--reuse`,
`--recipe`, `--skip-hooks` and `--keep-sudo-alive`. With `--reuse`, the second positional argument names
an existing run below `OUTPUT_ROOT`; no timestamp is appended:

```bash
python3 tools/sunstone-screenshots/run-group.py service-and-hosts \
  labs/service-and-hosts-20261125-100000 --reuse --debug
```

To debug a single recipe in an existing lab:

```bash
python3 tools/sunstone-screenshots/run-group.py vm-network-and-backups \
  labs/vm-network-and-backups-20261202-094220 --reuse \
  --recipe backup-operations --skip-hooks --debug --keep-open-on-failure
```

`--recipe` accepts a recipe filename or stem, such as `backup-operations.json`
or `backup-operations`, or its path relative to the group, such as
`recipes/backup-operations.json`. Repeat the option to select several recipes.
They run in their normal group order. When a page uses several recipes, only
screenshots belonging to the selected recipes are captured and included in that
run's QA reports. `--check` can validate a selection without contacting the lab.
Unknown or ambiguous recipe names fail before authentication or provisioning.

Selected recipe runs retain the lab after success for further debugging.
Their selected pages still run their usual guest setup and teardown hooks unless
`--skip-hooks` is supplied. With that option, existing fixtures and the Sunstone
browser-theme setting must already be prepared; you manage resource cleanup and
settings restoration manually. Browser login, capture steps and logout still
run. Selection starts each chosen recipe from its beginning; it does not resume
at a previous capture or reconstruct prerequisites from skipped recipes.

Full group runs keep their normal cleanup policy, including VM destruction after
success when `destroyOnSuccess` is enabled. Use `run-pipeline.py` below for the
complete pipeline, or the underlying `bin/sunstone-screenshots` CLI for custom suites
and other operations. Its `run-group`
command also accepts `--recipe` and `--skip-hooks`.

The `cluster-provisioning` group creates a preinstalled frontend and three fresh
dedicated Ubuntu target VMs for real NFS, SSH and recovery workflows. See its
[group README](groups/7.6.0/cluster-provisioning/README.md) for image coverage, resource
sizes, runtime credentials and native OneForm cleanup.

## Whole Pipeline Launcher

Run all ten current groups, in inventory order through Multitenancy:

```bash
python3 tools/sunstone-screenshots/run-pipeline.py --check
python3 tools/sunstone-screenshots/run-pipeline.py
python3 tools/sunstone-screenshots/run-pipeline.py --debug --keep-open-on-failure
```

With no folder argument, this creates
`.sunstone-screenshots/pipelines/pipeline-YYYYMMDD-HHMMSS/`, using Madrid time.
A numeric suffix avoids timestamp collisions. To choose the exact run folder
under `.sunstone-screenshots`, supply it as the optional positional argument:

```bash
python3 tools/sunstone-screenshots/run-pipeline.py pipelines/full-review \
  --debug --keep-open-on-failure
```

An explicit folder is used directly, with no added timestamp, and must be new.
This differs from the group launcher's output-parent argument. Paths must stay
within `OUTPUT_ROOT`, which can be changed at the top of `run-pipeline.py`.
The script finds the repository relative to its own location, so it can also
be launched by absolute path from another working directory.

Each release's `pipeline.json` is its editable ordered list of groups; the default
is [groups/7.6.0/pipeline.json](groups/7.6.0/pipeline.json).
Add new groups there as their manifests and recipes become ready. The launcher
uses the existing suite runner: each group gets its own directory, such as
`01-getting-started`, and a fresh lab. Without `--debug` or
`--keep-open-on-failure`, it runs headlessly. A failed recipe abandons the rest
of its group, destroys that group's lab and continues with the next group after
confirming destruction. Provisioning and guest teardown failures follow the
same cleanup policy. Failed destruction stops the pipeline to avoid leaving
VMs behind while allocating more. Local screenshots, logs and failure messages
remain available to the review tool. The final summary counts completed,
failed and pending groups; any failed group gives the command a nonzero exit
status even when every group was attempted.

With `--debug` or `--keep-open-on-failure`, a failure stops the pipeline and
retains the failing lab. `--keep-open-on-failure` also keeps the failed browser
open at `recipe-debug>` until you finish inspection. Interrupting a run with
Ctrl+C stops execution rather than advancing to another group.

All group files and required tokens are checked before provisioning begins.
The launcher loads `.env` only when a group requires it, including Cluster
Provisioning's `OPENNEBULA_EE_TOKEN`, and prompts for sudo once when required.
Sudo authorization is refreshed throughout the pipeline. `--check` stays
offline and does not load `.env`, prompt for sudo or create output directories.

The final output includes the suite results path and a command to review images
across the whole pipeline, including after a partial run. To debug a failed
group, pass its directory below the pipeline run to `run-group.py` with `--reuse`;
its `--recipe` option remains available for running individual recipes.

## Directory Layout

```text
tools/sunstone-screenshots/
├── bin/sunstone-screenshots          # CLI entry point
├── run-pipeline.py                  # Whole pipeline launcher; optional run folder
├── run-group.py                     # Individual group/recipe launcher
├── groups/
│   ├── 7.4.2/                       # Maintenance definitions
│   │   ├── pipeline.json            # Ordered groups for this release
│   │   ├── inventory.csv            # Document, group and manifest mappings
│   │   └── <group>/                 # Manifests, recipes, provisions and scripts
│   └── 7.6.0/                       # Independent copy; launcher default
├── manifest.example.json             # Example screenshot database
├── recipes/                          # Playwright recipe JSON files
├── requirements.txt                  # Playwright and Pillow capture dependencies
├── schemas/manifest.schema.json      # Manifest shape
└── sunstone_screenshots/             # Python implementation
```

Generated screenshots and QA reports should live under `.sunstone-screenshots/`,
which is ignored by Git.

## Document Catalogue (Offline)

The catalogue connects the CSV document inventory to manifests, recipes, ordered
capture points and baseline image assets. It validates these relationships and
exports a versioned JSON graph for future browser/SQLite consumers. CSV and JSON
definitions remain authoritative; no database or generated catalogue is committed.
This command never provisions VMs, opens a browser, runs hooks, reads lab state,
or requires credentials.

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots catalogue \
  tools/sunstone-screenshots/groups/7.6.0/inventory.csv --check
tools/sunstone-screenshots/bin/sunstone-screenshots catalogue \
  tools/sunstone-screenshots/groups/7.6.0/inventory.csv \
  --output .sunstone-screenshots/catalogue/current.json
```

Exit status is `0` when there are no errors, or `1` for broken relationships.
Pending, external and unresolved documents remain visible and produce warnings,
not errors. JSON is exported even when validation fails so consumers can inspect
incomplete mappings. Without `--output` or `--check`, stdout contains only JSON;
errors are written to stderr. `--check` reports error details and warning counts;
the JSON contains every structured diagnostic.

The CSV requires `title`, `doc`, `manifest` and `automation_status`. Existing
inventories need no migration. An optional `id` column provides a stable document
identity across moves; without it the local Markdown path is the identity, falling
back to `source_page` or the unresolved title when necessary. Do not use CSV row
numbers as identities. Each curated document has one row and an optional manifest.
Manifest and group paths are relative to the CSV; recipe, hook and shared-source
paths are relative to the manifest. Document and image paths are repository-relative.
CLI inventory/output arguments are relative to the working directory; `--repo-root`
sets the root used for resolving the contents of the catalogue.

The JSON has `version`, `inventory`, `valid`, `summary`, `diagnostics` and six entity
lists: `documents`, `manifests`, `recipes`, `screenshots`, `assets`, `groups`.
Relationships refer to entity `id` values. Manifest/recipe/group/asset IDs are
repository-relative paths; screenshot IDs are `<manifest-path>#<screenshot-id>`.
Recipe-local capture IDs remain ordered inside their recipe. An unmapped capture
point can be navigation-only and need not produce a screenshot. Assets expose
inverse links to all consuming documents/screenshots, including `sharedFrom`
reuse. SHA-256 hashes identify source files and baseline image contents without
embedding recipe commands, passwords or provisioning configuration contents.

Checks cover missing files/capture points, duplicate identities, shared producers
and ordering, group membership, mismatched document mappings and screenshots no
longer referenced in Markdown. Image references record their line, light/dark
variant and coverage: `mapped`, `deferred`, `disabled`, `unmapped` (likely Sunstone),
or `unclassified` (other images needing human classification). Known deferred
images retain their reason. Missing assets are errors; incomplete automation is
not. References use the existing Markdown/Hugo scanner, not rendered page analysis.

Add `--discover` to scan `content/` for likely Sunstone pages missing from the CSV.
These appear with `origin: "discovered"` and warnings; heuristics require human
review and never rewrite the inventory. To onboard a page, add its CSV row and
manifest/recipe files, then rerun the catalogue check. Broken catalogue references
must be fixed in the text sources, not in the generated JSON.

Two self-contained, offline examples with expected results and runnable commands
are in [examples/catalogue/README.md](examples/catalogue/README.md). They are
independent of production mappings that may have drifted after documentation moves.
The browser review below consumes this catalogue and saved run results. A SQLite
index is not required and is not implemented.

## Browser Review

The local React/Vite app provides a document list with separate content-change,
dimension-change, missing-image and workflow-status indicators. Each document
opens an ordered list of paired thumbnails. The enlarged comparison includes
zoom, linked scrolling, previous/next navigation and the same Substitute control.
Selections are saved for review. An explicit **Commit images** action or
`review-commit` command applies the selected replacements and commits them to
the target documentation checkout. Reviewing saved runs requires no
OpenNebula or SSH connection.

### Install And Build

Use a Python environment containing the optional review dependencies, and Node.js
22.12+ (or a compatible newer Node release):

```bash
python3 -m venv .sunstone-screenshots/venv-review
. .sunstone-screenshots/venv-review/bin/activate
python -m pip install -r tools/sunstone-screenshots/requirements-review.txt
npm --prefix tools/sunstone-screenshots/review-ui ci
npm --prefix tools/sunstone-screenshots/review-ui run build
```

The app uses React, Vite and Lucide icons. Its bundle and `node_modules` are
ignored; only text source and the package lock are versioned. The backend uses
Python's standard HTTP server on `127.0.0.1`, Pillow and scikit-image. It serves
only the UI, review metadata and registered images, not arbitrary repository or
run files such as `state.json` and `install.log`. Changes require a session token
and cross-origin requests are rejected. Do not expose this development tool on
a public interface.

Some Debian/Ubuntu Python installations need the `python3-venv` package for the
normal environment-creation command. If system pip is already available, the
alternative `python3 -m venv --without-pip --system-site-packages` can create the
environment, whose Python can then run `-m pip install` as above.

### Open A Run

After a group or suite finishes, including a failed run retained for inspection:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots review \
  --run-dir .sunstone-screenshots/labs/getting-started-20261022-120141
```

The command prints its local URL and opens the browser. Use `--no-browser` to
skip opening it, `--port 8766` for another port, or `--port 0` for an automatically
allocated port. Stop the server with Ctrl+C. A suite root resolves each group's
own screenshot directory. `--inventory` selects another CSV catalogue.

To review and update a separate documentation clone, pass its root with
`--target-repo`. Check out the intended branch in that clone before starting:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots review \
  --run-dir .sunstone-screenshots/pipelines/my-run \
  --target-repo /path/to/one-docs-clone
```

The target clone supplies the Markdown references and baseline images. The
inventory, manifests and recipes still come from `--repo-root`, and generated
images still come from `--run-dir`. This also works when the screenshot tool's
repository contains no documentation or baseline images. The target's checked-out
branch is shown in the UI; the tool does not switch branches or push commits.
Omitting `--target-repo` uses `--repo-root` for the documentation too.

For a new standalone capture, `--run-dir` can also point directly to its output
directory containing `capture-results.json`. To associate a custom capture output
with an existing lab directory, use `--replacement-root`. For a legacy capture
with no saved result record, also supply its manifest explicitly:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots review \
  --run-dir .sunstone-screenshots/labs/getting-started-20261022-125938 \
  --replacement-root .sunstone-screenshots/debug/wordpress \
  --manifest tools/sunstone-screenshots/groups/7.6.0/getting-started/validate_the_environment.json
```

New captures write `capture-results.json` under their output root, including
expected image paths and completion/failure after guest teardown. A selection
made with `--id` or `--tag` does not make unrequested outputs appear missing.
Existing `workflow.json` and `suite.json` records are supported without migration.
Old runs without a reliable result record are shown as Unrecorded, not assumed
successful or failed. Pages not reached after an earlier failure show Not run;
unrelated catalogue pages remain visible as Outside run or Unmapped.

Mapped and likely Sunstone images are shown; unrelated unclassified diagrams and
icons remain in the catalogue but are excluded from the review list. Markdown
reference order is used where available. If Markdown was moved or deleted, the
manifest capture order remains inspectable and the document gets a missing-page
warning. This helps diagnose stale workflows before updating their mappings.

### Measure Image Boxes

Open an image comparison, click **Measure box**, and drag across either the
Repository or Replacement image. Release to see the selected box in the image's
original pixels and as percentages. Dragging in either direction works; a drag
outside the image stops at its edges. Fit-mode margins, zoom, scrolling and the
review browser's display density do not change the source-image coordinates.

The coordinate panel provides four copyable JSON snippets: **Clip pixels**,
**Clip percentages**, **Highlight pixels** and **Highlight percentages**. These
use the recipe's existing `screenshot.clip` and `screenshot.highlights` formats.
Each snippet has a Copy button and a selectable, read-only text field. If the
browser blocks clipboard access, the button selects the text for Ctrl+C / Cmd+C.
Click **Clear box** or draw again to replace the measurement. Moving to another
image or refreshing a changed image clears the selection.

Measurements always start at the selected image's top-left corner. Highlights
use this coordinate system directly. Recipe clips use viewport bounds, so use a
full-viewport screenshot when copying clip values. For pixel clips, its pixel
dimensions must also match the recipe viewport; percentage clips work across
display densities. Measurements from an already cropped or element screenshot
are relative to that image, without an offset back to the original viewport.
The widget only copies coordinates; it does not edit images or recipe files.

### Change Metrics

The change score uses scikit-image's
[structural similarity (SSIM)](https://scikit-image.org/docs/stable/api/skimage.metrics.html#skimage.metrics.structural_similarity)
on full-resolution RGBA pixels with an explicit data range of 255:

```text
structural change (%) = 100 * (1 - max(0, SSIM))
```

Identical decoded pixels report exactly `0.00%`, even if PNG encoding differs.
This score is not a percentage of changed pixels or proof of a workflow error.
Colour thresholds are triage hints: up to 2% small, 2-10% intermediate, above 10%
large. Compare the images before deciding. Small nonzero values display `<0.01%`.

Dimension changes are reported independently. Different-size images are **not
resized** to manufacture a similarity score. Missing baseline and missing
replacement images are separate conditions; only outputs expected for this run
or capture selection contribute to the missing-replacement count. Unreadable or
unsupported images get explicit error states. Raster images above 24 megapixels
are rejected for bounded local processing. Shared assets count once in run totals
and appear on each consuming document.

### Substitution Intentions

Substitute toggles a persisted intention in:

```text
<run-dir>/review/substitutions.json
```

It is available in both thumbnail and enlarged views, and disabled when either
image is missing or unreadable. The file records the repository asset path,
replacement path relative to the run directory, both SHA-256 hashes, dimensions,
consuming document IDs and nomination time. It is written atomically with private
permissions, and can be downloaded with Export selections. One shared asset has
one intention affecting all consumers; conflicting candidates for the same target
are rejected. Click a selected Substitute control again to remove it, or clear
the run's selections from the document list.

When `--target-repo` is supplied, selections are stored separately for each
target checkout and branch in `review/targets/<id>/substitutions.json`. The
export includes the target path and branch, so approvals for one clone or branch
are kept separate from another. The default review path remains
`review/substitutions.json` when no target argument is supplied.

Changing either file invalidates its saved intention. The app refuses stale
nomination requests until comparisons are refreshed, and lists stale selections
separately. The file contains no Sunstone passwords or VM state.

### Commit Selected Images

Use **Commit images** in the review header after selecting replacements. Its
dialog shows the target repository, checked-out branch, selected paths and an
editable commit message. Confirming replaces those images and creates a local
Git commit on that branch. Selecting images alone only saves the review choices.

The same operation is available from the terminal:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots review-commit \
  --run-dir .sunstone-screenshots/pipelines/my-run \
  --target-repo /path/to/one-docs-clone \
  --message "docs: update Sunstone screenshots"
```

Use the same target, inventory and replacement-root options as the review session.
Only selected, tracked files below `assets/images/` are included. Unrelated
staged files stay staged, and unrelated working-tree edits are preserved. The
selected target images must have no uncommitted changes. Both recorded image
hashes are checked again before applying replacements; changed images require
refreshing and reviewing the selection again. Switching branches while review
is open requires restarting it for the intended branch.

Git uses the target clone's configured author and hooks. If Git rejects the
commit while the checkout stays unchanged, the original images are restored
and selections remain available for retry. If the checkout changes during the
operation, the error identifies a backup directory containing the originals.
Successful commits clear those selections and record the commit ID in the
review file. Byte-identical selections create no empty commits. No push runs
automatically.

A disposable example using actual Sunstone screenshot copies and browser-check
commands is in [examples/review/README.md](examples/review/README.md).

For UI development, run the Python review server and
`npm --prefix tools/sunstone-screenshots/review-ui run dev`. Vite proxies `/api`
to `http://127.0.0.1:8765`; set `REVIEW_BACKEND_URL` if the backend uses another
port. Normal review uses the built app and needs no Vite development server.

## Local Workflow

### 1. Seed the screenshot inventory

Scan the documentation for likely Sunstone screenshots and export CSV for the
spreadsheet:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots scan \
  --only-sunstone \
  --format csv \
  --output /tmp/sunstone-screenshots.csv
```

The scanner recognizes Markdown image syntax and Hugo `{{< image >}}`
shortcodes, including `path` and `pathDark` variants. It normalizes `/images/...`
references to `assets/images/...` so the inventory can be checked against files
in this repository.

### 2. Curate the manifest

Use the spreadsheet as the human-friendly working view, then convert approved
rows into a manifest like `manifest.example.json`.

Each manifest row answers:

- `doc`: where the screenshot is referenced in the documentation
- `image` and optional `darkImage`: which repo assets will be replaced
- `environment`: what OpenNebula/Sunstone setup is needed
- `recipe` and `capture`: which Playwright workflow creates the image
- `tags`: useful subsets such as `quickstart`, `oneform`, or `networking`

Validate the manifest before capture:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots validate \
  tools/sunstone-screenshots/manifest.example.json
```

### 3. Run recipes against Sunstone

Install Playwright and Pillow when you are ready to run captures:

```bash
python3 -m pip install -r tools/sunstone-screenshots/requirements.txt
python3 -m playwright install chromium
```

For the current MVP, point the runner at an already available Sunstone endpoint:

```bash
SUNSTONE_URL=http://localhost:2616 \
SUNSTONE_USER=oneadmin \
SUNSTONE_PASSWORD=opennebula \
tools/sunstone-screenshots/bin/sunstone-screenshots capture \
  tools/sunstone-screenshots/manifest.example.json \
  --tag quickstart \
  --output-root .sunstone-screenshots/runs/local
```

Recipe captures are executed sequentially within a recipe file, so a wizard can
be represented as one `setup` block followed by ordered `captures`. Manifest
entries point to the capture where the screenshot should be taken.

The sequence example shows this pattern with one recipe and several manifest
entries:

- `manifest.sequence-example.json`
- `recipes/quickstart-vms-sequence.json`

Run the whole sequence with:

```bash
SUNSTONE_URL=http://localhost:2616 \
SUNSTONE_USER=oneadmin \
SUNSTONE_PASSWORD=opennebula \
tools/sunstone-screenshots/bin/sunstone-screenshots capture \
  tools/sunstone-screenshots/manifest.sequence-example.json \
  --tag quickstart-sequence \
  --debug
```

The browser executes the recipe once, in capture order. Each manifest entry
selects one capture point by name, for example `login-page`, `dashboard`,
`instances-menu`, or `vm-templates`.

### Visually debug recipes

To watch a recipe run live in a browser, add `--debug` to the normal capture
command:

```bash
SUNSTONE_URL=http://localhost:2616 \
SUNSTONE_USER=oneadmin \
SUNSTONE_PASSWORD=opennebula \
tools/sunstone-screenshots/bin/sunstone-screenshots capture \
  tools/sunstone-screenshots/manifest.example.json \
  --tag quickstart \
  --debug
```

`--debug` opens a visible browser, slows Playwright actions down, and prints
each recipe step before it runs. For a lighter version that only shows the
browser, use `--headed`. To tune the speed yourself:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots capture \
  tools/sunstone-screenshots/manifest.example.json \
  --tag quickstart \
  --headed \
  --slow-mo 1000
```

For step-by-step debugging with Playwright Inspector:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots capture \
  tools/sunstone-screenshots/manifest.example.json \
  --tag quickstart \
  --debug \
  --pause-after-step
```

You can also pause around one specific step in the recipe:

```json
{ "action": "hover", "selector": "[data-cy='sidebar-paper']:visible .sidebar-header", "pauseAfter": true }
```

Use this when a recipe fails before you can inspect the page:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots capture \
  tools/sunstone-screenshots/manifest.example.json \
  --tag quickstart \
  --debug \
  --keep-open-on-failure
```

The failure details are printed before pausing. Press Enter in the terminal when
inspection is finished so logout and guest cleanup can run before another attempt.

The same option works for complete `run-group` and `run-suite` executions. For
example, to provision a new getting-started lab and stop at a failing browser step:

```bash
sudo -v
tools/sunstone-screenshots/bin/sunstone-screenshots run-group \
  tools/sunstone-screenshots/groups/7.6.0/getting-started/group.json \
  --run-dir ".sunstone-screenshots/labs/getting-started-$(date +%Y%m%d-%H%M%S)" \
  --debug --keep-open-on-failure --keep-sudo-alive
```

While paused, the browser remains at the failed state: recipe logout, browser
closure and manifest guest teardown have not run. Inspect it before pressing
Enter; cleanup then runs and the failed lab is retained. Do not start another
workflow against that lab while inspection is paused. This option does not
open or retain a browser for provisioning/guest-setup errors before browser
launch, or for guest-teardown errors after the browser has closed.

### Debug selectors

Use the selector debugger when a recipe cannot find or fill fields:

```bash
SUNSTONE_URL=http://localhost:2616 \
tools/sunstone-screenshots/bin/debug-selector \
  --recipe tools/sunstone-screenshots/recipes/quickstart-landing.json
```

The debugger opens the page, prints all input-like elements, then reports how
many elements each recipe selector matches with useful attributes such as
`name`, `type`, `placeholder`, labels, visibility, and bounding boxes.

To test a single selector and try filling it:

```bash
SUNSTONE_URL=http://localhost:2616 \
tools/sunstone-screenshots/bin/debug-selector \
  "input[name='user']" \
  "input[name='token'], input[type='password']" \
  --try-fill "input[name='user']" oneadmin \
  --try-fill "input[name='token'], input[type='password']" opennebula
```

Add `--pause` to open Playwright Inspector after the report is printed.

### 4. Review replacements

Generate a static visual QA report:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots qa-report \
  tools/sunstone-screenshots/manifest.example.json \
  --replacement-root .sunstone-screenshots/runs/local \
  --output .sunstone-screenshots/qa/index.html
```

Open `.sunstone-screenshots/qa/index.html` in a browser. The report shows the
current checked-in screenshot next to the replacement. Approve/reject choices
are stored in browser local storage for quick review during a local run.

Once the run is accepted, copy the generated `assets/images/...` tree from the
run directory into the repository and review the Git diff.

## Recipe Format

Recipes are JSON files with optional `setup` steps and ordered `captures`.

```json
{
  "id": "example-workflow",
  "setup": [
    { "action": "goto", "url": "${SUNSTONE_URL}" }
  ],
  "captures": [
    {
      "id": "first-step",
      "steps": [
        { "action": "click", "role": "button", "name": "Create" },
        { "action": "waitForSelector", "selector": "[data-testid='wizard']" }
      ],
      "screenshot": {
        "selector": "body"
      }
    }
  ]
}
```

Supported actions in the initial runner:

- `goto`
- `waitForSelector`
- `waitForURL`
- `waitForLoadState`
- `waitTime`
- `hover`
- `moveMouse`
- `defocus`
- `setColorScheme`
- `pause`
- `click`
- `switchToPage`
- `fill`
- `press`
- `evaluate`

### Locator Format

Recipe steps can locate elements in two different ways.

The recommended style uses Playwright's user-facing locators. These are not
written as one selector string; they use recipe keys that map to Playwright
locator methods:

```json
{ "action": "click", "role": "button", "name": "Sign In Now", "exact": true }
{ "action": "click", "dataCy": "login-button" }
{ "action": "fill", "label": "Username", "value": "${SUNSTONE_USER}" }
{ "action": "fill", "text": "Username", "value": "${SUNSTONE_USER}" }
```

These correspond roughly to Playwright code like:

```js
await page.getByRole("button", { name: "Sign In Now", exact: true }).click();
await page.getByLabel("Username").fill(user);
await page.getByText("Username").fill(user);
```

The `dataCy` key is a convenience added by this screenshot runner for Sunstone
elements that have Cypress-style `data-cy` attributes. This recipe step:

```json
{ "action": "click", "dataCy": "login-button" }
```

is equivalent to this selector step:

```json
{ "action": "click", "selector": "[data-cy='login-button']" }
```

If the `data-cy` attribute is on a specific button, both of these work:

```json
{ "action": "click", "dataCy": "login-button" }
{ "action": "click", "selector": "button[data-cy='login-button']" }
```

If the `data-cy` attribute is on a wrapper around the button, select the button
inside it:

```json
{ "action": "click", "selector": "[data-cy='login-actions'] button:has-text('Sign In Now')" }
```

To discover available Cypress attributes on the current page, run:

```bash
SUNSTONE_URL=http://localhost:2616 \
tools/sunstone-screenshots/bin/debug-selector "[data-cy]"
```

For the Sunstone login button, prefer:

```json
{
  "action": "click",
  "role": "button",
  "name": "Sign In Now",
  "exact": true
}
```

The lower-level style uses a `selector` string. In this runner, `selector` is
passed to Playwright's `page.locator(selector)`, so it uses Playwright CSS/XPath
selector syntax:

```json
{ "action": "click", "selector": "button:has-text('Sign In Now')" }
{ "action": "click", "selector": "[data-cy='login-button']" }
{ "action": "fill", "selector": "input[name='user']", "value": "${SUNSTONE_USER}" }
{ "action": "fill", "selector": "input[type='password']", "value": "${SUNSTONE_PASSWORD}" }
{ "action": "waitForSelector", "selector": "[data-testid='wizard']" }
```

Useful selector string patterns:

- `input[name='user']`: element type plus attribute match.
- `input[type='password']`: password input by type.
- `[data-cy='login-button']`: any element with a Cypress `data-cy` attribute.
- `button[data-cy='login-button']`: a button with that `data-cy` attribute.
- `[data-cy='login-actions'] button`: a button inside a `data-cy` wrapper.
- `[data-testid='login-button']`: any element with a stable test id.
- `button:has-text('Sign In Now')`: button containing visible text.
- `button:has-text('Sign In Now'):visible`: same, but only visible matches.
- `css=button:has-text('Sign In Now')`: explicit CSS selector prefix.
- `xpath=//button[contains(., 'Sign In Now')]`: explicit XPath selector prefix.

In CSS selectors, a comma means "or". For example,
`input[name='user'], input[type='text']` matches the username field and every
text input. Since the runner uses the first match for `click` and `fill`, broad
fallbacks can accidentally fill the wrong field. Prefer a single stable selector
when possible, or use a fallback only when both sides identify the same field.

For the current Sunstone sidebar, hover its visible drawer header:

```json
{ "action": "hover", "selector": "[data-cy='sidebar-paper']:visible .sidebar-header" }
```

`[data-cy='sidebar']` is a layout wrapper and can have an empty bounding box even
while the fixed-position drawer is visible. Adding `:visible` to that wrapper
does not give it a hover target. The header inside `sidebar-paper` is visible
and owns the event that expands the menu. The drawer center can be empty space
without an expansion handler. `:visible` also excludes any hidden drawer copy
before the runner selects its first match. Increasing the timeout or forcing a
hover on a non-visible wrapper will not fix this target mismatch.

Sidebar parent items are toggles, not idempotent "open" commands. Successful VM
instantiation already redirects to `/vm` and expands the active Instances menu.
Clicking Instances again closes it. After Finish, use
`{ "action": "waitForURL", "url": "**/vm", "timeout": 60000 }` and then wait for
the VM row to reach RUNNING instead of repeating the sidebar navigation.

Good references:

- Playwright locators: https://playwright.dev/docs/locators
- Playwright CSS/XPath and other selector strings:
  https://playwright.dev/docs/other-locators
- MDN CSS selectors reference:
  https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_selectors

Prefer role, label, placeholder, or `data-testid` locators where possible.
Text/CSS selectors are useful for early prototypes, but they are more fragile
during UI copy or DOM structure changes.

### Theme, Defocus, and Cropping

When a manifest entry has both `image` and `darkImage`, the runner captures the
same capture point twice. Before writing each file it now applies the matching
browser color scheme:

- `image` uses Playwright `color_scheme="light"`
- `darkImage` uses Playwright `color_scheme="dark"`

If Sunstone needs extra UI actions to settle or toggle the visible theme, add
`themeSteps` to the recipe, capture, or `screenshot` block. These steps run
immediately before the screenshot for that variant:

```json
{
  "themeSteps": {
    "light": [
      { "action": "waitTime", "timeout": 250 }
    ],
    "dark": [
      { "action": "waitTime", "timeout": 250 }
    ]
  }
}
```

`themeSteps` can use normal recipe actions, so if Sunstone requires clicking a
theme toggle rather than only responding to browser color scheme, put those
clicks in the `dark` or `light` list.

For menus that close when the theme changes, put the menu-opening actions in
the capture's `themeSteps` for **both** variants. Ordinary capture `steps` run
once; theme steps run after the color scheme changes and before capturing and
highlighting each image. Recipe-level theme steps run first, followed by those
on the capture and its `screenshot` block. The `nic-security-menu` capture in
`groups/7.6.0/vm-network-and-backups/recipes/vm-instances.json` shows this pattern:
dismiss any existing menu with Escape, reopen it, wait for the option and hover
it. The following capture also resets the menu so it works when the preceding
image is filtered out.

To move the mouse away from hover-opened menus, use viewport percentages:

```json
{ "action": "defocus", "xPercent": 50, "yPercent": 50 }
```

`defocus` and `moveMouse` both move the mouse. They accept either percentages or
pixels:

```json
{ "action": "moveMouse", "xPercent": 95, "yPercent": 50 }
{ "action": "moveMouse", "x": 1200, "y": 500 }
```

Percentage coordinates are based on the current viewport. `xPercent: 0` is the
left edge, `xPercent: 100` is the right edge, `yPercent: 0` is the top, and
`yPercent: 100` is the bottom.

To crop a screenshot to a screen region, add a `clip` object to the screenshot
configuration. Percent bounds are usually best for screenshots that may run at
different viewport sizes:

```json
"screenshot": {
  "selector": "body",
  "clip": {
    "leftPercent": 0,
    "rightPercent": 100,
    "topPercent": 8,
    "bottomPercent": 92
  }
}
```

Pixel bounds are also supported:

```json
"screenshot": {
  "clip": {
    "left": 240,
    "right": 1440,
    "top": 80,
    "bottom": 900
  }
}
```

The bounds are left/right/top/bottom, not x/y/width/height. If `clip` is set,
the crop is taken from the viewport and takes precedence over `selector` and
`buffer`.

To add padding around an element screenshot, use `selector` with `buffer`.
A single number applies to all sides. A four-value list specifies
**[top, right, bottom, left]**, in CSS pixels:

```json
"screenshot": {
  "selector": "[data-cy='details-panel']:visible",
  "buffer": [15, 80, 15, 15]
}
```

This adds 15 pixels above, below and to the left, and 80 pixels to the right.
`"buffer": 15` is equivalent to `"buffer": [15, 15, 15, 15]`.
Values must be nonnegative finite numbers; the default is `0`. Screenshot
buffers apply only when `selector` is set and `clip` is absent.

To redact credentials or other sensitive content without changing the live UI,
add `maskSelectors` to the capture's `screenshot` options:

```json
"screenshot": {
  "selector": "body",
  "maskSelectors": ["[data-cy='tab-content-kubeconfig'] .code-container"],
  "maskColor": "#dce5e7"
}
```

Each mask selector must match a visible element. A missing/hidden mask target
fails the capture rather than saving an unredacted screenshot. Masks work with
element, full-page, cropped and buffered screenshots. `maskColor` is optional
and defaults to the grey shown above.

### Highlight Boxes

Add a `highlights` list to a capture's `screenshot` options. Multiple boxes can
use any combination of pixel corners, percentage corners and element locators:

```json
"screenshot": {
  "selector": "body",
  "highlights": [
    {
      "x1": 120, "y1": 80,
      "x2": 360, "y2": 160
    },
    {
      "x1Percent": 65, "y1Percent": 10,
      "x2Percent": 90, "y2Percent": 20,
      "color": "#0088ff",
      "width": 5
    },
    {
      "selector": "[data-cy='label-panel-create']:visible",
      "buffer": 6
    }
  ]
}
```

Every box defaults to a **red, 3-pixel outline** with no fill. Set `color` to a
color name such as `red` or `orange`, or a hex value such as `#ff0000`. Set
`width` to a positive integer to change the outline thickness for that box.

`x1`/`y1` identify the top-left corner; `x2`/`y2` identify the bottom-right outer
edge. Pixel and percentage coordinates refer to the **final captured image**,
after cropping. Percentage values range from 0 to 100, so a box from 0/0 to
100/100 outlines the whole image. Bottom-right must be below and to the right
of top-left. Image dimensions and existing transparency are preserved.

For element boxes, `buffer` adds space around the element and defaults to `0`.
Use a single number for all sides or a four-value list in
**[top, right, bottom, left]** order, such as `"buffer": [15, 80, 15, 15]`.
Each value must be a nonnegative finite number.
Both this buffer and `width` are measured in output-image pixels, including on
high-DPI captures. The runner translates the element's position through the
capture's crop, scroll position and device scale automatically. Element boxes
also accept the existing locator forms:

```json
{ "dataCy": "label-panel-create", "buffer": 6 }
{ "role": "button", "name": "Save", "exact": true, "color": "orange", "width": 4 }
{ "label": "Name", "exact": true, "buffer": 4 }
{ "text": "Create New", "exact": true }
```

Use exactly one locator per box. It must match exactly one visible element with
a nonempty bounding box; use `:visible` or a more specific selector when needed.
Locator strings support the same `${VARIABLE}` substitution as recipe steps.
Outlines are drawn inside their specified bounds and clipped at image edges.
A box completely outside the captured image fails the capture.

Highlights are applied to the image after Playwright captures it, using Pillow.
They do not insert page elements, alter layout or persist into later captures.
They work with `selector`, screenshot `buffer`, `clip`, `fullPage`, light/dark
variants and credential masks. Masks are applied before highlighting. Invalid
definitions fail offline validation; missing or ambiguous runtime targets fail
without publishing an unannotated replacement. An empty `highlights` list, or
omitting it, keeps the existing capture behavior.

### New Tabs

Some Sunstone actions open a new browser tab, such as a VNC console. Mark the
step that opens the tab with `opensPage: true`; the runner will wait for the new
tab and make it the active page for later steps and screenshots:

```json
{
  "action": "click",
  "selector": "button[data-cy$='-vnc']",
  "opensPage": true,
  "newPageWaitForLoadState": "domcontentloaded"
}
```

Any following `waitTime`, `waitForSelector`, or `screenshot` will use the new
tab. If the tab is already open and you just need to switch to it:

```json
{ "action": "switchToPage", "target": "last" }
```

Supported `switchToPage` targets are `last`, `first`, `previous`, or an explicit
zero-based page `index`:

```json
{ "action": "switchToPage", "index": 1 }
```

## VM Provisioning Path

Install `requirements-provision.txt` in your Python environment:

```bash
python3 -m pip install -r tools/sunstone-screenshots/requirements-provision.txt
```

Configure `provision.example.json` for the outer (local) OpenNebula installation:

- `provision_mode`: `preinstalled` boots an existing miniONE baseline;
  `minione` installs into a clean OS template. Omitting this setting retains
  the original `minione` behavior. The supplied configurations now use
  `"provision_mode": "preinstalled"` and `"template_id": 176`, containing
  OpenNebula EE 7.4.2. Each run still
  creates a separate VM, with the usual capture and cleanup policy.
- `endpoint` and `auth_file`: outer XML-RPC endpoint and credential file.
- `template_id`: select a preinstalled baseline or a clean OS template according
  to `provision_mode`. Baseline disk Images must be non-persistent so test VMs
  use independent copies. The template's network
  and disk configuration are used unchanged. CPU and memory are inherited unless
  `vm_resources` overrides are provided. Start with 4 vCPUs, 8 GiB RAM and 40 GiB
  disk for a small lab, adjusting for workloads.
- `vm_resources`: optional per-instance capacity overrides, for example
  `{"cpu": 4, "vcpu": 4, "memory_mb": 16384}`. `cpu` is a finite positive
  number of CPU units; `vcpu` and `memory_mb` must be positive integers (memory
  is in OpenNebula MB units). Only specified attributes are merged into the new
  VM during template instantiation. The stored OpenNebula template is not
  updated, and neither are existing VMs. Without this object, provisioning uses
  the template exactly as before. These requests require available outer-cloud
  capacity; they do not enable nested KVM or increase the template's disks.
- The template must already contextualize SSH access for `ssh_user`/`ssh_key`.
  Non-root users need passwordless sudo. The runner requires local OpenSSH.
  By default, `ssh_key` is a private key readable by your local runner account, not
  necessarily the OpenNebula service account's key in `/var/lib/one/.ssh`.
  Configure the matching public key in the VM template's SSH contextualization
  for the guest user named by `ssh_user`. Setting a private-key path here does
  not inject its public key into the guest. The outer API credential in
  `auth_file` is separate from SSH authentication.
- The example uses `ssh_local_user: "oneadmin"` to run only the local SSH
  subprocess through `sudo -n -H -u oneadmin -- ssh`. The guest login remains
  `ssh_user: "root"`; API access, downloads and output files still belong to the
  runner. In this mode `ssh_key` and `ssh_known_hosts` must be absolute paths
  accessible to `oneadmin`. The known-hosts file's parent directory must exist
  and be writable by that account. Configuration checks key readability via
  `sudo -n -H -u oneadmin -- test -r /var/lib/one/.ssh/id_rsa` before allocation.
  Sudo must authorize both commands without prompting: for local interactive
  use, run `sudo -v` in the same terminal before provisioning or capture.
  A long installation, appliance download or browser inspection can outlast
  cached authorization. For interactive local runs, add `--keep-sudo-alive`
  after running `sudo -v` in the same terminal. This option is supported by
  `provision`, `capture`, `run-group` and `run-suite`. It validates the existing
  authorization with noninteractive `sudo -n -v`, then refreshes it every minute
  until the command exits, including through guest teardown. The refresh thread
  stops on completion, errors or interrupts; it never prompts for a background
  password or changes sudo policy. `--check` does not start a refresh thread.
  If renewal is denied, a warning is printed and later guest commands can still
  fail. Normal sudo cache expiry applies again after the command exits.
  Unattended runs need administrator-configured sudo policy. Do not grant
  unrestricted passwordless sudo merely for this tool. Remove `ssh_local_user`
  to use your own key instead.
- Enable nested virtualization on the outer host and expose it to the VM.
  Installation fails if `/dev/kvm` is absent; miniONE's emulation fallback is
  not the intended environment for these KVM workflows.
- `disable_automatic_updates`: optional boolean, default `false`. The supplied
  Ubuntu lab configurations enable it to prevent unattended upgrades from
  restarting OpenNebula, MariaDB, SSH or networking during capture. After
  cloud-init completes and before installation or baseline preparation, the guard sets
  `APT::Periodic::Enable "0"`, stops APT scheduling timers, masks those timers
  and their services, and waits for any running scheduled APT job to finish.
  It does not stop the package services, kill package processes, remove locks,
  or change the laptop's update policy. Waiting uses the existing
  `install_timeout` budget and is recorded in `install.log` for installation,
  or the `boot_timeout` budget and `prepare.log` for preinstalled runs.
  This currently covers APT guests only; other distributions are logged as
  skipped. The configuration and masks persist in the guest, including across
  reboots. Use this only for disposable screenshot labs, not production VMs.
- `install_timeout`: installation command timeout in seconds, default `7200`
  (two hours), allowing time for Alpine and OneKS image downloads. The supplied
  provisioning configurations use this limit. Changes apply to new runs;
  an already running installer keeps its original timeout.
- `management_nic_id`: NIC whose IPv4 address is reachable from the runner.
- `minione_script`: in `minione` mode, an HTTP(S) URL or local path to a miniONE script, preferably
  from a pinned release/commit. For example:
  `https://github.com/OpenNebula/minione/releases/download/v7.4.2/minione`.
  The supplied configurations retain this installer with version `7.4.2`,
  `minione_token_env: "OPENNEBULA_EE_TOKEN"`, no internal repository override,
  and `minione_force: false` for switching back to installation using Enterprise
  Edition packages. These installer settings are unused in `preinstalled` mode.
  The installer release identifies the script;
  `opennebula_version` selects the package repository.
  URL downloads follow redirects and are saved as `minione` in the run directory
  before allocating a VM. The source URL and downloaded SHA-256 are recorded in
  state; installation transfers that exact copy over SSH. Download failures stop
  provisioning before allocation. `--check` validates configuration locally and
  does not download or verify URL availability. Local file paths resolve relative
  to the configuration file; `~` works.
- `opennebula_version`: release to install in `minione` mode, or the expected
  installed package version in `preinstalled` mode. Preinstalled preparation
  rejects a mismatched version; `7.4` accepts maintenance releases in that series,
  while `7.4.2` selects that maintenance release. Optional `repo_base` is passed to
  miniONE's `--repo-base`; internal repository layout must match that installer.
  For development captures, an example Ubuntu 24.04 nightly base is
  `http://172.20.0.1/build/7.5-nightly/ubuntu2404/repo`. miniONE appends
  `/Ubuntu/24.04` and, in the development installer used previously, derives the version from the
  URL's `build/7.5` component, overriding `--version`.
  When switching to development packages, select an installer compatible with
  that build: revision `6cc1d37a122b3edca3e3f105c15f40f47ca33c6a` adds the
  OneKS TPROXY port `10780` missing from the `v7.4.0` release asset.
- `minione_force`: boolean, default `false`. Passes miniONE's `--force` to
  override its supported-version guard for nightly builds. This also affects
  other overridable checks and is not a guarantee of package compatibility.
  For released packages, set `repo_base` to `null`, `minione_force` to `false`
  and `opennebula_version` to the desired supported release.
- `minione_token_env`: in `minione` mode, an optional environment variable name containing the
  Enterprise Edition repository token. The supplied configurations use
  `OPENNEBULA_EE_TOKEN`; export it before provisioning or checking configuration.
  The runner passes its value as miniONE's `--enterprise <token>` over SSH stdin.
  A missing, empty or multiline token fails validation before VM allocation.
  Only the variable name is saved in `state.json`; the token value stays out of
  configuration and state. It is passed in miniONE's guest process arguments
  and may appear in its private `install.log` or guest repository configuration.
  Omit this setting or use `null` for Community Edition.
- `minione_password`: optional password for the guest's `oneadmin` Sunstone
  account. Omit it or use `null` to let miniONE generate a random password.
  For an isolated disposable debugging lab, set `"minione_password": "opennebula"`
  and log in as `oneadmin`. Do not use this simple password on exposed systems.
  The password is stored in the configuration and private `state.json`, may
  appear in miniONE's private `install.log`, and is passed in miniONE's guest
  process arguments. Keep real passwords out of version control and restrict
  local configuration permissions (for example, `chmod 600 <config-file>`).
- `sunstone_port`: HTTP port miniONE configures (default 80).

During installation, the guest needs access to package repositories and the miniONE Marketplace
dependencies. Preinstalled provisioning skips installer downloads, package installation
and appliance downloads. Capture workflows may still download their own appliances.
A runner-side sshuttle connection alone does not provide guest
access; arrange routing/proxy access separately. Keep inner and outer network
ranges distinct. Configuration files and recipes are trusted executable inputs.

The preinstalled path waits for SSH and cloud-init, checks nested KVM and the
installed OpenNebula version, and rejects saved screenshot workflow markers.
It updates the management addresses for the miniONE API and OneKS TPROXY entries,
refreshes hostname resolution and the configured Sunstone port, starts the core
services and synchronizes the KVM host's remote scripts. The original OneGate
gateway address is preserved. It then checks the inner API, a monitored KVM host
and Sunstone HTTP access. Preparation output is saved in private `prepare.log`.
A failed preparation retains the VM and does not fall back to running miniONE.
The baseline must contain a complete miniONE installation, including its API and
OneKS proxy configuration and downloaded appliances.

The previous four provision files are preserved byte-for-byte under
[`backups/provisioning-20261125-153822/`](backups/provisioning-20261125-153822/),
with their relative paths and a `SHA256.json` manifest. To reinstall with miniONE,
set `"provision_mode": "minione"` and select a clean OS template such as the
previous `"template_id": 80`; the installer settings remain in each active file.
Alternatively, restore the corresponding backup, which defaults to `minione` mode.
The group launcher then loads the Enterprise token from `.env` as before.

Validate local settings, then provision into a new run directory. No Enterprise
repository token is required for the supplied preinstalled configuration:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots provision \
  tools/sunstone-screenshots/provision.example.json \
  --run-dir .sunstone-screenshots/labs/minione-01 --check

tools/sunstone-screenshots/bin/sunstone-screenshots provision \
  tools/sunstone-screenshots/provision.example.json \
  --run-dir .sunstone-screenshots/labs/minione-01
```

Provisioning records the VM ID immediately, waits for running state and SSH,
prepares the baseline or installs miniONE, then checks the inner API, a monitored KVM host and HTTP access
to Sunstone. It retains the lab after success or failure. `state.json` records
progress/configuration; `install.log` includes installer output and the installed
package inventory in `minione` mode, and `prepare.log` records preinstalled preparation.
These are private files: miniONE output can include passwords.
By default each run uses a dedicated SSH known-hosts file. With `ssh_local_user`,
the configured `ssh_known_hosts` file is shared across runs instead. New runs
record a unique `host_key_alias` based on the VM name, so recycled IP addresses
do not collide with previous labs. SSH accepts the first key for that alias and
checks it on later connections; changed keys within a run are still rejected.
Older runs without an alias retain their existing IP-based checks. Do not remove
an old key without independently verifying the replacement VM's identity.

Inspect, capture, and destroy that run explicitly:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots status \
  --run-dir .sunstone-screenshots/labs/minione-01

tools/sunstone-screenshots/bin/sunstone-screenshots capture \
  tools/sunstone-screenshots/manifest.minione.json \
  --run-dir .sunstone-screenshots/labs/minione-01 \
  --output-root .sunstone-screenshots/labs/minione-01/screenshots --debug

tools/sunstone-screenshots/bin/sunstone-screenshots destroy \
  --run-dir .sunstone-screenshots/labs/minione-01
```

Capture reads the inner oneadmin credentials over SSH and sets the three
`SUNSTONE_*` variables for the capture invocation. Outer credentials stay local.
Destroy checks the recorded VM name and ID, requests hard termination of that VM
(including its nested guests), and waits for DONE. Logs and screenshots remain.
Existing run directories cannot be provisioned again: after investigating a
failure, destroy the lab and start a fresh run. An interrupted allocation may
require finding the unique recorded VM name in the outer cloud if no ID was saved.
An SSH installation timeout does not guarantee guest processes have stopped.

### Troubleshooting SSH Readiness

`Timed out waiting for SSH and sudo` means the guest readiness check failed,
before miniONE installation started. The timeout includes the last SSH error,
also retained as `ssh_error` in `state.json`.

- `Permission denied (publickey)`: check that `ssh_user` is the guest account
  receiving the public key corresponding to `ssh_key`. Setting `ssh_key` only
  chooses the local private key; it does not inject its public key into the VM.
  In the source template's Context section, include your `.pub` file's contents
  in `SSH_PUBLIC_KEY`, preserving existing keys that are still needed. The guest
  image must support OpenNebula contextualization. Template changes apply to
  newly instantiated VMs, not automatically to the retained VM.
- Connection timeout or refusal: check the selected management NIC, routing,
  guest boot progress, firewall and SSH service.
- A sudo password or permission error: the configured non-root guest account
  needs passwordless sudo; SSH authentication alone is not sufficient.

Do not make the OpenNebula service account's private key broadly readable or
run the entire automation with sudo to bypass a local key permission problem.
After correcting the template, clean up the failed lab with `destroy` when no
longer needed and provision with a new run directory.

### Troubleshooting Inner Readiness

After miniONE completes, provisioning requires a responding inner API and at
least one KVM host in MONITORED state (`STATE=2`). A host in INIT (`STATE=0`)
has not completed initial monitoring, even if Sunstone login works. The timeout
includes the last check's error and saves it as `services_error` in `state.json`:
SSH/sudo failures, invalid XML and missing or unmonitored hosts are reported
separately. Host monitoring errors are included when available in the host XML.

Inside the retained lab VM, inspect the host and monitor logs as root:

```bash
su - oneadmin -c 'onehost show 0'
tail -n 80 /var/log/one/monitor.log
tail -n 80 /var/log/one/oned.log
```

To request another monitoring update for the miniONE localhost host:

```bash
su - oneadmin -c 'onehost forceupdate 0'
```

The host must actually become MONITORED before browser workflows can proceed.
A failed suite remains stopped while the guest is investigated. Sudo credentials
can also expire during installation; a `sudo: a password is required` diagnostic
refers to the SSH transport when using local `ssh_local_user: "oneadmin"`.

This first backend supports one VM and miniONE. Multi-host installation, automatic
repository tunnels, custom seeding and restarting a partial installation are not
implemented. A suite can resume after a completed installation stops at readiness
checks, as described below.
The older manifest `provisionCommand`/`teardownCommand` fields remain descriptive;
the CLI commands above perform provisioning explicitly.

## Authoring Guidelines

### Page Manifests and Shared Labs

Each release's `inventory.csv` is its page inventory imported from the release spreadsheet.
It preserves the source URL, assignment, priority, manual status, comments and
reported UI issues. `automation_status` is separate from the historical `Merged`
status: `pending` means no recipe yet, `draft` means incomplete/unverified,
`needs-path` means the page could not be resolved, and `external` means it is
outside this repository. Paths in `doc` are repository-relative; `group` and
`manifest` are relative to `tools/sunstone-screenshots`. Blank mappings are not
executable workflows. Section records are retained as labels on page rows.

### Getting Started Pages (Inventory Rows 2-5)

`groups/7.6.0/getting-started/group.json` contains one manifest per documentation page
and shares one disposable miniONE VM between these ordered workflows:

| Manifest | Captures |
| --- | --- |
| `deploy_opennebula_onprem_with_minione.json` | Login, dashboard, network navigation/details, Alpine template and instantiation wizard, running VM, VNC console: nine captures with light/dark variants. |
| `deploy_opennebula_on_aws.json` | References the same nine image pairs through `sharedFrom`; no AWS resources are provisioned and the Alpine workflow is not repeated. |
| `deploy_opennebula_onprem_with_poc_iso.json` | Current EE PoC ISO guide: eight network-wizard captures, from the dashboard through VXLAN configuration, IPv4 address range and context. Later Linux/template and Windows examples are explicitly deferred. |
| `validate_the_environment.json` | Host, cluster, datastore and network details, followed by the complete WordPress import and instantiation workflow: 22 captures with light/dark variants. |

All entries start as `draft` until tested against the target build and visually
approved. Coverage is checked against the Markdown image references in tests.
The group produces 70 distinct replacement files and four per-page QA reports.
AWS console images, ISO boot/installer screens, inline button icons, and the
WordPress website screenshot are outside this Sunstone automation's scope.
Existing documentation image files are not modified during capture.

The miniONE, AWS and validation manifests target the current
`content/getting_started/install_opennebula/evaluation/` pages. The ISO manifest
keeps its existing filename and group position but now targets
`content/solutions/engineering_blueprints/ee_poc/ee_poc_iso.md`, not the removed
Community Edition guide. `inventory.csv` points to these current source files;
its `source_page` URLs retain the historical spreadsheet references.

Review this group's **own** `provision.json` before running: set the outer VM
template and internal build repository as needed. It starts with the same
settings as `provision.example.json` but does not track later changes to that
file. Start sshuttle and the repository proxy as required by your setup.
Allow disk space and download time for the WordPress appliance, and enough
nested-virtualization capacity to run WordPress and Alpine together.

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots run-group \
  tools/sunstone-screenshots/groups/7.6.0/getting-started/group.json \
  --run-dir .sunstone-screenshots/labs/getting-started-01 --check

sudo -v
tools/sunstone-screenshots/bin/sunstone-screenshots run-group \
  tools/sunstone-screenshots/groups/7.6.0/getting-started/group.json \
  --run-dir .sunstone-screenshots/labs/getting-started-01 --debug
```

Review `<run-dir>/qa/001.html` through `004.html` against the originals.
With the debug flags shown above, a failure retains the lab and its logs;
success destroys it after every page, cleanup hook and report succeeds.
Without debug/keep-open flags, a failed group also destroys its lab. Use a new
run directory for a fresh run.
The global pipeline begins with this group.

The miniONE page creates one Alpine VM and removes it after the VNC capture.
The VNC recipe opens the VM's information drawer, clicks the overflow menu,
hovers over **Console**, and selects **VNC**. It switches to the newly opened
tab, captures the console, then returns to the Sunstone tab to log out.
The validation page imports WordPress
through Sunstone, waits for the **local image** to reach READY, attaches `vnet`,
deploys WordPress and creates an Alpine VM to match the two-VM final image.
Setup hooks replace stale markers and do not block on existing fixture names.
A retry starts a new record of the current lab; manually clean up leftovers or
start a fresh lab from the preinstalled image when necessary. Older resources
and settings are not adopted by the new attempt. OpenNebula creation commands
can still reject duplicate names. `run-group --reuse` can rerun a failed group
on a ready retained lab with matching provisioning settings.

Guest teardown checks the workflow invocation, baseline IDs, owner and
VM/template/image dependencies before terminating the WordPress VM and deleting
its template/image. Alpine cleanup uses the existing guarded helper scripts.
No pre-existing WordPress resource with the intended name is silently reused.

The active ISO recipe, `recipes/ee-iso-network.json`, fills an unsubmitted form;
it does not install the EE ISO, enable FRR/EVPN, or create an operational VXLAN
network. The `vlan_100` name and illustrative `enX0` interface follow the current
guide, not the lab's actual interface. The default miniONE cluster is used.
The form is cancelled before logout so the next page inherits no new network.
The EE guide's remaining 48 distinct Sunstone images are listed individually
under `deferredScreenshots`: they need the PoC Linux image/template or Windows
ISO/driver fixtures and guarded resource setup/cleanup. A successful run does
not imply that these deferred examples have been tested.

The old CE ISO network and vLLM recipes are retained unchanged under
`recipes/legacy/`, with migration notes. They are not referenced by active
manifests; the EE guide has no GPU or vLLM section. No old screenshot is silently
mapped to an unrelated new example.

Page setup temporarily sets the lab oneadmin user's Sunstone scheme to `system`
so browser color-scheme emulation applies even to wizard captures. Other user
settings are preserved and the original template is restored at teardown.
Do not change that user's settings concurrently during a page capture.

If an earlier version stopped at the first setup hook with
`oneuser update 0 /dev/stdin` and `argument 1 must be one of file`, both theme
hooks now use `oneuser update 0` with the template piped to standard input.
Omitting the optional filename selects the CLI's stdin support; passing
`/dev/stdin` explicitly incorrectly triggers regular-file validation. To recover
that specific failure without provisioning another VM:

```bash
sudo -v
python3 tools/sunstone-screenshots/groups/7.6.0/getting-started/scripts/recover-theme.py \
  --run-dir .sunstone-screenshots/labs/getting-started-01

tools/sunstone-screenshots/bin/sunstone-screenshots run-group \
  tools/sunstone-screenshots/groups/7.6.0/getting-started/group.json \
  --run-dir .sunstone-screenshots/labs/getting-started-01 --reuse --debug
```

Recovery requires the first failed page, no captured files, the known CLI error,
the recorded running VM/address, and no Alpine/WordPress resource markers. It
refuses unrelated user-setting changes, restores and verifies the saved user
template, and only then archives the failed `workflow.json`. It does not delete
VMs, templates or images, and is not a general retry for partially run recipes.

For selector debugging on a retained, ready lab, rerun only the affected page:

```bash
sudo -v
tools/sunstone-screenshots/bin/sunstone-screenshots capture \
  tools/sunstone-screenshots/groups/7.6.0/getting-started/deploy_opennebula_onprem_with_minione.json \
  --run-dir .sunstone-screenshots/labs/getting-started-01 \
  --output-root .sunstone-screenshots/labs/getting-started-01/screenshots \
  --debug --keep-open-on-failure
```

This runs the page's setup and cleanup hooks on the existing VM without
provisioning or destroying it. It overwrites that page's replacement images,
not the tracked documentation assets. It does not run the other pages or reset
the failed group's `workflow.json`.

To isolate just `recipes/alpine-console.json`, select its screenshot ID and
skip the page's guest hooks. First finish any older paused capture, then ensure
a VM named **alpine** is RUNNING in the inner miniONE lab. You
can instantiate the existing Alpine template manually in Sunstone with that
name. The normal page teardown removes it, so a completed page run will not
leave it available for this debug command.

```bash
sudo -v
tools/sunstone-screenshots/bin/sunstone-screenshots capture \
  tools/sunstone-screenshots/groups/7.6.0/getting-started/deploy_opennebula_onprem_with_minione.json \
  --run-dir .sunstone-screenshots/labs/getting-started-01 \
  --output-root .sunstone-screenshots/debug/alpine-console \
  --id minione.console --skip-hooks --debug --keep-open-on-failure
```

`--id` runs only recipes containing selected screenshots. Within each selected
recipe, all workflow steps still run in order. Here that means console login,
navigation, VNC capture and logout, without the other page recipes.
`--skip-hooks` is an explicit debugging override for **manifest guest setup and
teardown only**: recipe setup/teardown and inline `guestCommand` actions still
run. It does not create or delete the Alpine VM, restore user settings, or
clear stale markers. This console-only recipe has no inline guest commands.
Add `--pause-before-step` for step-by-step inspection. Use the normal capture
without `--skip-hooks` for a complete, reproducible page workflow.

With `--keep-open-on-failure`, a failed recipe opens a `recipe-debug>` terminal
prompt on the existing browser page, before browser logout and guest teardown.
Enter a single-line JSON recipe step, or an array of steps, for example:

```json
{"action":"click","selector":".list-item:has-text('controlplane'):has-text('RUNNING')"}
```

Commands use the normal recipe action runner, including tab switching, hover,
fill and inline guest commands. Type `inspect` to open Playwright Inspector;
resume there to return to the terminal prompt. Invalid selectors/actions report
an error and leave the prompt available. Press Enter on an empty line to finish
inspection and run teardown. Actions affect the real lab and are not saved back
to the recipe file. The original run remains failed; this prompt does not resume
the remaining recipe or retroactively produce successful capture results.
This requires starting the run with `--keep-open-on-failure`; it cannot attach
to an older browser already waiting in the previous implementation.

To restart setup after **manually cleaning the lab**, use `capture --force-workflow`
with `--run-dir`. This archives existing OneKS, theme, Alpine and WordPress markers
associated with recognized setup scripts in the selected manifest under
`/root/screenshot-lab/abandoned-<new-invocation-id>/` in the guest. Unrelated
markers and helper scripts are left untouched. Archive directories have mode
0700; the originals remain available there for inspection or manual recovery.
Stop any other capture using this VM before forcing a restart.

This abandons the previous invocation; it does not clean resources, restore
DNS/theme settings, adopt old resources, reinstall miniONE, or provision another
VM. The next setup records a fresh baseline, so restore settings and remove
conflicting resources yourself first. Setup no longer checks for collisions;
new-attempt teardown still verifies resource IDs and ownership. The override is recorded
in `capture-results.json`. It cannot be combined with `--skip-hooks`.
Supported hooks are `prepare-oneks.sh`, `prepare-theme.sh`, `prepare-alpine.sh`
as well as `prepare-wordpress.sh` and `prepare-oneslurm.sh`; custom marker
schemes require their own recovery.

To recover an interrupted miniONE page before starting a new attempt, finish
any paused capture first, then run the helper below. It uses the original
markers to clean up that attempt and restore its saved settings. Run recovery
before new setup replaces those markers:

```bash
sudo -v
python3 tools/sunstone-screenshots/groups/7.6.0/getting-started/scripts/recover-theme.py \
  --run-dir .sunstone-screenshots/labs/getting-started-01 --include-alpine
```

This mode permits existing screenshots and does not require the old
`/dev/stdin` error. It verifies the first failed page, the original running
lab/address, matching theme and Alpine invocation IDs, and unchanged user
settings. It retries the guarded Alpine teardown (which may terminate that
workflow's VM), restores the saved user settings, verifies both markers are
gone, and archives the failed group result. Existing screenshots and the outer
lab are retained. It refuses a WordPress marker or unrelated resource/user
changes. Do not delete the marker files manually: they hold the ownership
baseline and original settings needed for cleanup.

For a validation-page/WordPress run whose teardown failed, for example after sudo expired,
use the WordPress recovery mode instead. Finish any paused capture before recovery:

```bash
sudo -v
python3 tools/sunstone-screenshots/groups/7.6.0/getting-started/scripts/recover-theme.py \
  --run-dir .sunstone-screenshots/labs/getting-started-20261022-125938 \
  --include-wordpress --keep-sudo-alive
```

This requires the first three group pages to be complete and the validation
page to be failed. It checks the recorded running outer VM/address and the
ownership ID and baseline structure of every remaining WordPress and Alpine
marker before cleanup. When a theme snapshot remains, it also checks that user
settings have not changed outside the workflow. It uses the existing
dependency/ownership-checked scripts in this order: WordPress, Alpine, then theme
restoration. If theme teardown already completed, the remaining WordPress marker
identifies the interrupted invocation; current user settings are left unchanged
and verified again after resource cleanup. It never guesses a missing snapshot.
All markers must be gone and user settings verified before `workflow.json` is
archived as `workflow.failed-wordpress-<id>.json`. Existing screenshots, reports
and the outer lab are retained. Any ownership mismatch or cleanup failure leaves
the failed group result in place for inspection.

WordPress image imports and disk releases can still be running when teardown
starts. Cleanup waits up to two minutes for a deletable image state and image
deletion, rechecking ownership while it waits. It does not use `oneimage delete
--force`. If this times out, the marker is retained and the log identifies the
image ID and last state. Inspect the import/datastore operation before retrying
recovery; a failed WordPress cleanup may leave its marker even after Alpine and
theme teardown succeeded. Recover before starting a new capture if you want to
preserve that attempt's cleanup record; setup will otherwise replace it.

Standalone `capture` does not create a new `workflow.json`. If recovery succeeded
but a later standalone WordPress capture was interrupted, pass the preserved
group archive explicitly:

```bash
sudo -v
python3 tools/sunstone-screenshots/groups/7.6.0/getting-started/scripts/recover-theme.py \
  --run-dir .sunstone-screenshots/labs/getting-started-20261022-125938 \
  --include-wordpress --keep-sudo-alive \
  --workflow-record .sunstone-screenshots/labs/getting-started-20261022-125938/workflow.failed-wordpress-5f0f3d64d8e54e9eab986538bb49816e.json
```

Use the archive path printed by the previous recovery. It must be a WordPress
archive in the same run directory, and `workflow.json` must be absent. The helper
still checks the running VM, current markers, ownership and user settings. It
preserves the earlier archive and writes a separate record for the newly
recovered invocation only after cleanup and verification succeed.

Capture and recovery take an exclusive per-lab `.capture.lock`. A paused browser
still holds this lock: press Enter in its terminal and let teardown finish before
starting another command for the same lab. The operating system releases the
lock when the process exits; do not delete the lock file to bypass it.

After successful recovery, retry only the WordPress recipe with guest hooks
enabled and sudo renewal active:

```bash
sudo -v
tools/sunstone-screenshots/bin/sunstone-screenshots capture \
  tools/sunstone-screenshots/groups/7.6.0/getting-started/validate_the_environment.json \
  --run-dir .sunstone-screenshots/labs/getting-started-20261022-125938 \
  --output-root .sunstone-screenshots/debug/wordpress \
  --id validation.running \
  --debug --keep-open-on-failure --keep-sudo-alive
```

All WordPress workflow steps run, but only the final screenshot is saved.
Do not use `--skip-hooks`: the recipe's Alpine guest command requires the
current invocation's setup marker, and teardown owns the imported resources.

If guest teardown reports `Failed to open TCP connection to localhost:2633`
with `Connection refused`, SSH reached the lab, but its inner OpenNebula API
was unavailable. In that message `localhost` is the lab VM, not the laptop.
A disabled Sunstone refresh button can accompany the outage; retrying UI
clicks does not restore the API. Inspect the retained VM before launching
another lab. Run these commands as root **inside the retained VM**:

```bash
systemctl status opennebula --no-pager -l
journalctl -u opennebula -n 80 --no-pager
tail -n 80 /var/log/one/oned.log
```

Establish why the service stopped before restarting it. A guest memory or disk
shortage is one possibility, not something the refresh error alone proves.
Restore API availability before running the recovery helper above; both
Alpine cleanup and theme restoration need it. Keep the ownership markers and
failed workflow result until recovery succeeds.

One observed cause was unattended OS upgrades overlapping capture: the journal
showed `apt-daily-upgrade.service` clients reloading/reexecuting systemd and
restarting services while Alpine entered PROLOG. The disposable-lab
`disable_automatic_updates` guard prevents this scheduled-update race in new
provisions. It does not prove that every PROLOG stall is caused by upgrades.
Neither `capture` nor `run-group --reuse` applies the guard retroactively to an
old lab. Enabling the option changes the recorded provisioning configuration,
so an older lab will fail the reuse configuration check. Use a fresh run
directory to test the updated provisioning; do not edit old `state.json` files
to claim the guard has run.

#### Shared Image References

When two documents use the same asset, keep a screenshot entry in each page
manifest and make the later entry an explicit reference to the producer:

```json
"sharedFrom": {
  "manifest": "deploy_opennebula_onprem_with_minione.json",
  "id": "minione.dashboard"
}
```

The consumer keeps its own `id` and `doc`; its `image`, `darkImage`, `recipe`,
`capture` and manifest defaults must match the source. The producer must occur
earlier in the same group. References cannot be chained. The runner checks the
replacement files exist, skips duplicate browser actions and still produces
the consumer's own QA report. Standalone capture requires the producer's files
in the same `--output-root`; it never substitutes the old tracked images.

### Group Configuration

The getting-started group's Alpine hooks live in its own
`scripts/prepare-alpine.sh` and `scripts/cleanup-alpine.sh`. Both the miniONE
and environment-validation pages use them; interrupted captures can use
`scripts/recover-theme.py` with `--include-alpine` as described above.

`group.json` names one provisioning configuration and an explicit ordered list
of page manifests. Paths are relative to the group file. You can move the
provisioning configuration into the group folder and change `provision` to
`provision.json`; keep private configurations out of version control.
Each page manifest links back using `"group": "group.json"`. Each grouped
manifest must refer to exactly one document. Duplicate output image paths are
rejected unless they are explicitly linked using `sharedFrom`, preventing one
page from silently replacing another page's captures.

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots run-group \
  tools/sunstone-screenshots/groups/7.6.0/getting-started/group.json \
  --run-dir .sunstone-screenshots/labs/getting-started-01 --check

sudo -v
tools/sunstone-screenshots/bin/sunstone-screenshots run-group \
  tools/sunstone-screenshots/groups/7.6.0/getting-started/group.json \
  --run-dir .sunstone-screenshots/labs/getting-started-01 --debug
```

`--check` validates group/manifest/recipe references without SSH or provisioning;
it does not validate live selectors, package access or resource cleanup.
The runner provisions once, injects guest Sunstone credentials, executes pages
in order, and generates numbered visual QA reports in `<run-dir>/qa/`.
Replacements go to `<run-dir>/screenshots/`, never directly into tracked assets.
`workflow.json` records page results, report paths and `lab_status`. The VM is
retained by default; use the existing `destroy` command explicitly. Groups can
opt into `"destroyOnSuccess": true` to terminate their recorded VM after all
page captures, guest teardown and QA report generation succeed. These groups
also destroy their labs after a failure unless `--debug` or
`--keep-open-on-failure` is set. Selecting individual recipes retains the lab
for debugging. Failed destruction is recorded as `destroy-failed`.
`--reuse` opts into an existing ready lab with matching provisioning settings.
Retained failed/interrupted runs can be retried with `--reuse`; manually clean up
leftover resources first when needed. Group execution stops at the first failure.

### OneKS Evaluation Quickstart

`groups/7.6.0/oneks-quickstart/group.json` adds the current
`content/getting_started/install_opennebula/evaluation/oneks_quickstart.md` page
as an independent group, with its own fresh VM and 19 light/dark Sunstone image
pairs. Its own provisioning configuration requests 16 GiB RAM, 4 vCPUs and 4 CPU
units without modifying the underlying OS template. It runs separately from the
four-page getting-started group and is included in `pipeline.json`. Keep its repository URL
up to date separately from the getting-started configuration.

The browser creates the private network, updates public DNS, provisions a real
OneKS cluster and one worker, captures their running state and masks the live
kubeconfig. Teardown verifies resource ownership, deprovisions the cluster,
removes its private network and restores the original DNS. The example
application website is outside the Sunstone capture scope.

This workload needs substantially more nested-VM capacity than the Alpine test;
use an outer template with at least 16 GiB RAM and 4 vCPUs. See the
[OneKS group README](groups/7.6.0/oneks-quickstart/README.md) for prerequisites, exact
coverage, timeout/cleanup behavior and debug/review commands. These captures are
drafts pending a complete live run against the target build.

### GUI Views

`groups/7.6.0/gui-views/group.json` adds independent draft workflows for Self-service
Cloud View, Group Admin View, and Configuration: 29 captures produce 58 light/dark
images. It shares the getting-started provisioning settings but creates its own
lab. Guest hooks prepare real role-specific users, shared/private Alpine
templates, VMs, quotas, and a OneFlow service, and clean up their recorded resources
after each page. Three standalone remote-console images are explicitly deferred
until suitable desktop and SSH/RDP guests are available. The Cloud View service
instantiation image pair is deferred until a supported UI path is available in
that view.

```bash
python3 tools/sunstone-screenshots/run-group.py gui-views labs --check
python3 tools/sunstone-screenshots/run-group.py gui-views labs --debug --keep-open-on-failure
```

See [GUI Views](groups/7.6.0/gui-views/README.md) for prerequisites, capture coverage,
cleanup rules, and review commands. Offline validation does not replace a live
capture and visual review.

### Hosts and Clusters

`groups/7.6.0/hosts-and-clusters/group.json` covers Host Management, Cluster Management
and Generic PCI Devices. It uses template 176's existing monitored KVM host,
creates a real example cluster, and captures nine points as 18 light/dark images.
The EVC recipe applies a monitored CPU model through Sunstone and verifies the
saved cluster attribute. PCI forms are inspected without assigning devices.
The earlier PCI capture has moved out of `service-and-hosts` into this group.

```bash
python3 tools/sunstone-screenshots/run-group.py hosts-and-clusters labs --check
python3 tools/sunstone-screenshots/run-group.py hosts-and-clusters labs \
  --debug --keep-open-on-failure
```

See [Hosts and Clusters](groups/7.6.0/hosts-and-clusters/README.md) for capture coverage,
fixture configuration, cleanup and review commands. Live selector verification
and screenshot polish remain pending.

### Networking and Storage

`groups/7.6.0/networking-and-storage/group.json` combines Virtual Networks, Datastores,
Local Storage, Restic and Rsync into one template 176 lab. Five page manifests
cover nine capture points as 18 light/dark images. Shared setup creates an
example network and a selectable network template. The datastore recipes show
the existing datastore list and the local-cache, Restic and Rsync configuration
forms. These forms are not submitted. Local Storage's two SVG diagrams are
explicitly excluded from browser captures.

```bash
python3 tools/sunstone-screenshots/run-group.py networking-and-storage labs --check
python3 tools/sunstone-screenshots/run-group.py networking-and-storage labs \
  --debug --keep-open-on-failure
```

See [Networking and Storage](groups/7.6.0/networking-and-storage/README.md) for editable
fixture names, scope, cleanup and review commands. Live selector verification
and visual review remain pending.

### VM, Network and Backup Operations

`groups/7.6.0/vm-network-and-backups/group.json` combines the next three inventory
sections: Virtual Machines, Virtual Networks and Backups. Seven page manifests
cover 29 capture points and 57 PNGs, including the existing light-only SSH
console image. The requested Windows/RDP deferral accounts for five PNGs;
the VM execution architecture SVG is also outside browser capture.

Setup uses template 176 and the preinstalled Alpine disk, creates one running
VM, a small LUKS data image, and a local rsync backup datastore, then takes one
real full backup. Network and security-group examples share these fixtures.
The native router object has a NIC but no routing appliance VMs. The template
wizard and subsequent backup/schedule dialogs remain unsubmitted.

```bash
python3 tools/sunstone-screenshots/run-group.py vm-network-and-backups labs --check
python3 tools/sunstone-screenshots/run-group.py vm-network-and-backups labs \
  --debug --keep-open-on-failure
```

See [VM, Network and Backup Operations](groups/7.6.0/vm-network-and-backups/README.md)
for the editable fixture script, per-page scope, prerequisites and cleanup.
Live verification and visual review remain pending.

### Multitenancy screenshot group

`groups/7.6.0/multitenancy/group.json` covers Users through Showback in Cloud System
Administration: seven pages, 34 capture points and 68 light/dark PNGs. It uses
template 176, disposable users and groups, a real VDC and a cached Alpine VM
for native Accounting and Showback data.

```bash
python3 tools/sunstone-screenshots/run-group.py multitenancy labs --check
python3 tools/sunstone-screenshots/run-group.py multitenancy labs \
  --debug --keep-open-on-failure
```

See [Multitenancy](groups/7.6.0/multitenancy/README.md) for editable fixtures, the
60-second usage collection, temporary custom view and recipe selection.

### Services and Hosts

`groups/7.6.0/service-and-hosts/group.json` provisions a separate miniONE VM using its
own `provision.json`. This configuration starts from the same preinstalled
template as getting-started but creates a distinct VM and has independent build settings.
Update its configuration when changing builds; it is not linked to changes in
the root `provision.example.json`.

Its workflow is:

1. `oneslurm.json`: log in, search Storage > Apps for the x86_64 Service OneSlurm
   appliance, import it to the `default` image datastore as
   `oneslurm`, open Templates > Service Templates and start its
   instantiation wizard. Capture the first step, cancel and log out. Guest
   teardown deletes only the newly imported service template, checking the
   invocation marker and prior template IDs. The service is never deployed.

Host PCI coverage now belongs to the Hosts and Clusters group above.

The group then destroys its VM because `destroyOnSuccess` is enabled. Imported
controller/worker VM templates and disk images remain inside that disposable lab
until destruction; the OneFlow cleanup does not recursively delete shared role
assets. OneSlurm import needs access to the public Marketplace and disk space for
its associated appliances. It can take up to 15 minutes for the import UI to
finish.

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots run-group \
  tools/sunstone-screenshots/groups/7.6.0/service-and-hosts/group.json \
  --run-dir .sunstone-screenshots/labs/services-01 --check

sudo -v
tools/sunstone-screenshots/bin/sunstone-screenshots run-group \
  tools/sunstone-screenshots/groups/7.6.0/service-and-hosts/group.json \
  --run-dir .sunstone-screenshots/labs/services-01 --debug
```

Run each group with its own run directory. Groups with `destroyOnSuccess`
destroy their labs after success and keep local screenshots, logs and QA reports.
`--reuse` on a group with `destroyOnSuccess` also opts that
reused lab into automatic destruction. Keep the repository tunnel running during
provisioning, and ensure local sudo authorization lasts through any long imports.
The inventory entries remain `draft` until the example captures are reviewed
against the corresponding documentation.

### Running Groups in Sequence

`pipeline.json` lists the current groups in order. The `run-pipeline.py` launcher
described above runs this definition. You can also use the suite CLI directly
to provision, capture and destroy each group's lab before starting the next:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots run-suite \
  tools/sunstone-screenshots/groups/7.6.0/pipeline.json \
  --run-dir .sunstone-screenshots/pipelines/pipeline-01 --check

sudo -v
tools/sunstone-screenshots/bin/sunstone-screenshots run-suite \
  tools/sunstone-screenshots/groups/7.6.0/pipeline.json \
  --run-dir .sunstone-screenshots/pipelines/pipeline-01 --debug
```

Use a new suite run directory each time. Group paths are relative to the suite
file. Every suite group must set `destroyOnSuccess` to `true`. All group files
are validated before execution, and local provisioning settings are checked for
all groups before allocating the first VM. `--check` remains offline.

Each group gets a separate subdirectory such as `01-getting-started/` and
`02-oneks-quickstart/`, containing its own `state.json`, screenshots, logs and
QA reports. The suite-level `suite.json` records group status, run directories
and the distinct outer VM IDs. The runner waits for destruction to finish and
checks the recorded phase is `destroyed` before starting the next group.
Unattended runs abandon a failed group, destroy its lab and continue. Debug or
keep-open runs stop and retain the lab on failure. Failed or unconfirmed
destruction always stops the suite, leaving later groups pending. The suite
keeps partial artifacts and failure details for review and returns a nonzero
status if any groups failed. It does not reuse or destroy labs from other run
directories.

If miniONE finished but the suite stopped while waiting for the inner API,
monitored host or Sunstone, fix that guest issue and resume the existing run:

```bash
sudo -v
tools/sunstone-screenshots/bin/sunstone-screenshots run-suite \
  tools/sunstone-screenshots/groups/7.6.0/pipeline.json \
  --run-dir .sunstone-screenshots/pipelines/pipeline-01 --resume --debug
```

`--resume` rechecks readiness on the recorded VM, preserving its installation.
It verifies the provisioning configuration, VM ownership and management address
before running screenshots. Completed groups are skipped only when their VM is
recorded as destroyed; later pending groups get new VMs as usual. Add `--check`
to validate the saved resume state offline without changing it.

Resume is limited to readiness failures or interruptions before screenshot
workflows start. It refuses partial installations, changed group paths/order or
provisioning settings, and groups with an existing `workflow.json`. Failures after
screenshot setup can leave guest resources behind and require their workflow
cleanup rather than automatic replay.

### Guest Setup and Cleanup

Page manifests accept hooks executed once per page, not per screenshot/theme:

```json
"hooks": {
  "setup": [{"command": "su - oneadmin -c 'onehost list'", "timeout": 60}],
  "teardown": []
}
```

For changes between screenshots, insert a recipe step:

```json
{ "action": "guestCommand", "command": "su - oneadmin -c 'onevm list'", "timeout": 60 }
```

These examples only inspect resources. Replace them with page-specific creation,
modification and cleanup commands. Commands run as root inside the provisioned
guest via the existing SSH transport, never on the laptop or outer OpenNebula.
Use `su - oneadmin -c '...'` for inner-cloud CLI commands. Each command starts a
new shell; persist resource IDs in guest files when later commands need them.
No screenshot-variable interpolation is applied to shell commands.

For longer guest hooks, use `{"script": "scripts/prepare-alpine.sh", "timeout": 30}`
instead of `command`. Script paths are relative to the page manifest and their
contents run through Bash inside the guest. The CLI validates that script files
exist before provisioning. Recipe `guestCommand` steps still use inline `command`.
All guest commands in a page invocation share the exported `SUNSTONE_WORKFLOW_ID`.
The Alpine scripts use that ID, the existing VM IDs and the source template ID
to identify their own resources. A pre-existing VM with the test name blocks setup;
cleanup leaves another invocation's resources untouched.

Recipes can also define a `teardown` list of browser actions, which runs after
the final screenshot and before the browser context closes, including on failure.
The examples use it for explicit logout. Manifest guest teardown runs afterward.

To bypass an action affected by a known bug, add `"skip": true` to that step:

```json
{"action": "click", "selector": "[data-cy='known-broken-action']", "skip": true}
```

This works in recipe setup, capture steps, theme steps and browser teardown,
including inline `guestCommand` actions and actions entered at `recipe-debug>`.
The runner logs the skipped step, leaves the current page unchanged and continues
with the next action. Skipped steps do not resolve variables or selectors, wait,
open tabs, run guest commands or pause in Playwright Inspector.

To bypass a whole capture, add the same flag to the capture object:

```json
{
  "id": "known-broken-dialog",
  "skip": true,
  "steps": [{"action": "click", "selector": "[data-cy='known-broken-action']"}],
  "screenshot": {"selector": "body"}
}
```

The runner logs the skipped capture and skips its steps, theme actions and all
associated images. Later captures continue normally; recipe setup and teardown
still run. Both flags require a JSON boolean: remove the flag or set it to `false`
to restore execution. Skipping a step or capture does not replace actions that
later captures depend on. These flags apply to recipes; `--skip-hooks` separately
controls manifest guest setup and teardown.

For asynchronous UI state, `waitForSelector` supports `refreshSelector`: it tries
that refresh control after each five-second selector wait, bounded by the shared
`timeout` in milliseconds. A refresh click can wait up to five seconds within
that budget. If the control stays disabled, hidden or busy, its click timeout
does not abort the longer wait for the target state. Other browser errors still
fail the recipe. This lets the Alpine example wait for the visible RUNNING
status without relying on a fixed boot delay.
The optional `state` field accepts Playwright's `visible`, `hidden`, `attached`
and `detached` states. The OneSlurm recipe waits for its import modal to become
`hidden` before navigating to Service Templates.

To rerun getting-started on a retained, ready lab:

```bash
sudo -v
tools/sunstone-screenshots/bin/sunstone-screenshots run-group \
  tools/sunstone-screenshots/groups/7.6.0/getting-started/group.json \
  --run-dir .sunstone-screenshots/labs/getting-started-01 --reuse --debug
```

Commands are trusted executable input. Only run reviewed manifests/recipes.
Their output is appended to private `<run-dir>/guest-commands.log`; avoid printing
secrets. Timeout defaults to 120 seconds, and timeout does not guarantee remote
process termination. Teardown is attempted after setup or capture failures, and
all teardown commands are attempted even if an earlier cleanup fails. Hard
process termination cannot guarantee cleanup. Use idempotent teardown and delete
only resources created by that page; the runner cannot prove a clean guest.

If getting-started stops at Alpine teardown with a template mismatch, note that
`onevm list -x` omits `TEMPLATE_ID` in abbreviated pool records. Cleanup checks the
full record from `onevm show <id> -x` before terminating the VM. To retry cleanup
for a retained run, execute this helper on the laptop:

```bash
sudo -v
python3 tools/sunstone-screenshots/groups/7.6.0/getting-started/scripts/recover-theme.py \
  --run-dir .sunstone-screenshots/labs/getting-started-01 --include-alpine
```

The helper verifies the recorded outer VM, uses the failed invocation's ownership
markers, removes Alpine and restores the original user settings. Only after
successful cleanup does it archive `workflow.json`, allowing a retry with
`run-group --reuse`. This mode requires a run stopped on the first miniONE page;
use `--include-wordpress` for a failed validation page as described above.
If SSH or cleanup fails, the failed result remains in place.

Standalone `capture MANIFEST --run-dir LAB` also runs hooks and guest steps.
Without `--run-dir`, browser-only recipes still work, but guest commands fail.
Screenshot filtering does not skip intermediate workflow steps or page hooks.

To import a future spreadsheet into a new CSV for manual reconciliation:

```bash
PYTHONPATH=tools/sunstone-screenshots python3 -m sunstone_screenshots.inventory \
  /path/to/export.csv /tmp/new-inventory.csv
```

The importer refuses to overwrite an existing CSV so curated mappings are not
lost. External pages and malformed/missing URLs remain explicitly unresolved;
spreadsheet comments are data, never shell instructions.

- Keep one recipe per documentation workflow, not one recipe per image.
- Use deterministic resource names and reset them during recipe setup.
- Fix viewport, locale, theme, and timezone for every run.
- Prefer API/CLI setup for cloud state, then use Playwright only for the UI path
  that the documentation is showing.
- Capture into `.sunstone-screenshots/runs/<run-id>/assets/images/...` first;
  only promote images to `assets/images/...` after QA.
- Add separate manifest entries when light and dark screenshots need different
  UI setup. A shared `darkImage` field is useful when the same capture state can
  be reused for both variants.

## Tests

Run the unit tests without contacting infrastructure:

```bash
PYTHONPATH=tools/sunstone-screenshots python3 -m unittest discover \
  -s tools/sunstone-screenshots/tests
```

The review UI's coordinate tests use Node's built-in test runner:

```bash
npm --prefix tools/sunstone-screenshots/review-ui test
```

After building the UI, the review browser tests cover drawing boxes, coordinate
copying, zoom/scroll behavior, image changes and the mobile inspection modal:

```bash
SUNSTONE_SCREENSHOTS_BROWSER_TESTS=1 PYTHONPATH=tools/sunstone-screenshots \
  python3 -m unittest discover -s tools/sunstone-screenshots/tests \
  -p test_review_browser.py -v
```

The opt-in browser regression uses a local HTML fixture with a zero-sized
sidebar wrapper and a hidden drawer copy. It runs the actual recipe navigation
steps in headless Chromium at two desktop viewport sizes:

```bash
SUNSTONE_SCREENSHOTS_BROWSER_TESTS=1 PYTHONPATH=tools/sunstone-screenshots \
  python3 -m unittest discover -s tools/sunstone-screenshots/tests \
  -p test_sidebar_browser.py -v
```

This requires Playwright and its Chromium installation but no Sunstone VM.

The console-menu and disabled-refresh regressions are also opt-in local browser
tests. To run all browser regressions:

```bash
SUNSTONE_SCREENSHOTS_BROWSER_TESTS=1 PYTHONPATH=tools/sunstone-screenshots \
  python3 -m unittest discover -s tools/sunstone-screenshots/tests \
  -p 'test_*_browser.py' -v
```
