# Contributor License Agreement

This is a license grant, not an assignment. You keep the copyright in your contribution.

It is the agreement this project asks you to sign before a pull request is merged. It is modelled on the Apache Individual Contributor License Agreement and on Harmony-style grants: you license your work to the maintainer, and the maintainer can license it onward, including under other terms. It is the project's text. It is not legal advice to you or to the maintainer. If you need a lawyer, talk to one. The maintainer should have this text reviewed before relying on it for contributions from people outside the project.

The public tree is licensed under the GNU Affero General Public License, either version 3 or any later version (`AGPL-3.0-or-later`). See the [README](README.md) and [LICENSE](LICENSE). This agreement does not remove that public license from a contribution that has already been published under it.

## 1. Parties

"You" means the person or legal entity that submits a contribution and signs this agreement.

"Maintainer" means Sarath VS (GitHub [@netooran](https://github.com/netooran)), and a later maintainer listed as such in [MAINTAINERS.md](MAINTAINERS.md). The maintainer may assign this agreement to a successor maintainer of the callbound project. That successor becomes the Maintainer for grants already made.

## 2. Contribution

A "contribution" is a work of authorship, including code, tests, documentation, and other material, that you submit for inclusion in the callbound project at <https://github.com/netooran/callbound>, by pull request, commit, or another way you mark as a contribution. It does not include material you clearly mark in writing as "Not a Contribution".

## 3. License you grant to everyone who receives the project

You license each contribution under AGPL-3.0-or-later. Someone who receives the project under that public license receives your contribution on those terms, from you.

## 4. Additional license you grant the maintainer

You grant the maintainer a perpetual, worldwide, non-exclusive, no-charge, royalty-free, irrevocable copyright license to reproduce, prepare derivative works of, publicly display, publicly perform, sublicense, and distribute your contribution and derivative works of it.

That license includes the right to license the contribution under other terms, including other open-source licenses and proprietary licenses, and to sublicense that right. The maintainer does not need a further grant from you to do so.

This is why the project uses an agreement on top of the public license. The public license alone does not let the maintainer offer the same contribution under different terms.

## 5. Patent license

You grant the maintainer and recipients of the software a perpetual, worldwide, non-exclusive, no-charge, royalty-free, irrevocable patent license to make, have made, use, offer to sell, sell, import, and otherwise transfer the contribution. The license covers patent claims you can license that are necessarily infringed by your contribution alone, or by combination of your contribution with the project at the time you submit it. It does not cover later additions by other people that infringe a claim even without your contribution.

If you or your agents or your exclusive licensees start patent litigation claiming that the contribution or the project infringes a patent, the patent licenses you granted in this agreement end for the people you sued, on the date that litigation is filed.

## 6. What you say is true

By signing, you say that, to the best of your knowledge:

- Each contribution is your original work, or you have the legal right to submit it and to grant these licenses.
- If an employer, client, or school owns rights in the contribution, you have permission to submit it under this agreement.
- The contribution does not knowingly include code you cannot license this way.
- The contribution does not include a real bank statement, card statement, settlement file, access token, or another person's personal data. Fixtures are synthetic. See [docs/importers.md](docs/importers.md).

If you know of a patent or other restriction that would block these licenses, say so in the pull request.

There is no separate corporate agreement yet. If you cannot get authority from the rights holder, do not submit the work.

## 7. Trademarks, support, and acceptance

This agreement does not grant rights in the name "callbound". See [TRADEMARKS.md](TRADEMARKS.md).

You do not have to provide support for a contribution. The maintainer does not have to accept it, keep it, or ship it.

You are not promising that the contribution is fit for a purpose.

## 8. Earlier MIT commits

Commits through `ae96867a59e5e581d8d4608d619f146dadb1da1f` were released under MIT. This agreement does not change the license of those commits. It applies to contributions submitted for inclusion after the move to AGPL-3.0-or-later.

## 9. How to sign

The CLA check compares the comment body exactly. On the pull request, post a comment whose entire body is this sentence and nothing else:

```text
I have read the CLA Document and I hereby sign the CLA
```

The workflow records the GitHub login that posted it. One signature covers later pull requests from that same login. To ask the check to run again, comment with exactly:

```text
recheck
```

`dependabot[bot]` and `github-actions[bot]` are on the allowlist and do not sign.

The check is [CLA Assistant Lite](https://github.com/contributor-assistant/github-action) release v2.6.1, pinned by commit SHA in `.github/workflows/cla.yml`. That upstream repository was archived on 23 March 2026. v2.6.1 is its last release. The workflow stores signatures in `signatures/version1/cla.json` on `main`. Do not create or edit that file by hand. The action creates it on the first signature.

Signing this agreement is separate from the Developer Certificate of Origin described in [CONTRIBUTING.md](CONTRIBUTING.md). Please do both.
