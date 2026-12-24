import { spawn, spawnSync } from "node:child_process"
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs"
import { homedir } from "node:os"
import { join, resolve } from "node:path"

const root = resolve(import.meta.dir, "../build/site")
const groove = resolve(import.meta.dir, "../build/groove")
const types = { html: "text/html; charset=utf-8", js: "text/javascript", css: "text/css", wasm: "application/wasm", svg: "image/svg+xml", png: "image/png", webp: "image/webp", woff2: "font/woff2", flac: "audio/flac" }
const work = mkdtempSync(join(process.env.TMPDIR?.length < 40 ? process.env.TMPDIR : homedir(), ".groove-site-"))
const hostile = `<img src=x onerror="document.documentElement.dataset.ran=1">`

const server = Bun.serve({
  port: 0,
  hostname: "127.0.0.1",
  async fetch(request) {
    const path = decodeURIComponent(new URL(request.url).pathname).replace(/\/$/, "/index.html")
    const file = Bun.file(join(root, path.slice("/groove".length)))
    if (!path.startsWith("/groove/") || !(await file.exists())) return new Response("missing", { status: 404 })
    return new Response(file, { headers: { "content-type": types[path.split(".").at(-1)] ?? "application/octet-stream" } })
  },
})
const base = `http://127.0.0.1:${server.port}/groove/`

const candidates = [process.env.CHROME, "/usr/lib/chromium/chromium", Bun.which("google-chrome"), Bun.which("chromium"), Bun.which("chromium-browser")]
const flags = ["--headless=new", "--disable-gpu", "--disable-extensions", "--no-first-run", "--hide-scrollbars", "--remote-debugging-port=0", "--autoplay-policy=no-user-gesture-required", `--user-data-dir=${work}/profile`]
const browser = spawn(candidates.find((path) => path && existsSync(path)), [...flags, "about:blank"], { env: { ...process.env, TMPDIR: work }, stdio: ["ignore", "ignore", "pipe"] })
const address = await new Promise((found) => {
  let text = ""
  browser.stderr.on("data", (part) => {
    text += part
    const match = text.match(/ws:\/\/\S+/)
    if (match) found(match[0])
  })
})
const socket = new WebSocket(address)
await new Promise((ready) => (socket.onopen = ready))
const waiting = new Map()
const troubles = []
const hosts = new Set()
let calls = 0
socket.onmessage = ({ data }) => {
  const { id, error, result, method, params } = JSON.parse(data)
  if (id) {
    const { done, failed } = waiting.get(id)
    waiting.delete(id)
    return error ? failed(new Error(error.message)) : done(result)
  }
  if (method === "Runtime.exceptionThrown") troubles.push(params.exceptionDetails.exception?.description ?? params.exceptionDetails.text)
  if (method === "Log.entryAdded") troubles.push(`${params.entry.text} ${params.entry.url ?? ""}`)
  if (method === "Network.requestWillBeSent" && params.request.url.startsWith("http")) hosts.add(new URL(params.request.url).host)
}
let session
const send = (method, params = {}, sessionId = session) =>
  new Promise((done, failed) => {
    waiting.set(++calls, { done, failed })
    socket.send(JSON.stringify({ id: calls, method, params, sessionId }))
  })
const pause = (time) => new Promise((done) => setTimeout(done, time))
const ensure = (truth, claim) => {
  if (!truth) throw new Error(claim)
}

