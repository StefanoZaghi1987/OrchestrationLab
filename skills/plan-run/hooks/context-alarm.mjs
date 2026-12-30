// Context alarm: tells the agent once that its context has passed the limit.
// It never clears or compacts a conversation, and it stores nothing. A
// failure of it changes nothing: the `.catch` gives the event back, and
// `next` replays the result of the tool that it settled already.
//
// It listens to `tool.call` and not to the `classic.*` events: where the
// built-in guard loads (a Team or Enterprise login, or managed settings), it
// passes over the classic events of a user's mod — and over this module's
// other registration too: `session.compact`. The alarm keeps working there;
// the defence does not, until the package counts as the organization's own.
//
// hooks.json names this module alone: it imports the compaction defence and
// subscribes it on the same `on`. A failure to load this file stops both
// hooks; a failure inside one registration leaves the other standing, each
// registration carrying its own `.catch`.

import { register as registerDefence } from './compaction-defence.mjs'

export const LIMIT = 200_000 // An alarm, not a proven limit: see references/method/context.md

const PREFIX = 'Context alarm: this conversation holds about '

const message = (used, limit) =>
  `${PREFIX}${used} tokens, and the limit is ${limit}. ` +
  'Finish the current unit only: run its check, commit, finish its review if one is due, and update the state file with the exact next step. ' +
  'Start no new unit. Then say that a new session can continue from the files. ' +
  'If the unit cannot be finished soon, write decisions and failed attempts in the state file now. ' +
  'If this work has no units, finish the current step and offer to write a hand-over note.'

export function register(on, options) {
  const limit = Number(options?.context_limit ?? LIMIT)
  let warned = false

  on('tool.call', async ($, e, next) => {
    const result = await next(e)
    if (!(limit > 0) || e.agentId) return result // The size is that of the main conversation.
    const used = (await $.session.usage()).context.tokens ?? 0
    if (used < limit) {
      warned = false // After a compaction or /clear, it can warn again.
    } else if (!warned) {
      warned = true
      await $.session.append({
        message: { type: 'user', content: [{ type: 'text', text: message(used, limit) }] },
      })
    }
    return result
  }).catch(($, e, next) => next(e))

  registerDefence(on, options)
}
