export default function ({ parentElement, data: d, setTriggerValue }) {
  const root = parentElement.querySelector('#ops')
  const esc = (x) =>
    String(x ?? '')
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;')
  const glyphs = {
    RAVEN: 'M3 18 8 8 14 4l5 1 3 4-5-1-3 8-11 5 6-6M8 8l5 2-4 5m6-9h1',
    SPECTER: 'M2 12Q12 -2 22 12 12 26 2 12Zm6 0a4 4 0 1 0 8 0 4 4 0 1 0-8 0M12 10v4',
    OMEN: 'M5 3h14M5 21h14M7 3v4l5 5-5 5v4M17 3v4l-5 5 5 5v4M9 6h6m-7 13 4-3 4 3',
    LABYRINTH: 'M4 16V4h16v16H4m4-4V8h8v8h-4v-4',
    CTHULHU:
      'M8 21q-6-4-3-10Q3 3 12 2q9 1 7 9 3 6-3 10M6 10l4 2m8-2-4 2m-5 3q-3 5 2 7m4-7q3 5-2 7M12 14v5',
    reset: 'M3 11a9 9 0 1 1 2 7M3 4v7h7',
    walk: 'M13 3a1.5 1.5 0 1 0 3 0 1.5 1.5 0 1 0-3 0M6 12l2-4 5-1 3 5 4 1M13 7l-2 7 5 3 1 5M11 14l-3 5-4 2',
    map: 'M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16m6-14v16',
    file: 'M5 2h9l5 5v15H5ZM14 2v6h5M9 12h6m-6 4h5',
    pin: 'M19 10q0 5-7 12Q5 15 5 10a7 7 0 1 1 14 0ZM10 10a2 2 0 1 0 4 0 2 2 0 1 0-4 0',
    focus: 'M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6M9 12a3 3 0 1 0 6 0 3 3 0 1 0-6 0',
    rain: 'M6 14a5 5 0 1 1 1-10q8-4 10 3a4 4 0 1 1 1 7H6M8 17l-2 4m7-4-2 4m7-4-2 4',
    block: 'M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0M6 6l12 12',
    arrow: 'M4 12h16m-6-6 6 6-6 6',
    close: 'M6 6l12 12M18 6 6 18',
    data: 'M4 20V9m8 11V4m8 16V12',
    next: 'M8 5l7 7-7 7',
    down: 'M6 9l6 6 6-6',
    plus: 'M4 12h16M12 4v16',
    minus: 'M4 12h16',
    clock: 'M12 7v5l4 2M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0',
    bolt: 'M14 2 4 14h7l-1 8 10-13h-7z',
  }
  const icon = (id, size = 18) =>
    `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${glyphs[id]}"/></svg>`
  const logo = `<svg viewBox="0 0 56 56" width="45" height="45" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M28 4C14 4 9 13 13 24l5 8m10-28c14 0 19 9 15 20l-5 8M14 20 4 13q1 13 9 17m29-10 10-7q-1 13-9 17M19 31C3 24 0 49 13 44c6-2 1-9-2-5m26-8c16-7 19 18 6 13-6-2-1-9 2-5M22 31c-10 7 4 14-5 20m17-20c10 7-4 14 5 20M26 30q-4 6 2 18 6-12 2-18"/>
    <path fill="currentColor" stroke="none" d="M15 20q0 8 10 7Zm26 0q0 8-10 7Z"/></svg>`
  const { football: fb, sections, links, gates, halls, landmarks } = d
  const states = Object.fromEntries(Object.entries(fb.board).map(([place, row]) => [place, row.state]))
  const inDrill = true
  const compare = null, outside = false, leftAt = null
  const aqua = '#55eed3'
  let section = fb.section
  const palette = {
    orange: '#ff8952',
    yellow: '#ffda60',
    green: '#51dfa0',
    blue: '#629dff',
    purple: '#ca94ff',
    gray: '#bbc7d8',
    pink: '#fd6aad',
  }
  const sectionKeys = Object.keys(sections).sort((a, b) =>
    a.localeCompare(b, undefined, { numeric: true }),
  )
  const color = (s) => palette[sections[s].color]
  const bname = (p) =>
    p === 'Multi-Sport' ? 'Multi-Sport Indoor Facility' : p === 'IM Building' ? 'IM Building' : p
  const state = (p) =>
    ({ open: 'Open', closed: 'Closed', full: 'Full', unknown: 'Unconfirmed' })[states[p]] ||
    'Unconfirmed'
  const gatemap = { A: 'orange', B: 'yellow', C: 'green', D: 'blue', E: 'blue', F: 'purple' }
  function route(seat) {
    const { gate, destination } = fb.plan.sections[seat]
    const gates = gate ? [gate] : []
    return { color: sections[seat].color, listed: gates, gates, buildings: destination ? [destination] : [], available: !!gate }
  }

  function assignmentLabel(seat) {
    const { gate, destination } = fb.plan.sections[seat]
    return gate ? gate + ' to ' + destination : 'No available route'
  }

  function journey() {
    const { gate, destination } = fb.plan.sections[section]
    const oldGate = fb.previousPlan?.[section]?.gate
    return { t: route(section), gate, dest: destination, path: d.paths[gate],
      former: oldGate && oldGate !== gate ? oldGate : null }
  }

  function chevron(points, where, scale) {
    const lengths = points
      .slice(1)
      .map(([x, y], i) => Math.hypot(x - points[i][0], y - points[i][1]))
    let rest = lengths.reduce((a, b) => a + b, 0) * where
    for (let i = 0; i < lengths.length; i++) {
      const l = lengths[i]
      if (l > 0 && rest <= l) {
        const [x, y] = points[i],
          dx = points[i + 1][0] - x,
          dy = points[i + 1][1] - y
        return `<path transform="translate(${x + (dx * rest) / l} ${y + (dy * rest) / l}) rotate(${(Math.atan2(dy, dx) * 180) / Math.PI}) scale(${scale})" d="M-7 -7L2 0L-7 7" fill="none" stroke="#f4fffe" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>`
      }
      rest -= l
    }
    return ''
  }
  function ink(points, old = false, scale = 2) {
    const line = pat(points)
    return `<path class="routeEdge" d="${line}"/><path class="routeCore" d="${line}"/>${old ? '' : `<path class="pulse" d="${line}"/>${chevron(points, 0.62, scale)}`}`
  }
  function indoorLines(half) {
    const { gate, t, former } = journey()
    if (outside || ((!gate || !t.available) && !former)) return ''
    const connector = (
      s,
      g,
      old,
    ) => `<g class="trace ${old ? 'former' : 'current'}" data-leg="indoor" data-gate="${g}" data-section="${esc(s)}">
      <title>${old ? 'Previous preview' : 'Illustration'} · ${esc(s)} → ${g}</title>${ink(footballSchematic(sections[s], g), old, half ? 1.65 : 2.2)}</g>`
    return (
      (former ? connector(section, former, true) : '') +
      (gate ? connector(section, gate, false) : '')
    )
  }
  function outdoorLines(half) {
    const { path, gate, former } = journey()
    if (!path && !(fb && former)) return ''
    function trace(g, entry, old) {
      const { points, rim, destination } = entry
      const gap = (a, b) =>
        `<path class="gapEdge" d="${pat([a, b])}"/><path class="gap" d="${pat([a, b])}"/>`
      return `<g class="trace ${old ? 'former' : 'current'}" data-leg="campus" data-gate="${g}" data-destination="${destination}">
        <title>${g} → ${destination}. Dots show unmapped links.</title>
        ${gap(landmarks[g].xy, points[0])}${gap(points.at(-1), rim)}
        ${ink(points, old, half ? 1.2 : 1.65)}
        <circle cx="${rim[0]}" cy="${rim[1]}" r="6" fill="${old ? '#ff677c' : aqua}" stroke="#07131c" stroke-width="2"/>
      </g>`
    }
    return (
      (former && (fb || d.paths[former]?.destination === path.destination)
        ? trace(former, d.paths[former], true)
        : '') + (path ? trace(gate, path, false) : '')
    )
  }
  function stadium(half = false, blind = false) {
    const { gate: shown } = journey()
    const seq = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join('')
    const active = [section, compare].filter(Boolean)
    let front = ''
    const zones = Object.entries(sections)
      .sort(([u], [v]) => Number(active.includes(u)) - Number(active.includes(v)))
      .map(([id, z]) => {
        const { code: k, x, y, color: c, polygon } = z,
          on = active.includes(id),
          tint = palette[c],
          linked = active.some((n) => sections[n].color === c)
        const small = id.includes('green') && k.startsWith('N'),
          west = k.startsWith('W2'),
          rot = west ? (x < 1400 ? -78 : x < 1640 ? -90 : -102) : 0
        const size =
          k === 'Press box'
            ? 18
            : k === 'Suites'
              ? 24
              : small
                ? 14
                : west
                  ? 15.3
                  : k.length === 3
                    ? 20
                    : 24
        const item = `<g class="seat ${on ? 'chosen' : ''}" data-act="seat${sectionKeys.indexOf(id)}" role="button" tabindex="0" aria-label="Section ${id}"><title>${id}${blind ? '' : ' · ' + assignmentLabel(id)}</title>
        <polygon points="${polygon.map((v) => v.join(',')).join(' ')}" fill="${on ? '#fff' : tint}" fill-opacity="${on ? 1 : linked ? 0.53 : 0.21}" stroke="${on ? '#fff' : tint}" stroke-width="${on ? 5 : 1.6}" stroke-opacity="${on ? 1 : 0.73}" stroke-linejoin="round"/>
        <text transform="translate(${x} ${y}) rotate(${rot})" font-size="${size}" fill="${on ? '#141a26' : linked ? 'white' : tint}" font-weight="${on ? 850 : 680}" dy=".35em">${k.toUpperCase()}</text></g>`
        if (on) {
          front += item
          return ''
        }
        return item
      })
      .join('')
    const pitch = `<g transform="translate(1306 1107)">
      <rect width="427" height="196" fill="#0e2c2b" rx="4" stroke="#496961" stroke-width="3"/>
      ${seq(10, (i) => `<rect x="${34 + i * 35.9}" y="1" width="35.9" height="194" fill="${i % 2 ? '#153a34' : '#193f38'}"/>`)}
      ${seq(11, (i) => `<path d="M${34 + i * 35.9} 1v194" stroke="#8bb6a5" stroke-width="1.3" opacity=".7"/>${i == 0 || i == 10 ? '' : [29, 178].map((y) => `<text x="${34 + i * 35.9}" y="${y}" font-size="12" font-weight="700" fill="#94b7ae">${(5 - Math.abs(i - 5)) * 10}</text>`).join('')}`)}
      ${seq(99, (i) => `<path d="M${37.59 + i * 3.59} 64v4m0 60v4" stroke="#aac7bd" opacity=".7"/>`)}
      <g fill="#becdd7" font-weight="800" font-size="18" letter-spacing="2"><text transform="translate(23 98)rotate(-90)">PENN STATE</text><text transform="translate(403 98)rotate(90)">PENN STATE</text></g>
      <ellipse cx="213" cy="98" rx="53" ry="27" stroke="#88a7ba" stroke-width="2" fill="#11263a"/><text x="213" y="108" font-family="Georgia" font-size="31" fill="#fff" font-weight="bold">PSU</text></g>`
    const exits = [
      ['A', 2171, 789, 'Holuba Hall'],
      ['B', 2004, 1626, 'Bryce Jordan Center'],
      ['C', 1024, 1626, 'IM Bldg + Commons'],
      ['D', 762, 1203, 'Ag Arena'],
      ['E', 979, 795, 'Ag Arena'],
      ['F', 1528, 604, 'Multi-Sport'],
    ]
    const signs = exits
      .map(([letter, x, y, name], i) => {
        const c = gatemap[letter],
          p = 'Gate ' + letter,
          shut = !blind && inDrill && ['closed', 'full', 'unknown'].includes(states[p]),
          tint = shut ? '#ff6e81' : palette[c],
          on = !blind && active.some((s) => route(s, outside).gates.includes(p)),
          w = letter === 'C' || letter === 'B' ? 315 : 250
        const status = fb
          ? state(p)
          : blind
            ? 'Section ' + section
            : inDrill
              ? shut
                ? '× Closed'
                : state(p)
              : name
        const hot = shown === p && on,
          paint = hot ? aqua : tint
        return `<g transform="translate(${x} ${y})" data-act="place${i}" class="sign" role="button" tabindex="0" aria-label="${p}, ${status}">
        <rect x="${-w / 2}" y="-53" width="${w}" height="106" rx="14" fill="${hot ? paint : shut ? '#411927' : '#121b27'}" stroke="${hot ? 'white' : paint}" stroke-width="${on ? 4 : 2.3}"/>
        <text y="-5" font-weight="800" font-size="32" fill="${hot ? '#0c1120' : paint}">${p}</text>
        <text y="30" font-weight="600" font-size="24" fill="${hot ? '#151a2c' : shut ? '#ff97a3' : '#e2e8f1'}">${status}</text></g>`
      })
      .join('')
    return `<svg class="scene" viewBox="${'575 508 1842 1220'}" aria-label="Interactive sections digitized from Penn State’s evacuation map" xmlns="http://www.w3.org/2000/svg">
      <g fill="#718298" font-size="18" font-weight="600" letter-spacing="4"><text x="1840" y="612">PORTER ROAD</text><text x="1510" y="1669">UNIVERSITY DRIVE</text><text transform="translate(2350 1205) rotate(90)">CURTIN ROAD</text><text transform="translate(744 987) rotate(-90)">PARK AVENUE</text></g>
      <g opacity="${half ? 0 : 1}" transform="translate(740 701)" stroke="#9eb0c5" stroke-width="3"><path d="M20 20l-32-44 3 23 8-9 12-1z" fill="#9eb0c5"/><text x="-25" y="-38" stroke="none" fill="#9eb0c5" font-weight="700" font-size="24">N</text></g>
      ${pitch}${zones}${blind ? '' : indoorLines(half)}${front}${signs}</svg>`
  }
  const pat = (vs) => 'M' + vs.map((xy) => xy.join(' ')).join('L')
  let base = ''
  function campus(half = false) {
    const { t, gate, dest, path } = journey()
    const pick = [section, half ? null : compare].filter(Boolean),
      useful = pick.flatMap((s) => [...route(s).buildings, ...route(s).listed])
    if (fb && journey().former) useful.push(journey().former, d.paths[journey().former].destination)
    const lo = useful.includes('Ag Arena'),
      hi = useful.some((x) => halls.includes(x) && x !== 'Ag Arena')
    let top = lo ? -224 : 60,
      height = lo && hi ? 1370 : lo ? 746 : 1100,
      width = height * (half ? 1 : 1.55),
      left = (t.color === 'green' ? 1060 : 1180) - width / 2
    if (fb) {
      const gs = [gate, journey().former].filter(Boolean)
      const pts = gs.flatMap((g) => [
        landmarks[g].xy,
        ...d.paths[g].points,
        d.paths[g].rim,
        landmarks[d.paths[g].destination].xy,
      ])
      if (pts.length) {
        const xs = pts.map((p) => p[0]),
          ys = pts.map((p) => p[1])
        const x1 = Math.min(...xs) - 130,
          x2 = Math.max(...xs) + 130,
          y1 = Math.min(...ys) - 160,
          y2 = Math.max(...ys) + 180
        height = Math.max(510, y2 - y1, (x2 - x1) / 1.2)
        width = height * 1.2
        left = (x1 + x2 - width) / 2
        top = (y1 + y2 - height) / 2
      }
    }
    if (!base) {
      base = ['green', 'wood', 'parking', 'water', 'buildings', 'roads', 'main', 'paths']
        .map((k, i) => {
          const fill = ['#162b2b', '#182e2a', '#182332', '#233c50', '#243346'][i]
          const color = [
            '#1d3838',
            '#203d34',
            '#23344a',
            '#314e63',
            '#394e61',
            '#303d4d',
            '#485769',
            '#354356',
          ][i]
          const line = [1, 1, 1, 1, 1.5, 4, 8, 1.6][i]
          return `<path fill="${fill || 'none'}" stroke="${color}" stroke-width="${line}" d="${d.layers[k].map((vs) => pat(vs) + (i < 5 ? 'Z' : '')).join('')}"/>`
        })
        .join('')
    }
    let highlights = '',
      labelsHTML = ''
    const pin = (name, c, x, y, dx, dy, focus, txt) => {
      const sz = height / (half ? 35 : 43),
        tx = x + dx,
        ty = y + dy
      const w = Math.max(106, txt.length * sz * 0.565 + 25)
      const at = Math.min(left + width - w / 2 - 10, Math.max(left + w / 2 + 10, tx))
      return `<g transform="translate(${at} ${ty})">
        <path d="M${x - at} ${-dy}L0 0" stroke="${c}" stroke-width="2" fill="none"/>
        <circle cx="${x - at}" cy="${-dy}" r="8" fill="${c}" stroke="#111b2b" stroke-width="3"/>
        <rect x="${-w / 2}" y="${-sz * 0.92}" width="${w}" height="${sz * 1.84}" rx="8" fill="${focus ? c : '#111b2b'}" stroke="${c}" stroke-width="1.8"/>
        <text font-size="${sz}" y="${sz * 0.34}" font-weight="660" fill="${focus ? '#0b121f' : '#e3edfa'}">${esc(txt)}</text></g>`
    }
    for (const [name, m] of Object.entries(landmarks)) {
      const [x, y] = m.xy,
        fan = pick.find((s) => route(s).listed.includes(name) || route(s).buildings.includes(name))
      const retired =
        fb && journey().former && d.paths[journey().former]?.destination === name && name !== dest
      const focused = !!fan || !!retired,
        chosen = (name === gate && (t.available || outside)) || name === dest
      const c = chosen
        ? aqua
        : retired
          ? '#ff879c'
          : inDrill && states[name] === 'closed'
            ? '#ff7488'
            : fan
              ? color(fan)
              : '#7a94b3'
      if (m.polygon)
        highlights += `<path d="${pat(m.polygon)}Z" fill="${c}" fill-opacity="${focused ? 0.33 : 0.1}" stroke="${c}" stroke-width="${focused ? 4 : 2}"/>`
      if (name === 'Beaver Stadium') {
        labelsHTML += `<text x="1175" y="332" fill="#eff4fa" font-size="${half ? 25 : 22}" font-weight="650" stroke="#0f1726" paint-order="stroke" stroke-width="5">Beaver Stadium</text>`
      } else if (gates.includes(name)) {
        if (!focused || (outside && name !== leftAt)) continue
        const [dx, dy] = [
          [165, -70],
          [-180, 56],
          [-145, -42],
          [-111, 37],
          [135, 37],
          [-140, -88],
        ][gates.indexOf(name)]
        labelsHTML += pin(
          name,
          c,
          x,
          y,
          dx,
          dy,
          chosen,
          (outside ? 'Outside ' : '') + name + (inDrill && !outside ? ' · ' + state(name) : ''),
        )
      } else {
        if (
          (half && !focused) ||
          (name === 'Ag Arena' && !lo) ||
          (!hi && lo && name !== 'Ag Arena')
        )
          continue
        const [dx, dy] = {
          'Ag Arena': [0, -81],
          'Bryce Jordan Center': [-135, 113],
          'Holuba Hall': [-170, 84],
          'IM Building': [-123, 99],
          'Multi-Sport': [92, 111],
        }[name]
        labelsHTML += pin(
          name,
          c,
          x,
          y,
          dx,
          dy,
          chosen,
          retired
            ? 'Earlier · ' + name
            : (half ? name : bname(name)) + (inDrill && focused ? ' · ' + state(name) : ''),
        )
      }
    }
    return `<svg class="scene" viewBox="${left} ${top} ${width} ${height}" aria-label="North-up campus map${path ? ' from ' + gate + ' to ' + esc(dest) : ''}">
      ${base}${highlights}${outdoorLines(half)}${labelsHTML}
      <g transform="translate(${left + 63} ${top + 72})"><text fill="#cdd9e9" font-weight="700" font-size="25" y="-15">N</text><path d="M0 0l-13 43 13-9 13 9Z" fill="#b4c7d8"/></g>
      <g class="scaleMark" transform="translate(${left + 54} ${top + height - 45})" fill="#c5d3df"><path d="M0-10v10h100v-10" stroke="#c5d3df" stroke-width="3" fill="none"/><text x="50" y="-18" font-size="21">100 m</text></g>
      </svg>`
  }
  return footballApp({
    root, fb, esc, icon, logo, keys: sectionKeys, sections, palette, links, setTriggerValue,
    maps: (seat) => {
      section = seat
      return [stadium(false), campus(true)]
    },
  })
}