async function ask(source, ...given) {
  const expression = typeof source === "function" ? `(${source})(...${JSON.stringify(given)})` : source
  const { result, exceptionDetails } = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true })
  if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text)
  return result.value
}
async function until(source, claim) {
  for (let i = 0; i < 400; i++) {
    if (await ask(source)) return
    await pause(25)
  }
  throw new Error(`${claim}: ${await text("story")}`)
}
const text = (id) => ask((id) => document.getElementById(id).textContent, id)
const click = (selector) => ask((selector) => document.querySelector(selector).click(), selector)
const settled = "!document.getElementById('story').textContent.includes('…')"
const mouse = (type, x, y, buttons = 0) => send("Input.dispatchMouseEvent", { type, x, y, button: buttons || type === "mouseReleased" ? "left" : "none", buttons, clickCount: type === "mouseMoved" ? 0 : 1 })
const press = async (key, code = key) => {
  const windowsVirtualKeyCode = { " ": 32, Escape: 27, ArrowRight: 39, Home: 36 }[key]
  await send("Input.dispatchKeyEvent", { type: "keyDown", key, code, windowsVirtualKeyCode })
  await send("Input.dispatchKeyEvent", { type: "keyUp", key, code, windowsVirtualKeyCode })
}
const place = () => ask(() => document.getElementById("timeline").getBoundingClientRect().toJSON())
async function drag(from, to) {
  const { x, y, width, height } = await place()
  await mouse("mouseMoved", x + width * from, y + height / 2)
  await mouse("mousePressed", x + width * from, y + height / 2, 1)
  for (let i = 1; i <= 5; i++) await mouse("mouseMoved", x + width * (from + ((to - from) * i) / 5), y + height / 2, 1)
  await mouse("mouseReleased", x + width * to, y + height / 2)
}
async function open(...paths) {
  const { root } = await send("DOM.getDocument")
  const { nodeId } = await send("DOM.querySelector", { nodeId: root.nodeId, selector: "#file" })
  await send("DOM.setFileInputFiles", { nodeId, files: paths })
  await pause(30)
  await until(settled, `${paths} is not read`)
}
async function save(button, name) {
  await click(button)
  for (let i = 0; i < 400 && !existsSync(join(work, name)); i++) await pause(25)
  await until("document.getElementById('story').textContent.startsWith('Saved')", `${name} is not saved`)
  return join(work, name)
}
const run = (...words) => {
  const { status, stdout, stderr } = spawnSync(groove, words, { cwd: work, encoding: "utf8" })
  return { status, said: stdout + stderr }
}

