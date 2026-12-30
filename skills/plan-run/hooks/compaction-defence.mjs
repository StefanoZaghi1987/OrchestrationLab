// Compaction defence: after a compaction, puts the message that opened the
// conversation and the words of the conversation back into the context, word
// for word, each within its fixed share; in the main conversation, and when
// exactly one run is open in docs/runs on the branch checked out, it also
// puts the state of that run back within its own share. It finds its own
// copies of earlier compactions by their frame alone, so the marks, the
// labels, the sentences of line 2 and the final sentence never change once
// shipped. At a later compaction it carries the range of a copy over byte
// for byte and writes only the frame again. It reads nothing outside the
// working directory, never blocks a compaction, writes no file and stores
// nothing: when the hook fails, the summary goes out as the harness made it.

const OPENING_MARK = 'Compaction defence: the message that opened the conversation, put back after the summary.'
const WORDS_MARK = 'Compaction defence: the words of the conversation, put back after the summary.'
const RUN_MARK = 'Compaction defence: the state of the run, put back after the summary.'
const FINAL_SENTENCE = 'When this message disagrees with the code, the checks or the files, trust the code, the checks and the files.'
const NOTHING_LEFT = 'Nothing was left out.'
const ALARM_PREFIX = 'Context alarm: this conversation holds about '
const SUMMARY_PREFIX = 'This session is being continued from a previous conversation'
const USER_LABEL = 'User'
const ASSISTANT_LABEL = 'Assistant'
const OPENING_SHARE = 4000
const WORDS_SHARE = 4000
const RUN_SHARE = 2000
const OPENING_CUT = 'the opening message is cut at its end'
const WORDS_DROPPED = 'the oldest words are left out'
const WORDS_CUT = 'the oldest words are cut at their start'
const OPENING_GONE = 'the opening message is gone: the transcript begins with the summary of an earlier compaction'
const OPENING_ABSENT = 'the opening message is gone: the transcript does not begin with the opening message'
const RUN_ON_OTHER_BRANCH = 'the state of the run is left out: the branch of the state file is not the branch of this working directory'
const RUN_WITHOUT_BRANCH = 'the state of the run is left out: this working directory has no branch'

const firstLineOf = text => {
  const at = text.indexOf('\n')
  return at < 0 ? text : text.slice(0, at)
}

const lastLineOf = text => {
  const lines = text.split('\n')
  for (let n = lines.length - 1; n >= 0; n -= 1) {
    if (lines[n].trim() !== '') return lines[n]
  }
  return ''
}

const notices = list =>
  list.length === 0
    ? NOTHING_LEFT
    : list.map((one, n) => (n === 0 ? one.charAt(0).toUpperCase() + one.slice(1) : one)).join('; ') + '.'

const message = (mark, list, range) => [mark, notices(list), range, FINAL_SENTENCE].join('\n')

const kindOf = row => {
  if (!row || row.role !== 'user' || (row.toolUses?.length ?? 0) !== 0 || (row.toolResults?.length ?? 0) !== 0) return null
  const text = row.text ?? ''
  const mark = [OPENING_MARK, WORDS_MARK, RUN_MARK].find(one => firstLineOf(text) === one)
  return mark !== undefined && lastLineOf(text) === FINAL_SENTENCE ? mark : null
}

// The range of a copy is its lines 3 to n-1: the lines between its line 2 and
// its final sentence, taken as they are. The blank lines that a copy may hold
// after the final sentence are not part of the range.
const rangeOf = text => {
  const lines = text.split('\n')
  let end = lines.length - 1
  while (end > 0 && lines[end].trim() === '') end -= 1
  return lines.slice(2, end).join('\n')
}

const isWords = row =>
  (row.role === 'user' || row.role === 'assistant') &&
  (row.text ?? '') !== '' &&
  !kindOf(row) &&
  !firstLineOf(row.text ?? '').startsWith(ALARM_PREFIX)

const openingMessage = text => {
  const plain = message(OPENING_MARK, [], text)
  if (plain.length <= OPENING_SHARE) return plain
  // Cut at its end, at the last whole line that still fits the share.
  const lines = text.split('\n')
  const fits = count => message(OPENING_MARK, [OPENING_CUT], lines.slice(0, count).join('\n')).length <= OPENING_SHARE
  let count = lines.length
  while (count > 0 && !fits(count)) count -= 1
  return message(OPENING_MARK, [OPENING_CUT], lines.slice(0, count).join('\n'))
}

