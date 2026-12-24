const FIRST_SECONDS = 0.4
const NEXT_SECONDS = 2
const AHEAD_SECONDS = 3
const START_DELAY = 0.06

export class Player {
  constructor({ listen, moved, stopped }) {
    this.listen = listen
    this.moved = moved
    this.stopped = stopped
    this.run = 0
    this.nodes = new Set()
  }

  get isPlaying() {
    return Boolean(this.playing)
  }

  async prepare(rate) {
    if (this.context?.sampleRate !== rate) {
      this.context?.close()
      try {
        this.context = new AudioContext({ sampleRate: rate })
      } catch {
        this.context = new AudioContext()
      }
    }
    await this.context.resume()
  }

  async play({ rate, channels, from, to }) {
    this.stop()
    const run = ++this.run
    await this.prepare(rate)
    if (run !== this.run) return
    this.playing = { rate, channels, from, to, next: from, start: null }
    await this.fill(run)
    this.follow(run)
  }

  async fill(run) {
    const { playing, context } = this
    if (playing.isFilling) return
    playing.isFilling = true
    while (playing.next < playing.to && (playing.next - this.at()) / playing.rate < AHEAD_SECONDS) {
      const from = playing.next
      const seconds = playing.start === null ? FIRST_SECONDS : NEXT_SECONDS
      const until = Math.min(playing.to, from + Math.ceil(playing.rate * seconds))
      const sound = await this.listen(from, until, playing.channels)
      if (run !== this.run) return
      if (!sound) {
        playing.to = from
        break
      }
      const length = until - from
      const buffer = context.createBuffer(playing.channels, length, playing.rate)
      for (let i = 0; i < playing.channels; i++) buffer.copyToChannel(sound.subarray(i * length, (i + 1) * length), i)
      playing.start ??= context.currentTime + START_DELAY
      this.schedule(run, buffer, playing.start + (from - playing.from) / playing.rate)
      playing.next = until
    }
    playing.isFilling = false
  }

  schedule(run, buffer, time) {
    const node = this.context.createBufferSource()
    node.buffer = buffer
    node.connect(this.context.destination)
    node.start(time)
    node.onended = () => {
      this.nodes.delete(node)
      if (run === this.run) this.fill(run)
    }
    this.nodes.add(node)
  }

  at() {
    const { playing, context } = this
    if (playing.start === null) return playing.from
    const seconds = context.currentTime - (context.outputLatency || 0) - playing.start
    return Math.min(playing.to, playing.from + Math.max(0, Math.round(seconds * playing.rate)))
  }

  follow(run) {
    if (run !== this.run) return
    const at = this.at()
    this.moved(at)
    if (at >= this.playing.to) {
      this.stop()
      this.stopped()
      return
    }
    this.fill(run)
    requestAnimationFrame(() => this.follow(run))
  }

  stop() {
    this.run++
    for (const node of this.nodes) node.stop()
    this.nodes.clear()
    this.playing = null
  }
}
