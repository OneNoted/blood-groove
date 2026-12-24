import { Frames } from "./frames.js"
import { Picture, decibels, noteOf } from "./picture.js"
import { Player } from "./player.js"
import { clock, readClock } from "./clock.js"
import { drawCover, drawSleeve } from "./sleeve.js"

const MOST_BYTES = 1_000_000_000
const MOST_COLUMNS = 3000
const SMALLEST_VIEW = 512
const EDGE_REACH = 10
const DRAG_START = 4
const QUIETEST_DB = -110
const PAUSE_SHAPE = "M5 4h5v16H5zM14 4h5v16h-5z"
const PLAY_SHAPE = "M6 3l15 9-15 9z"

const $ = (id) => document.getElementById(id)
const say = (id, text) => ($(id).textContent = text)
const count = (value) => value.toLocaleString("en-US")
const plural = (value, one, many) => `${count(value)} ${value === 1 ? one : many}`
const clamp = (value, least, most) => Math.min(most, Math.max(least, value))
const weigh = (bytes) => (bytes < 1e6 ? `${Math.max(1, Math.round(bytes / 1000))} KB` : `${(bytes / 1e6).toFixed(1)} MB`)
const signed = (value) => value.toFixed(1).replace("-", "−")
const wide = () => Math.min(MOST_COLUMNS, Math.round(timeline.clientWidth * Math.min(2, devicePixelRatio)))

const timeline = $("timeline")
const picture = new Picture($("picture"))
const frames = new Frames($("frames"))
const engine = WebAssembly.compileStreaming(fetch("viewer.wasm"))
const worker = helper()
const listeners = new Map()

function helper() {
  const made = new Worker("worker.js", { type: "module" })
  engine.then((module) => made.postMessage({ order: "start", module })).catch(() => refuse("The viewer could not be loaded. It needs a browser with WebAssembly."))
  return made
}

let recording = null
let opening = null
let view = null
let passage = null
let cursor = 0
let resting = 0
let tickets = 0
let turn = 0

const player = new Player({
  listen: (from, to, channels) =>
    new Promise((resolve) => {
      const ticket = ++tickets
      listeners.set(ticket, resolve)
      worker.postMessage({ order: "listen", from, to, channels, ticket })
    }),
  moved: (at) => moveTo(at),
  stopped() {
    showPlaying(false)
    moveTo(resting)
  },
})

const acrossOf = (sample) => ((sample - view.from) / (view.to - view.from)) * 100
const sampleAt = (x) => {
  const { left, width } = timeline.getBoundingClientRect()
  return Math.round(view.from + clamp((x - left) / width, 0, 1) * (view.to - view.from))
}

function moveTo(sample) {
  cursor = clamp(sample, 0, recording.total)
  const across = acrossOf(cursor)
  $("head").style.left = `${across}%`
  $("head").hidden = across < 0 || across > 100
  const time = clock(cursor, recording.rate)
  say("clock", time)
  timeline.setAttribute("aria-valuenow", (cursor / recording.rate).toFixed(3))
  timeline.setAttribute("aria-valuetext", time)
}

function showPlaying(isPlaying) {
  say("playWord", isPlaying ? "Stop" : "Play")
  $("playShape").setAttribute("d", isPlaying ? PAUSE_SHAPE : PLAY_SHAPE)
}

function halt() {
  player.stop()
  showPlaying(false)
}

async function play(from) {
  const end = passage?.to ?? recording.total
  const start = from ?? (cursor >= (passage?.from ?? 0) && cursor < end - 1 ? cursor : (passage?.from ?? 0))
  resting = start
  showPlaying(true)
  try {
    await player.play({ rate: recording.rate, channels: recording.channels, from: start, to: end })
  } catch {
    halt()
    say("story", "This browser cannot play a recording of this kind. The picture and the files you save are not affected.")
  }
}