// A stretch of a carried range has the same shape as a fresh one, a label and
// a text without its label line. The cut parts the range at its blank lines;
// a part whose first line is a label line starts a stretch, and a part that
// is not stays with the stretch before it. The first part, when no stretch
// stands before it, is a stretch without a label, and it leaves first.
const labelOf = line => (line === USER_LABEL + ':' ? USER_LABEL : line === ASSISTANT_LABEL + ':' ? ASSISTANT_LABEL : null)

const carriedStretches = carried => {
  const out = []
  for (const part of carried.split('\n\n')) {
    const label = labelOf(firstLineOf(part))
    if (label === null && out.length > 0) out[out.length - 1].text += '\n\n' + part
    else out.push({ label: label, text: label === null ? part : part.slice(firstLineOf(part).length + 1) })
  }
  return out
}

const wordsMessage = (carried, stretches, openingGone, openingAbsent, lostBefore, runClauses) => {
  const render = list => list.map(one => (one.label ? one.label + ':\n' : '') + one.text).join('\n\n')
  const head = (openingGone ? [OPENING_GONE] : openingAbsent ? [OPENING_ABSENT] : [])
    .concat(runClauses ?? [])
    .concat(lostBefore ? [WORDS_DROPPED] : [])
  const whole = carried === null ? stretches : [{ text: carried }].concat(stretches)
  const plain = message(WORDS_MARK, head, render(whole))
  if (plain.length <= WORDS_SHARE) return plain
  // Whole stretches leave from the oldest end until the message fits; one
  // stretch alone longer than the share keeps its last characters, and its
  // label line stands before them. The cut is the one rule that may read
  // inside a carried range: it reads only whether the first line after a
  // blank line is a label line, the range is cut in labelled stretches, and
  // a quoted label can move the cut edge only.
  const units = carried === null ? stretches : carriedStretches(carried).concat(stretches)
  let kept = units
  let dropped = false
  const lost = head.includes(WORDS_DROPPED)
  const droppedClauses = lost ? head : head.concat([WORDS_DROPPED])
  while (kept.length > 1 && message(WORDS_MARK, droppedClauses, render(kept)).length > WORDS_SHARE) {
    kept = kept.slice(1)
    dropped = true
  }
  if (dropped && message(WORDS_MARK, droppedClauses, render(kept)).length <= WORDS_SHARE) {
    return message(WORDS_MARK, droppedClauses, render(kept))
  }
  const cut = head.concat(dropped && !lost ? [WORDS_DROPPED, WORDS_CUT] : [WORDS_CUT])
  const last = kept[kept.length - 1]
  const label = last.label ? last.label + ':\n' : ''
  const room = WORDS_SHARE - message(WORDS_MARK, cut, label).length
  const text = room > 0 ? last.text.slice(Math.max(0, last.text.length - room)) : ''
  return message(WORDS_MARK, cut, label + text)
}

const readText = async ($, path) => {
  try {
    return await $.fs.read(path)
  } catch (failure) {
    return null
  }
}

// The value of `Name: ` on the meta line of a state file: the text up to the
// next `·` or to the end of the line, trimmed, with one pair of backticks
// removed.
const fieldOf = (line, name) => {
  const at = line.indexOf(name)
  if (at < 0) return ''
  let rest = line.slice(at + name.length)
  const stop = rest.indexOf('·')
  if (stop >= 0) rest = rest.slice(0, stop)
  rest = rest.trim()
  return rest.length > 1 && rest.startsWith('`') && rest.endsWith('`') ? rest.slice(1, -1).trim() : rest
}

const runLineOf = state => {
  const marker = '**Run:**'
  const line = state.split('\n').find(one => one.includes(marker))
  return line === undefined ? '' : line.slice(line.indexOf(marker) + marker.length).trim()
}

// The text after a marker on its line, as the `**Next step:**` line holds it.
const afterMarker = (text, marker) => {
  const line = text.split('\n').find(one => one.includes(marker))
  return line === undefined ? null : line.slice(line.indexOf(marker) + marker.length).trim()
}

// A section runs to the next line that starts with `## ` or to the end of
// the file, without its heading, with trailing blank lines dropped.
const sectionOf = (text, name) => {
  const lines = text.split('\n')
  const at = lines.findIndex(one => one.trim() === '## ' + name)
  if (at < 0) return null
  let end = lines.length
  for (let n = at + 1; n < lines.length; n += 1) {
    if (lines[n].startsWith('## ')) {
      end = n
      break
    }
  }
  const body = lines.slice(at + 1, end)
  while (body.length > 0 && body[body.length - 1].trim() === '') body.pop()
  return body.join('\n')
}

const GITDIR_PREFIX = 'gitdir: '
const HEAD_PREFIX = 'ref: refs/heads/'

