# Step 13: auth and providers

Goal: understand how an agent talks to many LLM services, and how it finds and protects the credential for each.

![How pi finds a credential for each request](images/13-auth-flow.svg)

## Two separate problems

1. **Providers**: Anthropic, OpenAI, Google and others each have a different HTTP API. The loop should not care.
2. **Auth**: each request must prove who is paying. Keys and tokens must be found, stored, refreshed and kept secret.

Both live in layer 1 (`packages/ai`), with storage in layer 3.

## Part A: the provider abstraction

The loop calls one function: `streamFn(model, context, options)` (step 3, line 412). Behind it:

| Concept | What it is | Where |
|---|---|---|
| **API** | a wire protocol, such as Anthropic Messages or OpenAI Responses | `ai/src/api/*.ts`, one large file each |
| **Provider** | a company or gateway: id, base URL, auth methods, model list | `ai/src/providers/*.ts`, small files |
| **Model** | id, context window, prices, capabilities | `*.models.ts`, generated catalog |

Several providers can share one API. Many companies offer an OpenAI-compatible endpoint, so they reuse `openai-completions.ts` and differ only in base URL and key.

Look at one provider end to end: [providers/anthropic.ts](../pi/packages/ai/src/providers/anthropic.ts). At the bottom:

```ts
return createProvider({
    id: "anthropic",
    name: "Anthropic",
    baseUrl: "https://api.anthropic.com",
    auth: { apiKey: anthropicApiKeyAuth(), oauth: ... },
    ...
});
```

The API adapter's job is translation in both directions: pi's `Message[]` and `Tool[]` into the provider's request JSON, and the provider's streaming response into pi's common event list (`start`, `text_delta`, `toolcall_delta`, `done`; step 2). Open [api/anthropic-messages.ts](../pi/packages/ai/src/api/anthropic-messages.ts) and skim only the function names to see how much work that is.

The model's metadata drives harness behaviour elsewhere: `contextWindow` sets the compaction threshold (step 6), `cost` feeds the cache-warming decision (step 11).

## Part B: auth

File: [ai/src/auth/types.ts](../pi/packages/ai/src/auth/types.ts). Read the interfaces at lines 7, 17-37, 65, 174, 225, 256.

### Two kinds of credential

```ts
type Credential = ApiKeyCredential | OAuthCredential;

interface ApiKeyCredential { type: "api_key"; key?: string; env?: ProviderEnv }
interface OAuthCredential  { type: "oauth"; access: string; refresh: string; expires: number }
```

| | API key | OAuth |
|---|---|---|
| You get it by | copying it from the provider's console | signing in through a browser |
| Lifetime | until revoked | access token is short-lived |
| Needs refresh | no | yes, using the refresh token |
| Typical use | pay-per-token billing | a subscription plan |

### What auth produces

Whatever the source, the result is the same small object (line 7):

```ts
interface ModelAuth { apiKey?: string; headers?: ProviderHeaders; baseUrl?: string }
```

This is what gets attached to the HTTP request.

### Resolution order

[auth/resolve.ts:33](../pi/packages/ai/src/auth/resolve.ts) `resolveProviderAuth`. In order:

1. **An explicit key** passed for this run (the `--api-key` flag or an SDK option).
2. **A stored credential** for this provider in `auth.json`.
   - `oauth`: refresh first if needed, then use.
   - `api_key`: use it.
3. **Ambient sources**: environment variables such as `ANTHROPIC_API_KEY`, or cloud credential files.
4. Otherwise: not configured.

Note the comment at the top of that function: a stored credential "owns the provider". If a stored OAuth token fails to refresh, pi does not silently fall back to an environment variable. Silent fallback would mean you could be billed on a different account without noticing.

### OAuth refresh, and why it needs a lock

Access tokens expire. Pi refreshes when less than 5 minutes of validity remain (`DEFAULT_OAUTH_MINIMUM_VALIDITY_MS`, line 102).

The danger: many providers **rotate** the refresh token. Using it once returns a new one and invalidates the old. Now imagine two pi windows open, both noticing the token is about to expire:

```
window A: refresh(old) -> gets new1, old is now dead
window B: refresh(old) -> rejected. B is logged out.
```

So refresh runs inside a lock on the credential store (`refreshStoredOAuthCredential`, line 119). The second caller waits, then finds a fresh token already saved and uses it. The lock works across processes because it is a file lock.

Read the comment above that function for a second subtle point: once a refresh has started it must not be cancelled, because the provider may already have rotated the token. Cancelling could throw away the only valid one.

### Tokens can expire mid-run

An agent run can last an hour. So auth is resolved **per request**, not once at startup. In the loop:

```ts
// agent-loop.ts:409
const resolvedApiKey = (config.getApiKey ? await config.getApiKey(config.model.provider) : undefined) || config.apiKey;
```

### Storage

[auth-storage.ts](../pi/packages/coding-agent/src/core/auth-storage.ts) implements the `CredentialStore` interface with a JSON file, `~/.pi/agent/auth.json`.

- One entry per provider id.
- Created with file mode `0o600`: readable only by your user (line 37).
- All writes go through one method, `modify`, under a file lock.
- A key can be a command instead of a literal: `"key": "!security find-generic-password ..."`. Pi runs it when needed, so the secret stays in your password manager and never touches the file.

### Login

`/login` runs the provider's `login` function: prompt for a key, or open a browser and wait for the OAuth callback. The result is stored with `modify`. `/logout` deletes the entry.

## Security rules that apply to any agent

- **Never put credentials in the context.** The model does not need the key; the harness attaches it to the HTTP request. Anything in the context can be echoed in output or sent to a tool.
- **Never write secrets to the session file.** Sessions get shared and exported.
- **The agent's tools run as you.** `bash` can read `auth.json` and your environment. Auth storage protects against other users, not against the agent itself. That is step 16's topic.
- **Prefer short-lived, narrow credentials** where the provider offers them.

## Exercises

1. Read `anthropicApiKeyAuth` in [providers/anthropic.ts](../pi/packages/ai/src/providers/anthropic.ts). List, in order, every place it looks for a credential.
2. In `resolveProviderAuth`, what is returned when a stored credential is `oauth` but the provider only supports `apiKey`? Why not fall through to the environment?
3. Draw the two-window refresh race on paper, with and without the lock.
4. For the mini agent from step 8: read the key from an environment variable. Then list what you would need to add to support a subscription login.

## Check yourself

- What is the difference between an API, a provider and a model in pi?
- In what order does pi look for a credential?
- Why is OAuth refresh done under a lock?
- Why is auth resolved on every request?
