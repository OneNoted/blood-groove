import { spawnSync } from "node:child_process"
import { copyFileSync, cpSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join, resolve } from "node:path"

const root = resolve(import.meta.dir, "..")
const [mode, ...named] = process.argv.slice(2)
const isUpdate = mode === "--update"
const pages = isUpdate || !mode ? named : [mode, ...named]
if (!pages.length) pages.push("README.md", ...new Bun.Glob("docs/*.md").scanSync(root))

let wrong = 0
for (const page of pages.sort()) {
  const folder = mkdtempSync(join(tmpdir(), "groove-guide-"))
  cpSync(join(root, "examples"), join(folder, "examples"), { recursive: true })
  copyFileSync(join(root, "site/touch.png"), join(folder, "cover.png"))
  symlinkSync(join(root, "build/groove"), join(folder, "groove"))
  const env = { ...process.env, PATH: `${folder}:${process.env.PATH}` }
  const text = readFileSync(join(root, page), "utf8")
  const fresh = text.replace(/(?<=^```console\n)[^]*?(?=^```$)/gm, (block) =>
    block
      .split(/^(?=\$ )/m)
      .map((step) => {
        const line = step.split("\n", 1)[0]
        const { stdout } = spawnSync("sh", ["-c", `{ ${line.slice(2)}\n} 2>&1`], { cwd: folder, env, encoding: "utf8" })
        const said = stdout.replace(/[ \t]+$/gm, "").trimEnd()
        return `${line}\n${said ? `${said}\n` : ""}`
      })
      .join(""),
  )
  rmSync(folder, { recursive: true })
  if (fresh === text) continue
  if (isUpdate) writeFileSync(join(root, page), fresh)
  else {
    wrong++
    const old = text.split("\n")
    const at = fresh.split("\n").findIndex((line, i) => line !== old[i])
    console.log(`${page}:${at + 1}: the program says ${JSON.stringify(fresh.split("\n")[at])}`)
  }
}
console.log(isUpdate ? "updated" : wrong ? `${wrong} pages differ` : `ok: ${pages.length} pages`)
process.exit(wrong ? 1 : 0)