// The branch checked out, from `.git/HEAD`. When `.git` is a file, it names
// the Git folder of a worktree, and the `HEAD` there decides. A detached
// head, and a file that cannot be read, give no branch.
const branchOfHead = async $ => {
  let head = await readText($, '.git/HEAD')
  if (head === null) {
    const dotGit = await readText($, '.git')
    if (dotGit === null) return null
    const at = dotGit.indexOf(GITDIR_PREFIX)
    if (at < 0) return null
    const named = firstLineOf(dotGit.slice(at + GITDIR_PREFIX.length)).trim()
    if (named === '') return null
    const folder = /^([A-Za-z]:)?\//.test(named) ? named : (await $.session.cwd()) + '/' + named
    head = await readText($, folder + '/HEAD')
  }
  if (head === null) return null
  const line = firstLineOf(head).trim()
  return line.startsWith(HEAD_PREFIX) ? line.slice(HEAD_PREFIX.length) : null
}

// The path of a run brief must be relative, hold no `..` segment, and resolve
// inside the working directory; separators and case do not count.
const insideCwd = async ($, path) => {
  if (path === '' || path.startsWith('/') || path.startsWith('\\') || /^[A-Za-z]:[\\/]/.test(path)) return false
  if (path.split(/[\\/]/).includes('..')) return false
  let realPath = null
  try {
    realPath = (await $.fs.stat(path, { resolve: true })).realPath
  } catch (failure) {
    return false
  }
  if (typeof realPath !== 'string') return false
  const norm = one => one.replace(/\\/g, '/').toLowerCase()
  const root = norm(await $.session.cwd())
  const target = norm(realPath)
  return target === root || target.startsWith(root + '/')
}

// The five passages of the part about the run, in their order. A passage
// whose source line or section is absent holds null and is left out. The
// next step shares its label line with its text; the sections have theirs
// on a line of their own.
const slotsOf = (state, brief) => [
  { label: 'Next step', inline: true, text: afterMarker(state, '**Next step:**') },
  { label: 'Open questions', text: sectionOf(state, 'Open questions') },
  { label: 'Decisions to confirm', text: sectionOf(state, 'Decisions to confirm') },
  { label: 'Scope', text: sectionOf(brief, 'Scope') },
  { label: 'Limits', text: sectionOf(brief, 'Limits') },
]

const passageText = one => (one.inline ? one.label + ': ' : one.label + ':\n') + one.text

const joinAnd = labels =>
  labels.length === 1 ? labels[0] : labels.slice(0, -1).join(', ') + ' and ' + labels[labels.length - 1]

// Line 2 names the passages of one fate in one clause, the labels joined
// with `and`, the clauses in the order of the passages that they name.
const runNotices = (slots, cutLabel, noRoom) => {
  const order = []
  const groups = {}
  for (const one of slots) {
    let fate = null
    if (one.text === null) fate = 'missing'
    else if (one.label === cutLabel) fate = 'cut'
    else if (noRoom.includes(one.label)) fate = 'noRoom'
    else continue
    if (!groups[fate]) {
      groups[fate] = []
      order.push(fate)
    }
    groups[fate].push(one.label)
  }
  return order.map(fate => {
    const labels = groups[fate]
    const many = labels.length > 1
    const verb =
      fate === 'cut'
        ? many ? ' are cut at their end' : ' is cut at its end'
        : fate === 'noRoom'
          ? many ? ' have no room' : ' has no room'
          : many ? ' are missing from their files' : ' is missing from its file'
    return joinAnd(labels) + verb
  })
}

// The part about the run: the passages stay in order while the share holds,
// the passage where the share ends is cut at whole lines, and the passages
// after it are left out.
const runMessage = slots => {
  const present = slots.filter(one => one.text !== null)
  const render = (kept, cutOne, noRoom) =>
    message(RUN_MARK, runNotices(slots, cutOne === null ? null : cutOne.label, noRoom),
      kept.map(passageText).concat(cutOne === null ? [] : [passageText(cutOne)]).join('\n\n'))
  if (render(present, null, []).length <= RUN_SHARE) return render(present, null, [])
  for (let at = present.length - 1; at >= 0; at -= 1) {
    const kept = present.slice(0, at)
    const noRoom = present.slice(at + 1).map(one => one.label)
    const lines = present[at].text.split('\n')
    for (let count = lines.length; count >= 1; count -= 1) {
      const cutOne = { label: present[at].label, text: lines.slice(0, count).join('\n') }
      const text = render(kept, cutOne, noRoom)
      if (text.length <= RUN_SHARE) return text
    }
  }
  return render([], null, present.map(one => one.label))
}

