const PROGRESS = ["reading", "finished", "damaged"]
const ID3_HEADER = 10
const ID3_TAIL = 128

const starts = (bytes, at, text) => at >= 0 && [...text].every((letter, i) => bytes[at + i] === letter.charCodeAt(0))

export function withoutId3(bytes) {
  let from = 0
  if (starts(bytes, 0, "ID3")) {
    const size = bytes.subarray(6, 10).reduce((sum, byte) => sum * 128 + (byte & 127), 0)
    from = ID3_HEADER + size + (bytes[5] & 16 ? ID3_HEADER : 0)
  }
  if (!starts(bytes, from, "fLaC")) return bytes
  const to = starts(bytes, bytes.length - ID3_TAIL, "TAG") ? bytes.length - ID3_TAIL : bytes.length
  return bytes.subarray(from, to)
}

export async function load(module) {
  const { exports } = await WebAssembly.instantiate(module, {})
  const { memory } = exports

  function reserve(size) {
    const at = exports.blood_alloc(Math.max(size, 1), 16) >>> 0
    if (!at) throw new Error("There is not enough memory for this recording.")
    return at
  }

  function borrow(size, use) {
    const at = reserve(size)
    try {
      return use(at)
    } finally {
      exports.blood_free(at, Math.max(size, 1))
    }
  }

  function take(handle) {
    return borrow(8, (sizes) => {
      const good = exports.viewer_size(handle, sizes, 2)
      const [text, bytes] = new Uint32Array(memory.buffer, sizes, 2)
      return borrow(text, (textAt) =>
        borrow(bytes, (bytesAt) => {
          exports.viewer_take(handle, textAt, text, bytesAt, bytes)
          const words = new TextDecoder().decode(new Uint8Array(memory.buffer, textAt, text))
          if (!good) throw new Error(words)
          return { text: words, bytes: new Uint8Array(memory.buffer, bytesAt, bytes).slice() }
        }),
      )
    })
  }

  return function open(file) {
    const size = file.length
    const data = reserve(size)
    new Uint8Array(memory.buffer, data, size).set(file)
    let session = 0n

    const close = () => {
      if (session) exports.viewer_close(session)
      session = 0n
      exports.blood_free(data, Math.max(size, 1))
    }

    return {
      close,
      describe: () => JSON.parse(take(exports.viewer_describe(data, size)).text),
      start(columns, window) {
        session = exports.viewer_open(data, size, BigInt(columns), BigInt(window))
        return session !== 0n
      },
      look: (from, to, columns, window) =>
        Boolean(exports.viewer_look(session, data, size, BigInt(from), BigInt(to), BigInt(columns), BigInt(window))),
      step: (samples) => PROGRESS[exports.viewer_step(session, data, size, BigInt(samples))],
      report: () => JSON.parse(take(exports.viewer_report(session)).text),
      shades: (first, columns, rows) =>
        borrow(columns * rows, (at) => {
          const count = exports.viewer_shades(session, BigInt(first), at, columns * rows)
          return new Uint8Array(memory.buffer, at, count * rows).slice()
        }),
      frames: (first, most) =>
        borrow(most * 8, (at) => {
          const count = exports.viewer_frames(session, BigInt(first), at, most * 2)
          return new Uint32Array(memory.buffer, at, count * 2).slice()
        }),
      listen: (from, to, channels) =>
        borrow((to - from) * channels * 4, (at) => {
          const length = (to - from) * channels
          if (!exports.viewer_listen(session, data, size, BigInt(from), BigInt(to), at, length)) return null
          return new Float32Array(memory.buffer, at, length).slice()
        }),
      save(from, to, kind) {
        const { text, bytes } = take(exports.viewer_save(data, size, BigInt(from), BigInt(to), kind === "flac" ? 0 : 1))
        const [kept, coded] = text.split(" ").map(Number)
        return { bytes, kept, coded }
      },
    }
  }
}
