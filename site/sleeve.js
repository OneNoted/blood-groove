const SIZE = 400

function record(pen) {
  pen.translate(167, 247)
  pen.rotate(-0.49)
  pen.fillStyle = "#102a2a"
  pen.beginPath()
  pen.ellipse(0, 0, 212, 159, 0, 0, Math.PI * 2)
  pen.fill()
  for (let i = 0; i < 32; i++) {
    pen.beginPath()
    pen.strokeStyle = i % 4 ? "#397770" : "#a8e4ba"
    pen.lineWidth = i % 4 ? 1.6 : 2.1
    pen.ellipse(0, 0, 207 - i * 4, 154 - i * 3, 0, 0, Math.PI * 2)
    pen.stroke()
  }
  pen.fillStyle = "#f6e8aa"
  pen.beginPath()
  pen.ellipse(0, 0, 77, 57, 0, 0, Math.PI * 2)
  pen.fill()
  pen.fillStyle = "#172427"
  pen.beginPath()
  pen.arc(0, 0, 8, 0, Math.PI * 2)
  pen.fill()
}

function leaf(pen) {
  pen.fillStyle = "#d4eaa4"
  pen.beginPath()
  pen.moveTo(252, 39)
  pen.quadraticCurveTo(340, 48, 384, 145)
  pen.quadraticCurveTo(279, 140, 252, 39)
  pen.fill()
}

function grain(pen) {
  let seed = 1
  for (let i = 0; i < 39000; i++) {
    seed = (seed * 16807) % 2147483647
    const x = seed % SIZE
    seed = (seed * 16807) % 2147483647
    pen.fillStyle = i % 2 ? "#fff1c427" : "#092a3021"
    pen.fillRect(x, seed % SIZE, 1.3, 1.3)
  }
}

export function drawSleeve(canvas) {
  canvas.width = canvas.height = SIZE
  const pen = canvas.getContext("2d")
  pen.fillStyle = "#ffab61"
  pen.fillRect(0, 0, SIZE, SIZE)
  pen.fillStyle = "#f5643f"
  pen.beginPath()
  pen.arc(283, 108, 170, 0, Math.PI * 2)
  pen.fill()
  pen.save()
  record(pen)
  pen.restore()
  leaf(pen)
  grain(pen)
}

export async function drawCover(canvas, { bytes, media }) {
  const picture = await createImageBitmap(new Blob([bytes], { type: media }))
  const side = Math.min(picture.width, picture.height)
  canvas.width = canvas.height = SIZE
  canvas.getContext("2d").drawImage(picture, (picture.width - side) / 2, (picture.height - side) / 2, side, side, 0, 0, SIZE, SIZE)
  picture.close()
}
