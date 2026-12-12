# CLA signatures

`.github/workflows/cla.yml` writes `version1/cla.json` on the branch `cla-signatures` when a contributor signs [CLA.md](../CLA.md). It does not commit that file to `main`.

Do not create the JSON file yourself, and do not edit signatures by hand. A file created ahead of the action can make the check fail. The action creates the file on the first signature. The branch `cla-signatures` has to exist already, and it must not be protected.

The pinned action is the Node 24 fork described in [CLA.md](../CLA.md).
