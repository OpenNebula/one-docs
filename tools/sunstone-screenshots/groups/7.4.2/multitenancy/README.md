# Multitenancy

One preinstalled OpenNebula 7.4.2 lab (template **176**) covers Users, Groups,
VDCs, Sunstone views, Permissions and ACLs, Accounting, and Showback. There are
**34 capture points / 68 PNGs**, at 1600 × 900 in light and dark themes. The VDC
organization SVG remains a diagram and is listed under `deferredScreenshots`.

Run from the repository root:

```shell
python3 tools/sunstone-screenshots/run-group.py multitenancy --version 7.4.2 labs --check
python3 tools/sunstone-screenshots/run-group.py multitenancy --version 7.4.2 labs \
  --debug --keep-open-on-failure
```

A full successful run removes its lab VM. Failed runs are retained, and the
launcher prints the command to review the images at the end.

To debug a single recipe in a retained lab:

```shell
python3 tools/sunstone-screenshots/run-group.py multitenancy --version 7.4.2 labs/<run-directory> \
  --reuse --recipe permissions-and-acls --skip-hooks --debug --keep-open-on-failure
```

`--skip-hooks` requires the existing fixtures and settings. Browser login and
logout still run. Selected recipes retain the lab, and manual cleanup is fine;
there are no capture checkpoints to reconcile.

## Fixtures

Edit `NAMES`, `CPU`, `MEMORY`, `COSTS`, and `SOURCE_TEMPLATE` at the top of
[prepare-multitenancy.sh](scripts/prepare-multitenancy.sh). The numbered blocks
in `prepare()` show account creation, VDC associations, template cloning and
the `onetemplate instantiate` call that launches the workload VM.

The engineering and operations groups contain three disposable fixture users.
The Sunstone views recipe logs in as a regular user, group administrator and
cloud user. Passwords are lab examples; frontend login uses the provisioned
credentials supplied by the runner. The sidebar is pinned after each login.

The Production VDC grants engineering access to the existing lab cluster. A
clone of the cached Alpine template shares its source disk, with explicit CPU,
memory and disk costs. One small, network-free VM runs for 60 seconds and is
powered off to close its first usage record. `oneshowback calculate` generates
the current month's real report, and setup verifies that it contains the VM.
No historical records or monitoring values are fabricated.

The Training view copies the installed user view and adds its display name to
`sunstone-views.yaml`. Setup retains the original configuration and ownership,
restarts FireEdge, and waits for HTTP readiness. Final teardown restores that
file and removes the added view directory. Forms remain unsubmitted, including
the deliberately invalid ACL string example.

Private guest files under `/root/screenshot-lab` record native resource IDs and
publish recipe variables. Setup reuses matching IDs from the same lab; it does
not adopt resources by name or reject stale names. Cleanup checks identities,
ACL contents, group membership and view configuration before deleting fixtures.
The preinstalled template, image, cluster, hosts, datastores and network remain
baseline resources.