const cases = {
  async "the example is read and drawn"() {
    await until(`${settled} && document.getElementById('still').hidden`, "the example is not read")
    ensure((await text("factDigest")) === "matches" && (await text("factFrames")) === "94, all intact", "facts of the example")
    ensure((await text("factLoudness")) === "−18.9 LUFS" && (await text("factTop")).startsWith("12.0"), "levels of the example")
  },
  async "a dragged passage is saved with the bytes of the program"() {
    await drag(0.125, 0.375)
    ensure((await ask("document.getElementById('from').value")) === "0:02.000", "the passage starts at two seconds")
    ensure((await text("story")).includes("23 frames are copied"), "the frames of the passage")
    const saved = await save("#saveFlac", "Citrus FM 0.02.000-0.06.000.flac")
    ensure(run("cut", join(root, "citrus.flac"), "hook.flac", "0:02", "0:06").status === 0, "the program cuts")
    ensure(readFileSync(saved).equals(readFileSync(join(work, "hook.flac"))), "page and program write the same file")
    const wave = await save("#saveWav", "Citrus FM 0.02.000-0.06.000.wav")
    ensure(run("decode", join(root, "citrus.flac"), "hook.wav", "--range", "0:02", "0:06").status === 0, "the program decodes")
    ensure(readFileSync(wave).equals(readFileSync(join(work, "hook.wav"))), "page and program write the same WAV")
  },
  async "zooming draws the passage and comes back"() {
    await click("#zoom")
    ensure(await ask("!document.getElementById('whole').hidden && document.getElementById('zoom').disabled"), "zoomed in")
    await click("#whole")
    ensure(await ask("document.getElementById('whole').hidden && !document.getElementById('zoom').disabled"), "zoomed out")
    await press("Escape")
    ensure(await ask("document.getElementById('passage').hidden"), "Escape gives up the passage")
  },
  async "playing hands the samples of the file to the speakers"() {
    ensure((await text("clock")) === "0:02.000", "the playhead waits where the passage began")
    const heard = await ask(async () => {
      const queue = []
      const start = AudioBufferSourceNode.prototype.start
      AudioBufferSourceNode.prototype.start = function (time) {
        queue.push({ time, rate: this.buffer.sampleRate, left: Array.from(this.buffer.getChannelData(0)) })
        return start.call(this, time)
      }
      document.getElementById("play").click()
      await new Promise((done) => setTimeout(done, 1200))
      const clock = document.getElementById("clock").textContent
      document.getElementById("play").click()
      AudioBufferSourceNode.prototype.start = start
      return { clock, rate: queue[0].rate, gaps: queue.slice(1).map((part, i) => part.time - queue[i].time - queue[i].left.length / part.rate), left: queue.flatMap((part) => part.left).slice(0, 48000) }
    })
    ensure(heard.gaps.length > 0 && heard.gaps.every((gap) => Math.abs(gap) < 1e-9), "the parts follow without a gap")
    ensure(heard.clock > "0:02.300", `the playhead moves, ${heard.clock}`)
    run("decode", join(root, "citrus.flac"), "all.wav")
    const pcm = new Int16Array(readFileSync(join(work, "all.wav")).buffer.slice(44))
    ensure(heard.rate === 24000 && heard.left.every((value, i) => value === pcm[2 * (48000 + i)] / 32768), "the samples are those of the file")
  },
  async "the keyboard moves the playhead"() {
    await ask("document.getElementById('timeline').focus()")
    await press("Home")
    await press("ArrowRight")
    ensure((await text("clock")) === "0:00.100", "an arrow moves by a tenth of a second")
  },
  async "names, tags and files from outside stay text"() {
    run("encode", join(root, "cairn.flac"), "tags.flac", "--tag", `ARTIST=${hostile}`, "--tag", `ALBUM=${hostile}`)
    const path = join(work, "<img src=x onerror=document.documentElement.dataset.ran=1>.flac")
    writeFileSync(path, readFileSync(join(work, "tags.flac")))
    await open(path)
    ensure((await text("format")).includes("<img src=x") && !(await ask("document.documentElement.dataset.ran")), "foreign text ran")
  },
  async "damage is shown and the rest stays usable"() {
    const bytes = readFileSync(join(root, "citrus.flac"))
    bytes[bytes.length >> 1] ^= 85
    writeFileSync(join(work, "broken.flac"), bytes)
    await open(join(work, "broken.flac"))
    ensure((await text("story")).startsWith("Damaged after 0:0") && (await text("factDigest")) === "not reached", "damage is named")
    writeFileSync(join(work, "note.flac"), "no music")
    await open(join(work, "note.flac"))
    ensure((await text("story")).startsWith("note.flac was not opened") && (await text("factDigest")) === "not reached", "the open recording stays")
  },
  async "a WAV becomes the FLAC file of the same sound"() {
    await open(join(work, "all.wav"))
    const saved = await save("#saveFlac", "all.flac")
    ensure(run("compare", "all.wav", saved).said.startsWith("Equal: 384000"), "the converted file")
  },
  async "every page fits every width without trouble"() {
    for (const path of ["", "studio/", "practice/"]) {
      for (const width of [360, 390, 768, 1024, 1280]) {
        await send("Emulation.setDeviceMetricsOverride", { width, height: 800, deviceScaleFactor: 1, mobile: false })
        await send("Page.navigate", { url: base + path })
        await pause(500)
        ensure((await ask("document.documentElement.scrollWidth")) <= width, `${path || "the page"} is wider than ${width}`)
      }
    }
  },
}

let failed = 0
try {
  const { targetId } = await send("Target.createTarget", { url: "about:blank" }, undefined)
  session = (await send("Target.attachToTarget", { targetId, flatten: true }, undefined)).sessionId
  for (const domain of ["Runtime", "Log", "Network", "Page", "DOM"]) await send(`${domain}.enable`)
  await send("Browser.setDownloadBehavior", { behavior: "allow", downloadPath: work }, undefined)
  await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false })
  await send("Page.navigate", { url: base })
  await pause(300)
  for (const [name, check] of Object.entries(cases)) {
    try {
      await check()
      ensure(!troubles.length, troubles.splice(0).join("\n"))
      console.log(`ok: ${name}`)
    } catch (error) {
      failed++
      console.log(`failed: ${name}: ${error.message}`)
    }
  }
  ensure(hosts.size === 1, `other hosts were asked: ${[...hosts]}`)
} finally {
  browser.kill()
  await pause(300)
  rmSync(work, { recursive: true, force: true })
  server.stop(true)
}
process.exit(failed ? 1 : 0)
