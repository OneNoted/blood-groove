const KEPT = "#9addc8"
const CODED = "#ffac68"
const AWAY = "#3d4a5e"

export class Frames {
  constructor(canvas) {
    this.canvas = canvas
    this.clear()
  }

  clear() {
    this.starts = [0]
    this.sizes = []
    this.densest = 0
  }

  add(pairs) {
    for (let i = 0; i < pairs.length; i += 2) {
      this.starts.push(this.starts.at(-1) + pairs[i])
      this.sizes.push(pairs[i + 1])
      this.densest = Math.max(this.densest, pairs[i + 1] / pairs[i])
    }
  }

  get count() {
    return this.sizes.length
  }

  indexAt(sample) {
    let low = 0
    let high = this.count
    while (low < high) {
      const middle = (low + high) >> 1
      if (this.starts[middle + 1] <= sample) low = middle + 1
      else high = middle
    }
    return low
  }

  across({ from, to }) {
    const first = this.indexAt(from)
    const last = Math.min(this.indexAt(to - 1), this.count - 1)
    let kept = 0
    for (let i = first; i <= last; i++) if (this.starts[i] >= from && this.starts[i + 1] <= to) kept++
    return { kept, coded: last - first + 1 - kept }
  }

  colorOf(index, passage) {
    if (!passage) return KEPT
    const start = this.starts[index]
    const end = this.starts[index + 1]
    if (end <= passage.from || start >= passage.to) return AWAY
    return start >= passage.from && end <= passage.to ? KEPT : CODED
  }

  draw(view, passage) {
    const { canvas } = this
    const ratio = Math.min(2, devicePixelRatio)
    const width = (canvas.width = Math.round(canvas.clientWidth * ratio))
    const height = (canvas.height = Math.round(canvas.clientHeight * ratio))
    const pen = canvas.getContext("2d")
    const place = (sample) => ((sample - view.from) / (view.to - view.from)) * width
    let drawn = -1
    for (let i = this.indexAt(view.from); i < this.count && this.starts[i] < view.to; i++) {
      const left = Math.max(0, place(this.starts[i]))
      const right = Math.min(width, place(this.starts[i + 1]))
      if (right <= drawn) continue
      const gap = right - left > 4 * ratio ? ratio : 0
      const tall = Math.max(2, (this.sizes[i] / (this.starts[i + 1] - this.starts[i]) / this.densest) * height)
      pen.fillStyle = this.colorOf(i, passage)
      pen.fillRect(left, height - tall, Math.max(1, right - left - gap), tall)
      drawn = Math.floor(right)
    }
  }
}