function tellPassage() {
  if (!recording.isRead) return
  const length = clock((passage?.to ?? recording.total) - (passage?.from ?? 0), recording.rate)
  if (recording.kind !== "FLAC") {
    say("story", passage ? `A passage of ${length}. Saving it as FLAC loses nothing.` : "Drag across the picture to choose a passage, or save the whole recording as FLAC.")
  } else if (!passage) {
    say("story", recording.note ?? "Each bar under the picture is one FLAC frame. Drag across the picture to choose a passage.")
  } else {
    const { kept, coded } = frames.across(passage)
    const ends = coded ? `, and the ${coded === 1 ? "one frame" : "two frames"} it cuts through ${coded === 1 ? "is" : "are"} coded again without loss` : ""
    say("story", `A passage of ${length}. ${plural(kept, "frame is", "frames are")} copied as ${kept === 1 ? "it is" : "they are"}${ends}.`)
  }
}

function showZoom() {
  const isShown = passage?.from === view.from && passage?.to === view.to
  $("zoom").disabled = !recording.isRead || !passage || isShown || passage.to - passage.from < SMALLEST_VIEW
  $("whole").hidden = view.from === 0 && view.to === recording.total
}

function showPassage() {
  const mark = $("passage")
  mark.hidden = !passage
  if (passage) {
    const left = clamp(acrossOf(passage.from), -1, 101)
    mark.style.left = `${left}%`
    mark.style.width = `${clamp(acrossOf(passage.to), -1, 101) - left}%`
  }
  $("from").value = clock(passage?.from ?? 0, recording.rate)
  $("to").value = clock(passage?.to ?? recording.total, recording.rate)
  showZoom()
  frames.draw(view, passage)
  tellPassage()
}

function choose(from, to) {
  const start = clamp(Math.min(from, to), 0, recording.total)
  const end = clamp(Math.max(from, to), 0, recording.total)
  passage = end > start && !(start === 0 && end === recording.total) ? { from: start, to: end } : null
  showPassage()
}

function look(from, to) {
  view = { from, to }
  worker.postMessage({ order: "look", from, to, wide: wide() })
  showPassage()
  moveTo(cursor)
}

function label(text, share) {
  const mark = document.createElement("span")
  mark.textContent = text
  mark.style.bottom = `${share * 100}%`
  return mark
}

function showHertz() {
  const { top } = picture
  const step = [500, 1000, 2000, 5000, 10000, 20000].find((size) => top / size <= 6) ?? 50000
  const marks = picture.scale === "linear" ? Array.from({ length: Math.floor(top / step - 0.3) }, (_, i) => (i + 1) * step) : [100, 200, 500, 1000, 2000, 5000, 10000, 20000].filter((hertz) => hertz < top * 0.85)
  $("hertz").replaceChildren(...marks.map((hertz) => label(hertz < 1000 ? `${hertz} Hz` : `${hertz / 1000} kHz`, picture.shareOf(hertz))))
}

function setScale(scale) {
  for (const button of document.querySelectorAll("[data-scale]")) button.setAttribute("aria-pressed", String(button.dataset.scale === scale))
  picture.setScale(scale)
  if (picture.columns) showHertz()
}

function showAbout({ turn: from, ticket, about, size, cover, columns, rows }) {
  if (ticket !== opening?.ticket) return
  turn = from
  const { name } = opening
  recording = { ...opening, ...about, size, isRead: false }
  opening = null
  view = { from: 0, to: about.total }
  passage = null
  frames.clear()
  const tag = (wanted) => about.tags.find((field) => field.name.toUpperCase() === wanted)?.value.trim() ?? ""
  const title = tag("TITLE")
  say("name", (!recording.isExample && title) || name)
  const people = [tag("ARTIST"), tag("ALBUM")].filter(Boolean).join(", ")
  const speakers = ["", "mono", "stereo"][about.channels] ?? `${about.channels} channels`
  say("format", `${people ? `${people}. ` : ""}${about.kind}, ${about.rate / 1000} kHz, ${about.bits} bit, ${speakers}`)
  say("length", clock(about.total, about.rate))
  timeline.setAttribute("aria-valuemax", (about.total / about.rate).toFixed(3))
  $("frames").hidden = about.kind !== "FLAC"
  $("still").hidden = true
  $("probe").hidden = true
  drawSleeve($("sleeve"))
  if (cover) drawCover($("sleeve"), { bytes: cover, media: about.picture.media }).catch(() => drawSleeve($("sleeve")))
  picture.begin(columns, rows, about.rate)
  showHertz()
  moveTo(0)
  showPassage()
  say("story", "Reading every frame …")
  for (const id of ["factDigest", "factFrames", "factSize", "factTop", "factBits", "factLoudness", "factPeak"]) say(id, "…")
  say("factVendor", about.vendor.trim() || "not stored")
  showExample()
  setTools(true)
}

