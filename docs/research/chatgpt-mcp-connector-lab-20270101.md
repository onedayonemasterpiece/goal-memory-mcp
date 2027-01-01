# ChatGPT MCP connector lab — 2027-01-01

Purpose: give the owner a separate, low-risk MCP endpoint for ChatGPT custom-server discovery and tool-call testing, without connecting the production Goal Memory runtime.

Transport: MCP Streamable HTTP over the existing owner-controlled HTTPS edge at the dedicated path /goal-memory-lab/mcp/. The application binds only to 127.0.0.1 behind its own service, release and Python environment.

The public tool surface is fixed to lab_info (static capabilities), ping (bounded nonce round-trip) and echo (bounded short text round-trip). It has no production adapters/configuration, PostgreSQL, secrets, filesystem, shell/eval, arbitrary network access, Kaggle worker, WSS, tunnel, relay or data-plane proxy. Echo and ping do not persist or forward input. Request body cap is 16 KiB and request rate cap is 90 MCP HTTP requests/minute.

Evidence gates: local protocol tests; host health; public HTTPS MCP initialize/list/call via an independent MCP client; then owner manually adds the URL through ChatGPT web UI and confirms tools plus invocation. An independent client or HTTP response does not imply the manual ChatGPT gate passed.

Non-claims: no Kaggle worker, direct-IP/WSS, production Goal Memory auth, PostgreSQL, memory tools, persistence, recovery or production product acceptance. GM-0583 remains unchanged; its direct-IP/no-relay and Kaggle policy boundary is not superseded by this separate HTTPS-only test.
