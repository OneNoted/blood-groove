export function clock(samples, rate) {
  const thousandths = Math.round((samples * 1000) / rate)
  const seconds = String(Math.floor(thousandths / 1000) % 60).padStart(2, "0")
  return `${Math.floor(thousandths / 60000)}:${seconds}.${String(thousandths % 1000).padStart(3, "0")}`
}

export function readClock(text, rate) {
  const parts = text.trim().match(/^(?:(\d{1,5}):)?(\d{1,7}(?:[.,]\d{1,6})?)$/)
  if (!parts) return null
  return Math.round((Number(parts[1] ?? 0) * 60 + Number(parts[2].replace(",", "."))) * rate)
}
