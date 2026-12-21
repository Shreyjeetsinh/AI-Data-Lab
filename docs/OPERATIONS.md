# Private deployment runbook

Release 0.1.0 is for local evaluation. A future operator can use this guide to prepare an isolated pilot. Keep it off the public internet until access, data handling, provider contracts, recovery and usability are verified. There is no automatic release.

## Runtime and boundaries

Use one Python 3.12 process per instance. The FastAPI application serves the files in web, receives analysis requests, invokes the matching module, and returns a JSON result. The Python and JavaScript tests require no external services. Docker files target Linux. Use dedicated instances and databases per client organization for the pilot. Four concurrent requests can enter processing. Per-process quotas allow 100 POST requests per login in a rolling minute and 600 total requests per minute in private mode. If scaling beyond one worker, move limits, state and confirmation handling to shared infrastructure first.

Local mode restricts client and host to loopback and has no login. It runs sample orders only. The optional private mode requires HTTP Basic credentials mapped by the server to a customer. It is intended for tightly restricted operators behind a TLS gateway, with no user registration, logout or forgotten-password flow. Use a gateway with managed sign-in, MFA, revocation and failed-login throttling for external access. Prevent bypass of that gateway. Preserve the application authorization header or integrate and retest the customer mapping. Do not use shared passwords.

## Configure a private instance

1. Build on an approved host with network access to the package index and Docker image registry. Review pinned dependencies and licences. The container defaults to private mode and requires configuration.
2. Supply variables through your secret manager. A noncommitted environment file with mode 0600 is an alternative for isolated staging. The example file contains no secrets. The application reads process variables directly. Do not source the file as a shell script.
3. Configure an HTTPS reverse proxy. Use a dedicated origin, no permissive CORS, strict origin and host checks, upload and request duration limits, trusted certificates and access logs free of bodies, cookies, authorization values and query strings. Block public access to the application port.
4. Mount a dedicated persistent volume writable only by UID 10001. Restrict egress to the configured service hosts. The PDF subprocess needs a small amount of memory and CPU. Apply container memory, process and CPU limits and isolate uploads before accepting untrusted documents.
5. Test with synthetic users on a staging network. Verify 401 without credentials, rejected cross-customer orders, model limits, a successful sandbox return, replay and timeout recovery. Review the release matrix with the operator before using customer data.

```sh
docker build -t ai-data-lab:0.1.0 .
docker run --rm --name ai-data-lab --env-file .env.private -p 127.0.0.1:8175:8000 -v lab-state:/state --memory 2g --cpus 2 ai-data-lab:0.1.0
```

| Variable | Meaning |
|---|---|
| PROFILE | local by default in Python, private by default in Docker |
| PUBLIC_ORIGIN | Exact HTTPS origin of the private view without a trailing slash |
| ACCOUNTS_JSON | JSON object keyed by login. Each value has password and customer. Use unique random passwords of at least 20 characters. Customer IDs must use 1 to 60 letters, digits, underscores or hyphens. Treat the entire object as a secret. |
| STATE_DB | Writable SQLite path. Local default is state.sqlite3. Container default is /state/lab.sqlite3. |
| CHAT_MODEL and CHAT_KEY | Optional provider model identifier and bearer credential. Set both together. |
| CHAT_URL | Complete HTTPS chat endpoint. Defaults to https://api.openai.com/v1/chat/completions |
| CHAT_CALLS_PER_DAY | Global UTC request ceiling persisted before each attempt. Set from 1 to 100000 when enabling a model. Leave at zero with no model. |
| ORDERS_URL and ORDERS_KEY | Optional HTTPS base URL and service token. Set both together. No live store is bundled. |

## HTTP interface

GET /healthz returns process health without authentication. It does not check provider delivery. GET /api/tools returns field definitions and synthetic defaults. POST /api/{project} accepts the JSON objects in examples. Send X-Lab with value 1, Content-Type application/json and a known Content-Length up to 2,000,000 bytes. Browser origins must match the expected origin. Use raw PDF bytes with the same custom header and application/pdf at POST /api/pdf. The returned text uses form-feed page separators. Scans require independent OCR. Only use trusted files locally. Linux applies child memory and CPU limits in addition to a subprocess timeout. Other operating systems have timeout protection only.

Errors have an error string. Handle 401 for authentication, 403 for origin rejection, 413 for size, 422 for invalid inputs or an unavailable option, 429 for application capacity, 502 for upstream issues and 500 for unexpected errors. Check order state before retrying a write. Avoid automatic retries on write requests.

## Chat adapter

The operator must choose a model that supports the [chat completions contract](https://developers.openai.com/api/reference/resources/chat). Set model to true in a request or select the opt-in checkbox. Requests send a system instruction and JSON text as the user message. The adapter reads choices[0].message.content. The per-call completion cap is 700 tokens and the serialized payload cap is 10,000 characters. The timeout is 18 seconds per HTTP operation. The local path requires no provider.

Document answers send a question and selected passages, research sends the objective and selected evidence, and support sends only the message for classification. A brief uses up to three model calls. Review the provider’s retention policy and get data-sharing authorization. A request cap is not a currency budget. Set provider spend controls and disable access by removing credentials when necessary. A configured provider failure surfaces an error instead of reporting a successful answer.

## Order service adapter

The operator must provide a compatible service or map these endpoints to the store. Use a service token with the smallest necessary permissions. The provider must enforce the same ownership and return policy as the app, including concurrent requests.

- GET /customers/{customer}/orders/{order} must return customer_id, order_id, product, status, eligible as a boolean, and return_id as null or the existing receipt. Order IDs are normalized to uppercase. Use 403 or 404 for unavailable records.
- POST /customers/{customer}/orders/{order}/returns accepts an empty JSON object and an Idempotency-Key stable for that customer and order. Return the same IDs and a nonempty return_id. Provide atomic deduplication, eligibility checks and receipt lookup at the provider. This version supports one whole-order request per order.
- A request starts with a returned confirm token. Send it with the same order within five minutes after confirmation. The server rechecks ownership and eligibility and consumes the token before calling the provider. A lost response requires a fresh status lookup. The app never initiates a monetary refund.
- No default email or helpdesk connection exists. Human escalation produces a summary for manual routing.

## Data, recovery and monitoring

Source passages, raw clips, order messages and CSV inputs are not written to application storage. The browser holds edited data in the tab. Decoded grayscale images are sent to the analysis server. Exported files remain on the operator’s device. No analytics scripts are included. Model and order services may retain their own records. SQLite holds daily call counts, local return receipts and short-lived confirmation records. Expired tokens are rejected and removed during subsequent confirmation processing. Configure scheduled cleanup, encrypted storage, retention periods, deletion procedures, controller contacts and customer terms before collecting real records.

Run backup.py from the host or inside the container with a protected destination. It refuses to overwrite an existing path. Backups are plain SQLite files. Use encrypted storage and an isolated copy for restore tests. Set an approved backup frequency, recovery time and retention period before launch.

```sh
python backup.py state.sqlite3 snapshot.db
python backup.py snapshot.db restored.db
```

For rollback, stop writes, record outstanding provider receipts, snapshot state, restore the last tested image and a compatible database, then check health, authentication and known orders before reconnecting traffic. Reconcile provider writes and model usage separately. Restoring a database cannot reverse a provider action or reset a billing obligation.

Assign an operator for uptime, latency, authentication failures, 429 and 5xx rates, disk space and model usage. Check alert delivery in staging and rehearse recovery with an isolated database. Customer billing, external analytics and public search indexing are outside this build.
