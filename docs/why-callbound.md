# Why callbound

**Your financial data, stored once in a place you own, queryable by any AI agent.**

## The problem

Bank statements, card statements, and payment-gateway settlement files are the record of what actually moved. They arrive as PDFs and CSVs, each with its own columns and date format. The useful questions cut across them: what settled, what hit the bank, which payout this credit is.

The quick way to answer those questions is to upload the files into one vendor's chat. That works until the chat is the only place the history lives. Moving to another model then means uploading everything again, and the vendor's product decisions decide how long the record lasts and who can see it.

callbound is that bridge, still being built: an agent (Claude, Grok, ChatGPT, or another) queries a store you run, instead of the chat becoming the filing cabinet. You upload the statements. The project stores them in a schema. The store is yours to run.

That bridge is the goal. The code today is a pre-alpha MCP server over stdio. [The README](../README.md) lists the tools that run. [ROADMAP.md](../ROADMAP.md) says what is left.

## What "a place you own" means

You run the process. The files and the database, once they exist, sit on a disk you control. callbound is self-hosted. There is no hosted callbound service to sign up for.

"You own the store" does not mean the model provider never sees a row. When an agent reads a tool result, that result goes to the provider behind the agent you chose. callbound controls storage. It does not control that hop. [Privacy and security](privacy-and-security-model.md).

A built-in agent is planned in this same repository. You bring the model API key. It is a module, `callbound.agent`, not a separate product. [BYOK agent](byok-agent.md). It is not implemented.

## How it gets built

The first importers are Indian statement files:

- bank statements, PDF and CSV
- card statements
- Razorpay and Cashfree settlement statements

The flagship demo is reconciliation: a settlement payout matched to the credit on the bank statement by UTR, the bank reference the gateway prints on the payout. Cashfree's settlement recon report documents a `UTR No.` field for that match ([Cashfree settlement recon](https://www.cashfree.com/docs/partners/embedded/reports/settlement-recon-reports)). Razorpay is the other planned source. Public Razorpay pages for the settlement UTR column returned 404 from the environment that wrote this doc on 12 December 2026, so this repository does not freeze a Razorpay column layout. An importer pins columns from the gateway's current docs and from a synthetic fixture.

None of those importers exist yet. [How to contribute one](importers.md).

## Other ways people solve this

**Spreadsheets.** A workbook can hold the same rows, and many people already reconcile settlements that way. The file is yours. An agent can only use it if you export it again or give the agent the file. There is no shared schema, and two agents do not see one live store.

**Each institution's own site.** The bank and the gateway already show the data. An arbitrary agent still has no stable, self-hosted query surface there, and the two sites do not match a gateway payout to the bank credit for you.

**One vendor's assistant as the system of record.** Pasting or uploading every statement into Claude, ChatGPT, or Grok answers the question in front of you. The copy inside that product is tied to that vendor. callbound's reason to exist is to keep the complete record outside any one of them.

**Sure.** The closest existing project is [Sure](https://github.com/we-promise/sure), the community fork of [Maybe Finance](https://github.com/maybe-finance/maybe) (the Maybe repository is archived). Checked against Sure's own repository on 12 December 2026:

- Sure's README describes it as a personal finance app, a community fork of Maybe, distributed under the AGPLv3, and self-hosted with Docker. It says the app can be used from a browser, the macOS app, the mobile app, API clients, and LLM agents.
- The license file in that repository is the GNU Affero General Public License, version 3.
- The repository documents an MCP endpoint for external assistants: [`docs/hosting/mcp.md`](https://github.com/we-promise/sure/blob/main/docs/hosting/mcp.md).
- Sure's docs site at <https://docs.sure.am/> is marked as a draft. Those pages describe a built-in AI assistant and an MCP connection flow (<https://docs.sure.am/development/mcp>).

callbound is a headless, schema-first store and a bridge, rather than a budgeting app. It has no planned accounts screen, budget, or portfolio view. The first file formats are Indian bank and card statements and payment-gateway settlement exports, and the showcase is UTR reconciliation. Sure is a full personal-finance application that also speaks MCP. This doc does not claim Sure lacks Indian bank support. That was not audited.

## What callbound adds, once the roadmap is built

- One schema for accounts, statements, transactions, settlement payouts, and the provenance of each row. The schema is a draft: [data schema](data-schema.md).
- A query surface any MCP agent can use, with the store held by the person who runs the process.
- Importers aimed first at the Indian files and the settlement match above.
- A bring-your-own-key agent inside this repository, talking to that same store.
- Writes that stage a category, a rule, or a transfer mark. They stay pending until `approve_proposal`. On a client that shows no confirmation prompt, the agent can call that tool itself. That is not a guarantee a person saw the call ([roadmap v0.5](../ROADMAP.md)). It is not the product's identity. Reads are planned to be ungated.

## What it does not add today

No statement importer, no HTTP listener, no OAuth, no agent module, and no reconciliation demo. The README lists the tools that do run, including the sample ledger and the gated writes. Treat any other description as a plan.
