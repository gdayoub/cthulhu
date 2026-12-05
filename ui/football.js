/* Original section polygons and campus artwork are rendered by stadium.js. The
 * indoor line is an exercise diagram around the field, never an aisle network. */
function footballSchematic(seat, gate) {
  const pins = [
    [2046, 789],
    [1902, 1573],
    [1131, 1573],
    [887, 1203],
    [1104, 795],
    [1528, 657],
  ]
  const end = pins[gate.charCodeAt(5) - 65],
    start = [seat.x, seat.y]
  const cx = 1520,
    cy = 1194,
    rx = 448,
    ry = 325
  const angle = ([x, y]) => Math.atan2((y - cy) / ry, (x - cx) / rx)
  let a = angle(start),
    delta = angle(end) - a
  delta = Math.atan2(Math.sin(delta), Math.cos(delta))
  const steps = Math.max(2, Math.ceil(Math.abs(delta) * 10))
  return [
    start,
    ...Array.from({ length: steps + 1 }, (_, i) => {
      const t = a + (delta * i) / steps
      return [Math.round(cx + rx * Math.cos(t)), Math.round(cy + ry * Math.sin(t))]
    }),
    end,
  ]
}

function footballApp({
  root,
  fb,
  esc,
  icon,
  logo,
  keys,
  sections,
  palette,
  links,
  maps,
  setTriggerValue,
}) {
  root.className = 'football'
  let seat = fb.section,
    busy = false,
    dialog = '',
    last = null
  const board = fb.board,
    plan = fb.plan,
    current = () => plan.sections[seat],
    places = Object.keys(board)
  const total = keys.length,
    titles = ['Gate B closes', 'Gate E fills up', 'Reception fills up', 'Gate B reopens']
  const lastMsg = fb.history.at(-1),
    caps = (s) => (s ? s[0].toUpperCase() + s.slice(1) : '')
  const friendly = (p) => (p === 'Multi-Sport' ? 'Multi-Sport Indoor Facility' : p)
  const num = (n, s) => n + ' ' + s + (n === 1 ? '' : 's')
  const dot = (p) => `<span class="fbDot ${esc(board[p].state)}"></span>`
  const button = (id, label, cls = 'fbBtn') =>
    `<button type="button" class="${cls}" data-fb="${id}">${label}</button>`
  const left = (p) => (board[p].state === 'open' ? Math.max(0, board[p].limit - plan.used[p]) : 0)
  const chain = (r) => (r?.gate ? r.gate + ' → ' + friendly(r.destination) : 'No available pair')
  const old = () => fb.previousPlan?.[seat]
  const routeChanged = () => old() && current().gate !== old().gate
  const clean = (s) => esc(s ?? '')
  function submit(action, extra = {}) {
    if (busy) return
    busy = true
    const isLive = ['fbNext', 'fbWrite', 'fbRetry'].includes(action)
    root.querySelectorAll('button,select,input,textarea').forEach((el) => (el.disabled = true))
    let msg = root.querySelector('.fbWait')
    msg.hidden = false
    msg.innerHTML = isLive
      ? 'Contacting local Qwen. The current route stays in place until the review finishes.'
      : 'Loading the drill…'
    msg.scrollIntoView({ block: 'nearest' })
    setTriggerValue('event', { action, section: seat, eventId: crypto.randomUUID(), ...extra })
  }
  function impact() {
    if (!lastMsg)
      return '<b>Opening roster</b> &nbsp; All six gates and five receiving sites are open.'
    const proof = lastMsg.decisions[0]?.quote || lastMsg.text
    const source = `<button class="fbProof" data-fb="evidence"><strong>${clean(lastMsg.time)} · ${clean(lastMsg.name)}</strong> &nbsp;“${clean(proof)}” ↗</button>`
    const effect = !current().gate
      ? 'Held. Every gate and destination pair failed a check.'
      : routeChanged()
        ? 'Previously ' +
          clean(chain(old())) +
          '. ' +
          num(lastMsg.changes, 'section assignment') +
          ' changed.'
        : 'Route unchanged here. ' +
          (lastMsg.changes
            ? num(lastMsg.changes, 'other section assignment') + ' changed.'
            : 'This report changed no section assignments.')
    return source + '<span class="fbEffect">' + effect + '</span>'
  }
  function routeStrip() {
    const r = current(),
      z = sections[seat],
      p = r.gate,
      dest = r.destination
    return `<div class="fbRoute" aria-live="polite"><div class="fbLeg" style="--sw:${palette[z.color]}">
      <span class="fbMicro">01 &nbsp; YOUR SECTION</span><label><i></i><select id="${fb.pending ? 'fbPendingSeat' : 'fbSeat'}" aria-label="Your section">${keys.map((k) => `<option value="${clean(k)}" ${k === seat ? 'selected' : ''}>${clean(k)}</option>`).join('')}</select></label><small>${caps(z.color)} area · one drill group</small></div>
      <span class="fbArrow" aria-hidden="true">→</span><div class="fbLeg"><span class="fbMicro">02 &nbsp; LEAVE THROUGH</span><strong id="${fb.pending ? 'fbPendingGate' : 'fbAssignedGate'}">${clean(p || 'No gate available')}</strong><small>${p ? `${dot(p)} Your group fits · ${plan.used[p]} of ${board[p].limit} slots assigned` : 'All candidate pairs checked'}</small></div>
      <span class="fbArrow" aria-hidden="true">→</span><div class="fbLeg"><span class="fbMicro">03 &nbsp; AFTER EXITING</span><strong id="${fb.pending ? 'fbPendingDestination' : 'fbDestination'}">${clean(dest ? friendly(dest) : 'Await drill staff')}</strong><small>${dest ? `${dot(dest)} Your group fits · ${plan.used[dest]} of ${board[dest].limit} slots assigned` : 'No destination assigned'}</small></div></div>
      <div class="fbImpact ${routeChanged() ? 'moved' : ''}">${impact()}</div>`
  }
  function card(which, svg, big = false) {
    const indoor = which === 'stadium'
    return `<div class="fbMap ${indoor ? 'inside' : 'out'}"><div class="fbMapTitle"><strong>${indoor ? 'Inside Beaver Stadium' : 'After the gate'}</strong>${!big ? button('zoom' + which, icon('focus', 15), 'fbMini') : ''}</div>
      <div class="fbMapArt">${svg}</div><div class="fbCaption">${indoor ? 'Schematic line · <a href="' + clean(links.guide) + '" target="_blank" rel="noopener">Penn State Athletics chart ↗</a>' : 'Dotted ends are unmapped · <a href="' + clean(links.osm) + '" target="_blank" rel="noopener">© OpenStreetMap contributors</a>'}</div></div>`
  }
  function messageDesk() {
    if (fb.pending)
      return `<div class="fbDispatch"><div class="fbMicro fbCrimson">LIVE MODEL REVIEW</div>
      <h2>Checking this report</h2><div class="fbQuote"><small>${clean(fb.pending.name)}</small><p>“${clean(fb.pending.body)}”</p></div>
      <p class="fbDeskNote">The maps still show the last completed assignments. They update when the evidence has been checked.</p></div>`
    const step = fb.step,
      b = fb.bulletins[step],
      site = current().destination
    const doc = b ? b.body.replace('{site}', site || 'Receiving site') : ''
    const sender = step === 2 && site ? site + ' reception desk' : b?.name
    return `<div class="fbDispatch"><div class="fbDispatchHead"><span class="fbMicro">${step < 4 ? 'NEXT MESSAGE · UNSENT' : 'SIMULATED RADIO'}</span><span>${step < 4 ? 'Draft ' + (step + 1) + ' of 4' : '4 of 4 sent'}</span></div>
      <h2>${b ? titles[step] : 'Walkthrough complete'}</h2>
      ${
        b
          ? `<div class="fbQuote"><small>${clean(sender)} &nbsp;·&nbsp; ${clean(fb.nextTime)}</small><p>“${clean(doc)}”</p></div>
      ${step === 2 && !site ? '<p>Choose a section with an assigned destination or write your own update.</p>' : button('next', 'Send to agents ' + icon('arrow', 18), 'fbSend')}`
          : '<p>Reopen another gate, limit a receiving site, or try a different section.</p>'
      }
      ${button('write', icon('plus', 16) + 'Write your own message', 'fbWrite')}
      <span class="fbDeskNote">Qwen reads the message and checks its evidence. The allocator then checks room at both ends.</span></div>`
  }
  function why() {
    const r = current()
    return r.attempts
      .map(
        (a) =>
          `<div class="fbCheck"><b>${a.issues.length ? '×' : '✓'} &nbsp;${clean(a.gate)} → ${clean(friendly(a.destination))}</b><small>${a.issues.length ? a.issues.map((v) => clean(v.place) + ' · ' + clean(v.reason)).join(' / ') : 'Both had a free group slot when this group was assigned.'}</small></div>`,
      )
      .join('')
  }
  function trace() {
    if (!lastMsg)
      return '<p>The opening roster is a simulator input. Send a message to make the first model calls.</p>'
    return `<div class="fbWho"><b>${fb.mode === 'replay' ? 'Saved model review' : 'Latest live review'}</b><span>${fb.calls.length} calls · ${fb.seconds.toFixed(1)} s</span></div><p><b>${clean(lastMsg.name)}</b> · ${clean(lastMsg.time)} · ${clean(lastMsg.authority)}</p>
      <blockquote>“${clean(lastMsg.text)}”</blockquote>
      ${Object.entries(fb.agents)
        .map(
          ([role, x]) =>
            `<div class="fbCheck"><b>${role} · ${role === 'RAVEN' ? 'Extract status' : 'Review evidence'}</b><p>${clean(x.note)}</p>${x.changes.map((c) => `<small>${clean(c.place)} · ${clean(c.state)}${c.limit != null ? ' · ' + c.limit + ' group slots' : ''} &nbsp; “${clean(c.quote)}”</small>`).join('')}</div>`,
        )
        .join('')}
      ${lastMsg.decisions.map((x) => `<p><b>${clean(x.place)}</b> · ${clean(x.decision)}</p>`).join('')}
      ${button('export', 'Download this review', 'fbBtn')}
      <details class="fbReveal"><summary>Actual API requests and replies</summary><p>${clean(fb.model)}<br>${clean(fb.endpoint)}</p>
      ${fb.calls.map((c, i) => `<details><summary>Call ${i + 1} · ${clean(c.role)} · ${c.seconds?.toFixed(1)} s</summary><pre>${clean(JSON.stringify({ request: c.request, response_id: c.response_id, raw_response: c.raw, error: c.error }, null, 2))}</pre></details>`).join('')}</details>`
  }
  function capacity(focus) {
    return `<p>One group per section. A route claims one slot at its gate and one at its destination for the same round. Gates D and E share the Ag Arena intake. The counts below are invented for this exercise.</p>
      <table class="fbTable"><thead><tr><th>Location</th><th>Status</th><th>Assigned</th><th>Free slots</th></tr></thead><tbody>${places.map((p) => `<tr class="${p === focus ? 'marked' : ''}"><td>${clean(friendly(p))}</td><td>${dot(p)} ${clean(caps(board[p].state))}</td><td>${plan.used[p]} / ${board[p].limit}</td><td>${left(p)}</td></tr>`).join('')}</tbody></table>
      ${focus ? `<p><b>${clean(focus)}</b> · ${clean(board[focus].source)} ${board[focus].quote ? ' · “' + clean(board[focus].quote) + '”' : ''}</p>` : ''}
      <p>Groups keep their preferred pair when possible. Displaced groups try the exercise’s alternate pairs in a fixed order. Section labels break ties. A group with no eligible pair is held.</p>`
  }
  function history() {
    const entries = [...fb.history].reverse()
    return entries.length
      ? entries
          .map(
            (m) =>
              `<div class="fbCheck"><b>${clean(m.time)} &nbsp; ${clean(m.name)}</b><p>${clean(m.text)}</p><small>${num(m.changes, 'section assignment')} changed</small></div>`,
          )
          .join('')
      : '<p>No messages yet. All groups are using their opening assignments.</p>'
  }
  function assessment() {
    let rows = ['team', 'single', 'vote']
      .map((k) => [k, fb.scores.filter((x) => x.method === k)])
      .filter((x) => x[1].length)
    if (!rows.length) return '<p>No football benchmark has been recorded in this copy.</p>'
    return `<p>Each method receives the same seven messages and the same starting board for each trial. Exact requires every location’s status and numerical limit to match the withheld key. Routes compares all section assignments.</p>
      <table class="fbTable"><thead><tr><th>Method</th><th>Exact</th><th>Routes</th><th>Calls</th><th>Time</th></tr></thead><tbody>${rows.map(([k, x]) => `<tr><td>${{ team: 'Two agents', single: 'Single Qwen', vote: 'Counting rules' }[k]}</td><td>${x.filter((r) => r.exact).length}/${x.length}</td><td>${x.filter((r) => r.routes).length}/${x.length}</td><td>${x.reduce((v, r) => v + r.calls, 0)}</td><td>${x.reduce((v, r) => v + r.seconds, 0).toFixed(1)} s</td></tr>`).join('')}</tbody></table><p>Cases with unresolved outcomes · ${rows.map(([k, rs]) => ({ team: 'two agents', single: 'single Qwen', vote: 'counting rules' })[k] + ' ' + rs.filter((r) => r.unknown > 0).length + ' with an unconfirmed location and ' + rs.filter((r) => r.held > 0).length + ' with a held group').join(' / ')}. A route can be correct even when a model misreads a status.</p>`
  }
  function modal(key) {
    dialog = key
    const ctx = key.startsWith('gate:') ? key.slice(5) : null
    const titlesBy = {
      write: 'Write a drill message',
      evidence: 'What did the agents read?',
      capacity: 'Capacity this round',
      sources: 'Where the map comes from',
      archive: 'Reopen a saved drill',
      results: 'Football case study',
      history: 'Radio log',
      why: 'Why this route?',
      zoomstadium: 'Inside Beaver Stadium',
      zoomcampus: 'After the gate',
    }
    let body = ''
    if (key === 'write')
      body = `<form id="fbForm"><label>Source name<input required maxlength="70" name="name" value="Exercise control desk"></label><div class="fbFormRow"><label>Source type<select name="authority"><option>Exercise staff</option><option>Spectator</option></select></label><label>Message time<input required type="time" min="14:00" max="23:59" name="at" value="${clean(fb.nextTime)}"></label></div>
      <label>Message<textarea required name="body" maxlength="900" placeholder="Gate E can accept a total of 2 section groups this round."></textarea></label><p>Use a named gate or receiving site. Spectator reports stay in the log. Older messages cannot overwrite newer staff reports.</p><button class="fbSend" type="submit">Send to agents ${icon('arrow', 16)}</button></form>`
    else if (key === 'evidence') body = trace()
    else if (key === 'capacity' || ctx) body = capacity(ctx)
    else if (key === 'history') body = history()
    else if (key === 'why') body = `<p>Checks for Section ${clean(seat)}, in order.</p>${why()}`
    else if (key === 'results') body = assessment()
    else if (key.startsWith('zoom'))
      body = card(key.slice(4), maps(seat)[key === 'zoomstadium' ? 0 : 1], true)
    else if (key === 'archive')
      body = `<p>Restores a recorded run with its exact messages and responses. Opening it makes zero new model calls. The next message runs live.</p><h3>Recorded guided walkthrough</h3>${fb.examples.map((i) => button('replay' + i, i + ' · ' + titles[i - 1], 'fbRecord')).join('') || '<p>No recorded walkthrough in this copy.</p>'}<h3>Recent live sessions on this computer</h3>${fb.saved.map((p, i) => button('saved' + i, clean(p.name), 'fbRecord')).join('') || '<p>No live sessions saved yet.</p>'}`
    else if (key === 'sources')
      body = `<p>The section labels and colors come from the <a href="${clean(links.guide)}" target="_blank" rel="noopener">Penn State Athletics stadium guide</a>. <a href="${clean(links.map)}" target="_blank" rel="noopener">See the original chart</a>. The outside map uses a bundled <a href="${clean(links.osm)}" target="_blank" rel="noopener">OpenStreetMap</a> extract. Dots bridge unmapped gaps.</p><p>All capacities, messages and alternate assignments are fictional. The exercise gives every area an outside route, including gray and pink areas where the published chart gives indoor instructions. Indoor lines are schematic. No live stadium feed is connected.</p>`
    last = root.getRootNode().activeElement || null
    const layer = root.querySelector('.fbShade')
    layer.hidden = false
    layer.innerHTML = `<div class="fbDialog ${key.startsWith('zoom') ? 'wide' : ''}" role="dialog" aria-modal="true" aria-label="${clean(ctx || titlesBy[key])}"><div class="fbTitle"><h2>${clean(ctx || titlesBy[key])}</h2>${button('close', 'Close ×', 'fbMini')}</div>${body}</div>`
    ;(layer.querySelector('textarea') || layer.querySelector('button')).focus({
      preventScroll: true,
    })
  }
  function close() {
    dialog = ''
    const layer = root.querySelector('.fbShade')
    layer.hidden = true
    layer.innerHTML = ''
    last?.focus?.({ preventScroll: true })
  }
  function draw() {
    const [a, b] = maps(seat),
      ready = Object.values(fb.pairs).length,
      open = Object.keys(fb.pairs).filter((p) => board[p].state === 'open').length
    root.innerHTML = `<div class="fbShell"><div class="fbTop"><div class="brand">${logo}<div>CTHULHU<small>FIELD OPERATIONS</small></div></div><span class="fbMode">Classroom drill</span><div class="spacer"></div>${button('sources', 'Map sources', 'fbTopLink') || ''}${button('reset', '↻ Restart', 'fbBtn')}</div>
      <div class="fbBody"><div class="fbLead"><div><div class="fbMicro fbCrimson">GAME DAY &nbsp; / &nbsp; FOOTBALL</div><h1>Beaver Stadium gate drill</h1><p>Follow a section from its seat to a receiving site. Send a radio message to test the route.</p></div><div class="fbCounts"><b>${plan.assigned} / ${total}</b><small>groups routed</small><b>${open} / ${ready}</b><small>gates open</small></div></div>
      ${routeStrip()}<div class="fbGrid"><div class="fbMapsSide"><div class="fbMaps">${card('stadium', a)}${card('campus', b)}</div><div class="fbMapKey"><span><i></i>Assigned route</span>${routeChanged() ? '<span><i class="old"></i>Previous route</span>' : ''}<button data-fb="why">Why this route? ↗</button></div></div>
      <div class="fbPanel">${messageDesk()}${lastMsg ? `<div class="fbResult"><span class="fbMicro">${fb.mode === 'replay' ? 'SAVED REVIEW' : 'LIVE REVIEW COMPLETE'}</span><p>${clean(lastMsg.name)} · ${fb.calls.length} calls · ${fb.seconds.toFixed(1)} s</p>${button('evidence', 'Read agent evidence ↗', 'fbText')}</div>` : ''}</div></div>
      ${fb.error ? `<div class="fbError" role="alert"><b>The update was not applied.</b> ${clean(fb.error)}<p>The last completed board is still shown. If the model is offline, run Present.cmd and retry.</p>${fb.failed ? button('retry', 'Retry message', 'fbBtn') : ''}</div>` : ''}<div class="fbWait" role="status" hidden></div>
      <div class="fbTray">${[
        ['capacity', 'Capacity board'],
        ['history', 'Radio log'],
        ['archive', 'Saved runs'],
        ['results', 'Experiment results'],
      ]
        .map(([id, label]) => button(id, label + ' ↗', 'fbTrayBtn'))
        .join('')}</div>
      <div class="fbSafety"><b>Exercise only.</b> One simulated group per mapped area. For a real incident, follow stadium staff, posted signs and PA instructions.</div></div><div class="fbShade" hidden></div></div>`
  }
  function pick(s) {
    seat = s
    dialog = ''
    draw()
    root.querySelector('#fbSeat').focus({ preventScroll: true })
  }
  root.onchange = (e) => {
    if (!busy && e.target.id === 'fbSeat') pick(e.target.value)
  }
  root.onsubmit = (e) => {
    if (e.target.id !== 'fbForm') return
    e.preventDefault()
    const args = Object.fromEntries(new FormData(e.target))
    close()
    submit('fbWrite', args)
  }
  root.onclick = (e) => {
    if (busy) return
    if (e.target.classList.contains('fbShade')) return close()
    const el = e.target.closest('[data-fb],[data-act]')
    if (!el) return
    const k = el.dataset.fb || el.dataset.act
    if (/^seat\d+$/.test(k)) return pick(keys[+k.slice(4)])
    if (/^place\d+$/.test(k)) return modal('gate:' + Object.keys(fb.pairs)[+k.slice(5)])
    if (k === 'export' && fb.runId) {
      const record = {
        id: fb.runId,
        model: fb.model,
        endpoint: fb.endpoint,
        messages: fb.history,
        agent_review: fb.agents,
        calls: fb.calls,
        board: fb.board,
        plan: fb.plan,
      }
      const url = URL.createObjectURL(
        new Blob([JSON.stringify(record, null, 2)], { type: 'application/json' }),
      )
      const a = document.createElement('a')
      a.href = url
      a.download = 'football-review-' + fb.runId + '.json'
      a.click()
      setTimeout(() => URL.revokeObjectURL(url), 10000)
      return
    }
    if (k === 'reset') return submit('fbReset')
    if (k === 'next') return submit('fbNext')
    if (k === 'retry') return submit('fbRetry')
    if (k === 'close') return close()
    if (k.startsWith('replay')) {
      close()
      return submit('fbReplay', { step: +k.slice(6) })
    }
    if (k.startsWith('saved')) {
      close()
      return submit('fbRestore', { id: fb.saved[+k.slice(5)].id })
    }
    modal(k)
  }
  root.onkeydown = (e) => {
    if (e.key === 'Escape' && dialog) close()
    if (['Enter', ' '].includes(e.key) && e.target.matches('g[data-act]')) {
      e.preventDefault()
      e.target.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    }
    if (e.key === 'Tab' && dialog) {
      const els = [
        ...root.querySelectorAll(
          '.fbDialog button,.fbDialog input,.fbDialog select,.fbDialog textarea,.fbDialog summary,.fbDialog a',
        ),
      ].filter((x) => x.getClientRects().length)
      const a = els[0],
        b = els.at(-1)
      if (e.shiftKey && e.target === a) {
        e.preventDefault()
        b?.focus()
      } else if (!e.shiftKey && e.target === b) {
        e.preventDefault()
        a?.focus()
      }
    }
  }
  draw()
  if (fb.pending) {
    busy = true
    root.setAttribute('aria-busy', 'true')
    root.querySelectorAll('button,select').forEach((el) => {
      el.disabled = true
    })
    root.querySelectorAll('g[data-act]').forEach((el) => el.setAttribute('tabindex', '-1'))
  } else root.removeAttribute('aria-busy')
}
