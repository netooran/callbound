# CLA signatures

`.github/workflows/cla.yml` stores signatures in `version1/cla.json` on the branch `cla-signatures`, not on `main`.

That file is committed on `cla-signatures` as:

```json
{"signedContributors": []}
```

The action appends to this array. Do not edit the file by hand. The pinned action does not reliably create a missing file: it only does so when a missing-file error has status `"404"` as a string, and the GitHub client reports that status as a number. If the file is deleted, put the empty array back on `cla-signatures`.

The branch must exist and must not be protected. The pinned action is the Node 24 fork described in [CLA.md](../CLA.md).
