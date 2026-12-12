# CLA signatures

`.github/workflows/cla.yml` writes `version1/cla.json` in this directory when a contributor signs [CLA.md](../CLA.md).

Do not create that JSON file yourself, and do not edit signatures by hand. A file created ahead of the action can make the check fail. The action creates the file on the first signature and commits it to `main`.

The upstream action was archived on 23 March 2026. The workflow pins its last release. See [CLA.md](../CLA.md).
