import { load } from "./viewer.js"

const STEP_SAMPLES = 131072
const COLUMNS_AT_ONCE = 256
const FRAMES_AT_ONCE = 4096

const WINDOW_SECONDS = 0.05

const windowFor = (rate) => 2 ** Math.min(13, Math.max(8, Math.round(Math.log2(rate * WINDOW_SECONDS))))

let start
let viewer = new Promise((resolve) => (start = resolve))
let engine = null
let recording = null
let turn = 0
let columns = 0
let window = 0
let rows = 0

const say = (message, transfer = []) => postMessage(message, transfer)
const breathe = () => new Promise((resolve) => setTimeout(resolve))

function sendShades(mine, first) {
  for (;;) {
    const shades = recording.shades(first, COLUMNS_AT_ONCE, rows)
    const count = shades.length / rows
    if (!count) return first
    say({ kind: "shades", turn: mine, first, count, shades }, [shades.buffer])
    first += count
  }
}

function sendFrames(mine, first) {
  for (;;) {
    const frames = recording.frames(first, FRAMES_AT_ONCE)
    const count = frames.length / 2
    if (!count) return first
    say({ kind: "frames", turn: mine, frames }, [frames.buffer])
    first += count
  }
}

async function read(mine, checking) {
  let shown = 0
  let listed = 0
  for (;;) {
    const progress = recording.step(STEP_SAMPLES)
    shown = sendShades(mine, shown)
    if (checking) listed = sendFrames(mine, listed)
    if (progress !== "reading") break
    await breathe()
    if (mine !== turn) return
  }
  if (checking) say({ kind: "report", turn: mine, report: recording.report() })
}

const bytesOf = async (source) => new Uint8Array(await source.arrayBuffer())

function restart() {
  turn++
  recording = null
  viewer = load(engine)
}

const orders = {
  start({ module }) {
    engine = module
    start(load(module))
  },
  async open({ source, wide, ticket }) {
    const mine = ++turn
    const open = await viewer
    const bytes = await bytesOf(source)
    if (mine !== turn) return
    const next = open(bytes)
    try {
      const about = next.describe()
      window = windowFor(about.rate)
      columns = Math.min(wide, about.total)
      rows = window / 2 + 1
      if (!next.start(columns, window)) throw new Error("The recording is too short for a picture.")
      recording?.close()
      recording = next
      const cover = about.picture && bytes.slice(about.picture.at, about.picture.at + about.picture.size)
      say({ kind: "about", turn: mine, ticket, about, size: bytes.length, cover, columns, rows })
    } catch (error) {
      next.close()
      throw error
    }
    await read(mine, true)
  },
  async look({ from, to, wide }) {
    if (!recording) return
    const mine = ++turn
    columns = Math.min(wide, to - from)
    if (recording.look(from, to, columns, window)) {
      say({ kind: "looking", turn: mine, columns, rows })
      await read(mine, false)
    }
  },
  listen({ from, to, channels, ticket }) {
    const sound = recording?.listen(from, to, channels) ?? null
    say({ kind: "heard", ticket, sound }, sound ? [sound.buffer] : [])
  },
  async save({ source, from, to, form }) {
    const open = await viewer
    const saved = open(await bytesOf(source)).save(from, to, form)
    say({ kind: "saved", ...saved }, [saved.bytes.buffer])
  },
}

onmessage = async ({ data }) => {
  try {
    await orders[data.order](data)
  } catch (error) {
    const isFull = error instanceof RangeError || error instanceof WebAssembly.RuntimeError
    if (error instanceof WebAssembly.RuntimeError) restart()
    say({ kind: "failed", order: data.order, ticket: data.ticket, why: isFull ? "There is not enough memory for this recording." : error.message })
  }
}
