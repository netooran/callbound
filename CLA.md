# Contributor License Agreement

> **Template, not yet reviewed by a lawyer.** This file is the project's CLA template. Review it with a lawyer before accepting contributions from outside the project. Until that review, do not treat a signature as a finished legal agreement.

This is a license grant, not an assignment. You keep the copyright in your contribution.

It is the text the pull request check asks you to sign. It is modelled on the Apache Individual Contributor License Agreement and on Harmony-style grants: you license your work to the maintainer, and the maintainer can license it onward, including under other terms. It is not legal advice to you or to the maintainer.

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

On the pull request, post a comment whose body is this sentence and nothing else:

```text
I have read the CLA Document and I hereby sign the CLA
```

The job starts for pull request events (`pull_request_target`). It also starts for a comment on a pull request whose body, ignoring letter case and surrounding spaces, tabs, and newlines, is that sentence or the word `recheck`. A comment that adds any other text does not start the job. A comment on an issue that is not a pull request does not start the job. GitHub's expression language cannot trim a string, so the job condition lists the sentence and `recheck` with that surrounding whitespace, and a shell step trims the comment again and requires that exact remainder before the action runs. The action applies the same rule: `custom-pr-sign-comment` is that sentence, and the pinned action compares it with the whole comment after trimming and ignoring case (`getCustomPrSignComment().toLowerCase() === comment`).

The workflow records the GitHub login that posted it. One signature covers later pull requests from that same login. To ask the check to run again, comment with:

```text
recheck
```

These logins are allowlisted and do not sign: `netooran`, `dependabot[bot]`, `github-actions[bot]`. The maintainer account is on that list so the owner does not sign their own pull requests.

Signatures are stored in `signatures/version1/cla.json` on the branch `cla-signatures`, not on `main`. `main` can require pull requests. `cla-signatures` must not: the action commits the signature file directly, and a ruleset that blocks that push will fail the check. That file is already on `cla-signatures`, and its contents are `{"signedContributors": []}`. Do not edit it by hand. The action appends signatures to it. The pinned action creates a missing file only when the error status is the string `"404"`. The GitHub client reports that status as a number, so a missing file fails the check instead of being created. If the file is deleted, put the empty `signedContributors` array back on `cla-signatures`. The branch itself has to exist. If it is missing, create it from `main` and add that file before the next signature.

The check is [OpenMapX/cla-assistant-action](https://github.com/OpenMapX/cla-assistant-action) commit `3e864d0e9c7ec7a7fc4eb36e78ff857b1db7978c` (tag `v2.6.1-node24`). That commit is [contributor-assistant/github-action](https://github.com/contributor-assistant/github-action) v2.6.1 (`ca4a40a7d1004f18d9960b404b97e5f30a505a08`) with `runs.using` set to `node24`. The built `dist/index.js` is the same file. The upstream repository was archived on 23 March 2026. GitHub removed Node 20 from hosted runners on 23 September 2026. This pin declares Node 24. The fork is that one commit. It is not a separately developed CLA product.

This workflow runs from `main` (`pull_request_target`). It does not run from a pull request branch, and it does not check out pull request code. After the workflow file is on `main`, open a throwaway pull request from a second GitHub account that is not on the allowlist. A pull request from `netooran` skips signing. Comment with the sign sentence, confirm the check comments, and confirm the signature commit lands on `cla-signatures` and not on `main`.

Signing this agreement is separate from the Developer Certificate of Origin described in [CONTRIBUTING.md](CONTRIBUTING.md). Please do both.
