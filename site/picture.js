const RAMP = [[15, 21, 29], [25, 32, 55], [42, 47, 85], [91, 66, 113], [165, 80, 110], [242, 120, 88], [255, 198, 115], [255, 251, 203]]
const RANGE_DB = 90
const FULL_SCALE_SHADE = 240
const SHADES_PER_DB = 2
const LOWEST_HZ = 40
const NOTES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]

const clamp = (value, least, most) => Math.min(most, Math.max(least, value))

const colors = Uint32Array.from({ length: 256 }, (_, shade) => {
  const place = clamp(1 + (shade - FULL_SCALE_SHADE) / (SHADES_PER_DB * RANGE_DB), 0, 1) * (RAMP.length - 1)
  const at = Math.min(Math.floor(place), RAMP.length - 2)
  const [red, green, blue] = RAMP[at].map((from, i) => Math.round(from + (RAMP[at + 1][i] - from) * (place - at)))
  return (255 << 24) | (blue << 16) | (green << 8) | red
})

export const decibels = (shade) => shade / SHADES_PER_DB - FULL_SCALE_SHADE / SHADES_PER_DB

export function noteOf(hz) {
  const exact = 69 + 12 * Math.log2(hz / 440)
  const midi = Math.round(exact)
  const cents = Math.round((exact - midi) * 100)
  return `${NOTES[((midi % 12) + 12) % 12]}${Math.floor(midi / 12) - 1} ${cents < 0 ? "−" : "+"}${Math.abs(cents)} cents`
}

export class Picture {
  constructor(canvas) {
    this.canvas = canvas
    this.pen = canvas.getContext("2d", { alpha: false })
    this.scale = "log"
    this.columns = 0
  }

  begin(columns, rows, rate) {
    this.columns = columns
    this.rows = rows
    this.top = rate / 2
    this.done = 0
    this.shades = new Uint8Array(columns * rows)
    this.resize()
  }

  resize() {
    if (!this.columns) return
    const height = Math.max(1, Math.round(this.canvas.clientHeight * Math.min(2, devicePixelRatio)))
    this.canvas.width = this.columns
    this.canvas.height = height
    this.pen.fillStyle = `rgb(${RAMP[0]})`
    this.pen.fillRect(0, 0, this.columns, height)
    this.paint(0, this.done)
  }

  setScale(scale) {
    this.scale = scale
    this.resize()
  }

  add(first, count, shades) {
    this.shades.set(shades, first * this.rows)
    this.done = first + count
    this.paint(first, count)
  }

  hertzAt(share) {
    return this.scale === "linear" ? share * this.top : LOWEST_HZ * (this.top / LOWEST_HZ) ** share
  }

  shareOf(hertz) {
    return this.scale === "linear" ? hertz / this.top : Math.log(hertz / LOWEST_HZ) / Math.log(this.top / LOWEST_HZ)
  }

  rowOf(hertz) {
    return (hertz / this.top) * (this.rows - 1)
  }

  shadeAt(across, share) {
    const column = clamp(Math.floor(across * this.columns), 0, this.columns - 1)
    if (column >= this.done) return null
    return this.shades[column * this.rows + Math.round(this.rowOf(this.hertzAt(share)))]
  }

  paint(first, count) {
    if (!count) return
    const { height } = this.canvas
    const { rows, shades } = this
    const image = this.pen.createImageData(count, height)
    const pixels = new Uint32Array(image.data.buffer)
    for (let y = 0; y < height; y++) {
      const low = this.rowOf(this.hertzAt(1 - (y + 1) / height))
      const high = this.rowOf(this.hertzAt(1 - y / height))
      const line = y * count
      if (high - low < 1) {
        const middle = clamp((low + high) / 2, 0, rows - 1)
        const under = Math.min(Math.floor(middle), rows - 2)
        const part = middle - under
        for (let x = 0; x < count; x++) {
          const at = (first + x) * rows + under
          pixels[line + x] = colors[Math.round(shades[at] + (shades[at + 1] - shades[at]) * part)]
        }
      } else {
        const from = Math.round(low)
        const to = Math.min(Math.max(from + 1, Math.round(high)), rows)
        for (let x = 0; x < count; x++) {
          let strongest = 0
          for (let row = from; row < to; row++) strongest = Math.max(strongest, shades[(first + x) * rows + row])
          pixels[line + x] = colors[strongest]
        }
      }
    }
    this.pen.putImageData(image, first, 0)
  }

  highestSound(quietest) {
    const least = 10 ** (quietest / 10)
    for (let row = this.rows - 1; row > 0; row--) {
      let power = 0
      for (let column = 0; column < this.done; column++) {
        const shade = this.shades[column * this.rows + row]
        if (shade) power += 10 ** (decibels(shade) / 10)
      }
      if (power / this.done > least) return (row / (this.rows - 1)) * this.top
    }
    return 0
  }
}
