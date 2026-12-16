# Bring-your-own-key agent

**Not implemented.** No module, no command, and no environment variable in the tree reads a model API key. You do not need a key to run `ping`.

## Where it will live

The built-in agent is part of this open repository, as its own module:

```text
src/callbound/agent/
```

Import name: `callbound.agent`.

It is planned for v0.4, after the store can answer a query and before anyone should point a model at an empty schema. [Roadmap](../ROADMAP.md). [Architecture](architecture.md).

It is a client of `callbound.store`. It is not a second database, and it is not a parser. Importers stay free of model calls. The MCP server stays the external query surface. The agent module calls the same store functions the tools call, so a number in the agent and a number from MCP are the same row.

## What "bring your own key" means

You supply the model endpoint and the API key for the provider you want (Anthropic, OpenAI, xAI, or another OpenAI-compatible endpoint). The module sends the conversation, including tool results, to that endpoint. The key stays in the environment of the process you started. Proposed names, not reserved in code yet:

- `CALLBOUND_MODEL_BASE_URL`
- `CALLBOUND_MODEL_API_KEY`
- `CALLBOUND_MODEL_NAME`

Those names are a suggestion so contributors do not invent three incompatible ones. Change them in the pull request that adds the module, and update this page in that same pull request.

The key must not be written to the SQLite file, to a log line, to an issue, or to a test fixture. Tests of the agent use a fake transport.

## What it will and will not do

It will let you ask questions of the local store without first configuring a separate MCP host, using the model you already pay for.

It will not:

- upload the database to a service run by this project (there is no such service)
- hide the provider hop: the endpoint you set receives the prompts and the rows the agent pulled
- bypass the write gate: a mutation stays pending until `approve_proposal` for that exact call. On a client with no confirmation prompt, the agent can call that tool itself
- ship in the skeleton

## Relationship to external agents

External agents connect over MCP. [Agents](agents.md). The built-in agent is for the person who is already running the process and wants a model in the same place as the data. Both paths read one store. Hosted Claude, ChatGPT, and Grok remain optional clients. They are not required in order to use the module, and the module is not required in order to use them.
