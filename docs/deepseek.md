# One paid checkpoint handoff (off by default)

This is a separate, interactive path for an **unsent** workspace edit,
including one using kept drafts. It cannot resume a provider conversation,
repeat a sent turn or take over automatically when Codex hits a limit.
Only the checkpoint task and instructions are sent, not a chat history.
A valid response enters normal draft review; it never runs or merges.

## Before considering a send

- Check [provider pricing](https://api-docs.deepseek.com/quick_start/pricing/)
  and enforce a separate provider-side limit. Local bookkeeping cannot
  guarantee a bill, cover other clients or track future price changes.
  If you cannot bound the bill, leave this disabled.
- In [workspace routing](portable-work.md#choose-and-explain-a-workspace-route),
  the **first** matching job and capability rule must name provider
  `deepseek` and model `deepseek-flash`. Ordinary workspace dispatch still
  skips paid providers. The subscription stop percentage is not a dollar limit.
- Keep a private (0700) directory named by appending `.spend` to the
  absolute STORE path. Its `policy.json` uses integer millionths of USD
  and a Unix timestamp in seconds. This example intentionally permits nothing:

```json
{"version":"deepseek-flash-usd-v1","total_microusd":0,"reserve_microusd":320000,"jobs":[],"expires":0}
```

An enabled policy requires explicit job IDs, more than 80 seconds remaining,
and enough lifetime workspace budget for the next reservation after all
confirmed and outstanding amounts. The minimum hold ($0.32) rounds up
1,048,576 input tokens at $0.30/M plus 4,096 output at $1.20/M.
It is not a price forecast. Changing policy does not reset spending.

## Send and account

For a [recovered job](portable-work.md#continue-after-a-confirmed-unsuccessful-turn),
**J** → successor ID → **A** opens the same paid preview as step 2.
The allowlist must cover the successor ID. No automatic fallback occurs.

1. Save `./satori work checkpoint STORE ID`. Keep its key. Supply
   `SATORI_DEEPSEEK_API_KEY` only in the dedicated process environment,
   never in settings, source files or command arguments.
2. Run `./satori work deepseek STORE ID CHECKPOINT`. Review the entire
   quoted request including source and references. Only confirm with
   `pay ID RESERVE_MICROUSD` if both disclosure and spending are intended.
   The [chat request](https://api-docs.deepseek.com/api/create-chat-completion)
   is non-streaming, JSON only, without tools or retries. Linux requires
   the adjacent scripts/deepseek-once and /usr/bin/curl.
3. Check `./satori work budget STORE [--json]`. Preserve STORE, STORE.jobs
   and STORE.spend together. The ledger contains the request itself, not
   just hashes. Where available, ID/usage.json provides response metadata
   for matching against billing, not a confirmed cost.
4. **Leave uncertain charges held**, including after timeout, crash or
   invalid output. Once the exact amount is confirmed by the provider,
   use `./satori work reconcile STORE ID RESERVATION ACTUAL_MICROUSD`
   and type `reconcile ID ACTUAL_MICROUSD`. This one-time local entry
   replaces the hold with the actual charge, even on overrun. It cannot
   initiate a payment, refund or another attempt.

The offline suite uses synthetic responses. Live billing and provider
response compatibility are not verified by these tests.
