# Connecting agents

Checked against public docs on 12 December 2026. Nothing in this page was verified by connecting a live Claude, ChatGPT, or Grok account. The server those docs would connect to over HTTPS is not built. The only server in this repository speaks stdio and exposes `ping`.

## What works today

A local MCP client can start this process and call `ping`.

Claude Desktop's local config is the one written out in the [README](../README.md). The file is `claude_desktop_config.json`, and the entry is `mcpServers` with `command` and `args`. That shape is what the [MCP local-server guide](https://modelcontextprotocol.io/docs/2026-07-28/develop/connect-local-servers) (revision 2026-07-28) and the [Python SDK host guide](https://py.sdk.modelcontextprotocol.io/get-started/real-host/) describe. Use an absolute path to `uv`. Quit the desktop app fully after editing the file.

Claude Desktop's local stdio servers are a different mechanism from Claude's hosted connectors. Anthropic's help center says local servers configured in `claude_desktop_config.json` use your machine, and that remote connectors are reached from Anthropic's infrastructure ([custom connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp), updated 6 December 2026).

Other local clients that can launch a subprocess can use the same command:

```bash
uv run --directory /absolute/path/to/callbound callbound
```

Claude Code's project config file has changed across releases. Follow Claude Code's current MCP documentation rather than a JSON snippet this repository has not re-tested. The process you want it to launch is the command above.

## Hosted assistants

Hosted Claude (claude.ai and remote connectors in the Claude apps), ChatGPT, and Grok connect to a **remote** MCP server. They do not spawn `uv run callbound` on your laptop.

A server on localhost, or on a private address such as `10.x`, `172.16.x`, or `192.168.x`, is not a server those clouds can open. A home self-host needs a tunnel or a reverse proxy that presents a public HTTPS URL. callbound does not ship that proxy. You would run one only after the HTTP listener exists.

What each vendor documents:

| Client | What their docs require | Source checked |
| --- | --- | --- |
| Claude custom connectors | The connector is opened from Anthropic's infrastructure, on TCP port 443. A URL with another port is refused. A server on a private network is unreachable unless you publish it. Local stdio remains available in Claude Desktop and is not available in claude.ai. | [Claude Help Center](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp), [add an unlisted connector](https://claude.com/docs/connectors/custom/add-unlisted) |
| ChatGPT | Custom MCP servers use SSE or streaming HTTP. You provide a public server URL, or ChatGPT's Secure MCP Tunnel. OAuth is one of the documented auth choices. | [Add a custom MCP server](https://developers.openai.com/api/docs/guides/custom-mcp-server), [Connect and test a plugin](https://developers.openai.com/plugins/deploy/connect-chatgpt) |
| Grok | Grok's servers must reach the MCP server on the public internet. Localhost and private-network URLs are rejected. Their tunneling page names ngrok and Cloudflare Tunnel. It says Cloudflare quick tunnels do not support SSE, and that Streamable HTTP does work with them. | [Custom MCP server tunneling](https://docs.grok.com/grok/connectors/custom-mcp-tunneling), page dated 23 November 2026 |

Those pages also describe auth choices (OAuth, and in some clients an API key or no auth). callbound's plan for a published listener is OAuth 2.1 as the MCP spec defines it, not a shared bearer token pasted into a chat product. That listener is v0.3. Until it exists, there is no URL to paste.

## Planned transport

v0.3 implements [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) from MCP revision 2026-07-28:

- The server exposes one HTTP path that accepts POST. The spec's example is `https://example.com/mcp`.
- Each JSON-RPC message is its own POST. The response is either one JSON object or an SSE stream for that request.
- That revision removed the old GET stream and protocol-level sessions. Clients still have to tolerate older servers. callbound should implement the 2026-07-28 behavior and track later revisions rather than the 2024-11-05 HTTP+SSE transport.
- Bind to `127.0.0.1` when the listener is local. Reject a bad `Origin` header.

Authorization for that listener follows the [MCP authorization specification](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization), same revision. The server acts as an OAuth 2.1 resource server. The spec bases that on OAuth 2.1 IETF draft `draft-ietf-oauth-v2-1-13`, not on a finished OAuth 2.1 RFC. It also requires protected-resource metadata (RFC 9728) and a `resource` indicator (RFC 8707) so the token is for this server. stdio should not use this OAuth flow. The spec says stdio servers take credentials from the environment instead. The skeleton needs none.

When the MCP spec moves past 2026-07-28, v0.3 follows the revision that is current at implementation time. This page should be updated in that same change. The draft number above is what the 2026-07-28 authorization page named on 12 December 2026.

## What the agent is allowed to see

Today the ungated reads are `ping` and `list_audit_log`. A write returns a preview and stays pending until `approve_proposal`. After search and filter exist, an ungated read returns ledger rows to the client, and the client can forward them to its provider. [Privacy](privacy-and-security-model.md).

`tag_transaction`, `add_category_rule`, and `mark_transfer` return a preview and leave the change pending. They do not change the store in that call. A client that can show a form gets a confirm checkbox. A client that cannot gets a pending proposal and no mutation until `approve_proposal`. `approve_proposal` and `decline_proposal` are destructive, so a host app can prompt before they run. On a client that shows no confirmation prompt, the agent can call `approve_proposal` itself. `list_audit_log` reads the audit log without approval. Issues #9–#18.

## Bring your own key

The built-in agent is a module in this repository, not a connection to a hosted callbound. [BYOK agent](byok-agent.md).