function showReport({ turn: from, report }) {
  if (from !== turn) return
  recording.isRead = true
  const isFlac = recording.kind === "FLAC"
  const digests = { true: "matches", false: "does not match", null: isFlac ? "not stored" : "WAV has none" }
  say("factDigest", report.fault ? "not reached" : digests[report.digest])
  say("factFrames", isFlac ? `${count(frames.count)}${report.fault ? " before the damage" : ", all intact"}` : "WAV has none")
  const plain = 44 + recording.total * recording.channels * Math.ceil(recording.bits / 8)
  say("factSize", isFlac ? `${Math.round((recording.size / plain) * 100)} % of the WAV` : weigh(recording.size))
  const top = picture.highestSound(QUIETEST_DB) / 1000
  say("factTop", top ? `${top.toFixed(1)} of ${(recording.rate / 2000).toFixed(1)} kHz` : "silence")
  say("factBits", `${report.used_bits} of ${recording.bits}`)
  say("factLoudness", report.loudness === null ? "not measured" : `${signed(report.loudness)} LUFS`)
  const peaks = report.levels.channels.map((channel) => channel.peak_db).filter((peak) => peak !== null)
  say("factPeak", peaks.length ? `${signed(Math.max(...peaks))} dBFS` : "silence")
  showPassage()
  if (report.fault) {
    const reached = clock(report.samples, recording.rate)
    say("story", `Damaged after ${reached}: ${report.fault}. The program can save the rest with groove salvage.`)
  }
}

function showSaved({ bytes, kept, coded }) {
  const { name, form } = saving
  const link = document.createElement("a")
  link.href = URL.createObjectURL(new Blob([bytes], { type: form === "flac" ? "audio/flac" : "audio/wav" }))
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000)
  const how = form === "flac" ? ` ${count(kept)} copied, ${count(coded)} coded.` : ""
  say("story", `Saved ${name}, ${weigh(bytes.length)}.${how && ` Frames:${how}`}`)
}

function setTools(isOn) {
  for (const id of ["play", "saveFlac", "saveWav", "from", "to"]) $(id).disabled = !isOn
  if (!isOn) $("zoom").disabled = true
}

function showExample() {
  const shown = opening ?? recording
  for (const button of document.querySelectorAll(".examples button")) button.setAttribute("aria-pressed", String(shown.isExample && button.dataset.name === shown.name))
}

function refuse(why) {
  say("story", why)
  $("story").classList.add("wrong")
}

const answers = {
  about: showAbout,
  shades({ turn: from, first, count: columns, shades }) {
    if (from === turn) picture.add(first, columns, shades)
  },
  frames({ turn: from, frames: pairs }) {
    if (from !== turn) return
    frames.add(pairs)
    frames.draw(view, passage)
  },
  looking({ turn: from, columns, rows }) {
    turn = from
    picture.begin(columns, rows, recording.rate)
  },
  report: showReport,
  heard({ ticket, sound }) {
    listeners.get(ticket)?.(sound)
    listeners.delete(ticket)
  },
  failed({ order, ticket, why }) {
    if (order !== "open" || ticket !== opening?.ticket) return
    refuse(`${opening.name} was not opened: ${why}`)
    opening = null
    if (!recording) return
    showExample()
    setTools(true)
    showZoom()
  },
}