// The walk over `docs/runs`: the part is built only when exactly one folder
// satisfies the whole rule. A state file or a run brief that cannot be read
// marks the whole part absent, and nothing is said. One candidate that only
// the branch leaves out gives the clause of line 2 instead of a part.
const findRun = async $ => {
  let entries = null
  try {
    entries = await $.fs.list('docs/runs')
  } catch (failure) {
    return null
  }
  const folders = (entries ?? []).filter(one => one && !one.isLink && one.kind === 'dir')
  const head = await branchOfHead($)
  let broken = false
  const open = []
  const moved = []
  for (const one of folders) {
    const state = await readText($, 'docs/runs/' + one.name + '/state.md')
    if (state === null) {
      broken = true
      continue
    }
    if (!runLineOf(state).toLowerCase().startsWith('open')) continue
    const meta = state.split('\n')[2] ?? ''
    const named = fieldOf(meta, 'Branch: ')
    const briefPath = fieldOf(meta, 'Run brief: ')
    const brief = (await insideCwd($, briefPath)) ? await readText($, briefPath) : null
    if (brief === null) {
      broken = true
      continue
    }
    if (head === null || head !== named) moved.push(head === null)
    else open.push({ state: state, brief: brief })
  }
  if (broken) return null
  if (open.length === 1) return { clauses: [], slots: slotsOf(open[0].state, open[0].brief) }
  if (open.length === 0 && moved.length === 1) {
    return { clauses: [moved[0] ? RUN_WITHOUT_BRANCH : RUN_ON_OTHER_BRANCH], slots: null }
  }
  return null
}

export function register(on, options) {
  on('session.compact', async ($, e, next) => {
    const result = await next(e)
    if (options?.compaction_defence === false) return result
    if (result?.skip) return result
    if (e.trigger === 'precompute') return result
    if (!e.messages || e.messages.length === 0) return result
    // The newest copy of each kind wins: its range is carried over, and the
    // prose of the words starts after it. Every copy leaves the result.
    const newest = {}
    let wordsAt = 1
    e.messages.forEach((row, at) => {
      const kind = kindOf(row)
      if (!kind) return
      newest[kind] = row
      if (kind === WORDS_MARK) wordsAt = at + 1
    })
    const carriedOpening = newest[OPENING_MARK] ? rangeOf(newest[OPENING_MARK].text) : null
    const carriedWords = newest[WORDS_MARK] ? rangeOf(newest[WORDS_MARK].text) : null
    const first = e.messages[0]
    // The transcript begins with the summary of an earlier compaction: the
    // opening is unrecoverable, and so it is when the defence was off at an
    // earlier compaction. In any other state without an opening message, the
    // clause of line 2 names no cause.
    const openingGone = carriedOpening === null && isWords(first) && first.text.startsWith(SUMMARY_PREFIX)
    const openingAbsent = carriedOpening === null && !isWords(first)
    const openingText = carriedOpening !== null ? carriedOpening : openingGone || openingAbsent ? null : first.text
    // The words that sit in the transcript before the newest copy of the words
    // come back nowhere: the range of the copy comes first, and the prose
    // starts after it. The summary is not a word.
    const lostBefore = e.messages
      .slice(1, Math.max(1, wordsAt - 1))
      .filter(row => isWords(row) && !firstLineOf(row.text ?? '').startsWith(SUMMARY_PREFIX))
      .length > 0
    const prose = e.messages
      .slice(wordsAt)
      .filter(isWords)
      .map(row => ({ label: row.role === 'assistant' ? ASSISTANT_LABEL : USER_LABEL, text: row.text }))
    const kept = (result.messages ?? []).filter(row => !kindOf(row))
    // The part about the run exists in the main conversation only, and the
    // walk decides it; the line 2 of the words may still have to name a run
    // that the branch leaves out.
    let runPart = null
    let runClauses = []
    if (!e.agentId) {
      const run = await findRun($)
      if (run) {
        if (run.slots !== null) runPart = { role: 'user', text: runMessage(run.slots), toolUses: [] }
        runClauses = run.clauses
      }
    }
    const built = []
    if (openingText !== null) built.push({ role: 'user', text: openingMessage(openingText), toolUses: [] })
    if (prose.length > 0 || (carriedWords !== null && carriedWords !== '')) {
      built.push({ role: 'user', text: wordsMessage(carriedWords === '' ? null : carriedWords, prose, openingGone, openingAbsent, lostBefore, runClauses), toolUses: [] })
    }
    if (runPart !== null) built.push(runPart)
    return { ...result, messages: [...kept, ...built] }
  }).catch(($, e, next) => next(e))
}