worker.onmessage = ({ data }) => answers[data.kind](data)
worker.onerror = () => refuse("The viewer could not start. It needs a browser with module workers.")

function open(source, name, note, isExample = false) {
  halt()
  $("story").classList.remove("wrong")
  if (source.size > MOST_BYTES) return refuse(`${name} is larger than 1 GB. The program has no such limit.`)
  opening = { source, name, note, isExample, ticket: ++tickets }
  setTools(false)
  showExample()
  say("story", `Opening ${name} …`)
  worker.postMessage({ order: "open", source, wide: wide(), ticket: opening.ticket })
}

async function openExample({ example, name, prefer, note }) {
  if (prefer) setScale(prefer)
  try {
    const response = await fetch(example)
    if (!response.ok) throw new Error()
    open(await response.blob(), name, note, true)
  } catch {
    refuse(`${name} could not be loaded. Your own files still open.`)
  }
}

let saving = null

function save(form) {
  if (saving?.worker) return
  const { from, to } = passage ?? { from: 0, to: recording.total }
  const stem = recording.name.replace(/\.(flac|wave?)$/i, "").replace(/[\\/:*?"<>|\u0000-\u001f]+/g, " ").trim() || "recording"
  const part = passage ? ` ${clock(from, recording.rate)}-${clock(to, recording.rate)}`.replaceAll(":", ".") : ""
  const writer = helper()
  saving = { worker: writer, name: `${stem}${part}.${form}`, form }
  $("story").classList.remove("wrong")
  say("story", `Writing ${saving.name} …`)
  const finish = (tell) => {
    writer.terminate()
    tell()
    saving = null
  }
  writer.onmessage = ({ data }) => finish(() => (data.kind === "saved" ? showSaved(data) : refuse(data.why)))
  writer.onerror = () => finish(() => refuse("The file could not be written."))
  writer.postMessage({ order: "save", source: recording.source, from, to, form })
}

function probe(event) {
  const box = timeline.getBoundingClientRect()
  const across = clamp((event.clientX - box.left) / box.width, 0, 1)
  const share = clamp(1 - (event.clientY - box.top) / box.height, 0, 1)
  const shade = view && picture.columns ? picture.shadeAt(across, share) : null
  const tip = $("probe")
  tip.hidden = shade === null
  if (tip.hidden) return
  const hertz = picture.hertzAt(share)
  const pitch = hertz > 16 && hertz < 8000 ? `${noteOf(hertz)}, ` : ""
  tip.textContent = `${pitch}${hertz < 1000 ? `${Math.round(hertz)} Hz` : `${(hertz / 1000).toFixed(2)} kHz`}, ${shade ? `${signed(decibels(shade))} dB` : "silent"}, at ${clock(sampleAt(event.clientX), recording.rate)}`
  const isRight = across > 0.6
  tip.style.left = isRight ? "auto" : `${across * box.width + 16}px`
  tip.style.right = isRight ? `${(1 - across) * box.width + 16}px` : "auto"
  tip.style.top = `${clamp(event.clientY - box.top - 34, 8, box.height - 36)}px`
}

let drag = null

function edgeNear(x) {
  if (!passage) return null
  const { left, width } = timeline.getBoundingClientRect()
  const distance = (sample) => Math.abs(left + (acrossOf(sample) / 100) * width - x)
  if (Math.min(distance(passage.from), distance(passage.to)) > EDGE_REACH) return null
  return distance(passage.from) < distance(passage.to) ? passage.to : passage.from
}

timeline.addEventListener("pointerdown", (event) => {
  if (event.button !== 0 || !view) return
  const still = edgeNear(event.clientX)
  drag = { x: event.clientX, from: still ?? sampleAt(event.clientX), isMoving: still !== null }
  timeline.setPointerCapture(event.pointerId)
})

timeline.addEventListener("pointermove", (event) => {
  if (!view) return
  if (event.pointerType === "mouse") probe(event)
  timeline.classList.toggle("edge", !drag && edgeNear(event.clientX) !== null)
  if (!drag) return
  if (Math.abs(event.clientX - drag.x) > DRAG_START) drag.isMoving = true
  if (drag.isMoving) {
    halt()
    choose(drag.from, sampleAt(event.clientX))
    if (passage) moveTo(passage.from)
  }
})

timeline.addEventListener("pointerup", (event) => {
  if (drag && !drag.isMoving) {
    const at = sampleAt(event.clientX)
    const wasPlaying = player.isPlaying
    if (passage && (at < passage.from || at >= passage.to)) choose(0, recording.total)
    halt()
    moveTo(at)
    if (wasPlaying) play(at)
  }
  drag = null
})

timeline.addEventListener("pointercancel", () => (drag = null))
timeline.addEventListener("pointerleave", () => ($("probe").hidden = true))

timeline.addEventListener("keydown", (event) => {
  if (!view || event.altKey || event.ctrlKey || event.metaKey) return
  const step = event.shiftKey ? 1 : Math.round(recording.rate / 10)
  const places = { ArrowLeft: cursor - step, ArrowRight: cursor + step, ArrowDown: cursor - step, ArrowUp: cursor + step, PageDown: cursor - step * 50, PageUp: cursor + step * 50, Home: passage?.from ?? 0, End: passage?.to ?? recording.total }
  if (!(event.key in places)) return
  event.preventDefault()
  halt()
  moveTo(places[event.key])
})

document.addEventListener("keydown", (event) => {
  if (!view || event.altKey || event.ctrlKey || event.metaKey || event.target.matches("input, button, a, label")) return
  if (event.key === " ") $("play").click()
  else if (event.key === "Escape") choose(0, recording.total)
  else return
  event.preventDefault()
})

$("play").addEventListener("click", () => {
  if (!player.isPlaying) return play()
  halt()
})
for (const button of document.querySelectorAll("[data-scale]")) button.addEventListener("click", () => setScale(button.dataset.scale))
$("zoom").addEventListener("click", () => {
  halt()
  look(passage.from, passage.to)
})
$("whole").addEventListener("click", () => {
  halt()
  look(0, recording.total)
})
$("saveFlac").addEventListener("click", () => save("flac"))
$("saveWav").addEventListener("click", () => save("wav"))
for (const id of ["from", "to"]) {
  $(id).addEventListener("change", () => {
    const from = readClock($("from").value, recording.rate)
    const to = readClock($("to").value, recording.rate)
    halt()
    if (from === null || to === null || from >= to || from >= recording.total) {
      showPassage()
      return say("story", "Write times such as 0:02.5, with the start before the end.")
    }
    choose(from, to)
    moveTo(passage?.from ?? 0)
  })
}

$("file").addEventListener("change", ({ target }) => {
  const [file] = target.files
  target.value = ""
  if (file) open(file, file.name)
})
for (const button of document.querySelectorAll("[data-example]")) {
  button.addEventListener("click", () => {
    openExample(button.dataset)
    if (!$("deck").contains(button)) $("deck").scrollIntoView()
  })
}

const hasFiles = (event) => event.dataTransfer?.types.includes("Files")
addEventListener("dragover", (event) => {
  if (!hasFiles(event)) return
  event.preventDefault()
  $("drop").hidden = false
})
addEventListener("dragleave", (event) => {
  if (!event.relatedTarget) $("drop").hidden = true
})
addEventListener("drop", (event) => {
  if (!hasFiles(event)) return
  event.preventDefault()
  $("drop").hidden = true
  const [file] = event.dataTransfer.files
  if (file) {
    open(file, file.name)
    $("deck").scrollIntoView({ block: "nearest" })
  }
})

let resized = 0
new ResizeObserver(() => {
  cancelAnimationFrame(resized)
  resized = requestAnimationFrame(() => {
    if (!view) return
    picture.resize()
    frames.draw(view, passage)
  })
}).observe(timeline)

drawSleeve($("sleeve"))
openExample(document.querySelector(".examples button").dataset)
