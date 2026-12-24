import { spawnSync } from "node:child_process"
import { copyFileSync, cpSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join, resolve } from "node:path"

const root = resolve(import.meta.dir, "..")

for (const page of ["README.md", ...new Bun.Glob("docs/*.md").scanSync(root)]) {
  const folder = mkdtempSync(join(tmpdir(), "groove-guide-"))
  cpSync(join(root, "examples"), join(folder, "examples"), { recursive: true })
  copyFileSync(join(root, "site/touch.png"), join(folder, "cover.png"))
  symlinkSync(join(root, "build/groove"), join(folder, "groove"))
  const env = { ...process.env, PATH: `${folder}:${process.env.PATH}` }
  const text = readFileSync(join(root, page), "utf8")
  const answer = (step) => {
    const line = step.split("\n", 1)[0]
    const { stdout } = spawnSync("sh", ["-c", `{ ${line.slice(2)}\n} 2>&1`], { cwd: folder, env, encoding: "utf8" })
    const said = stdout.replace(/[ \t]+$/gm, "").trimEnd()
    return `${line}\n${said ? `${said}\n` : ""}`
  }
  const fresh = text.replace(/(?<=^```console\n)[^]*?(?=^```$)/gm, (session) => session.split(/^(?=\$ )/m).map(answer).join(""))
  rmSync(folder, { recursive: true })
  if (fresh === text) continue
  writeFileSync(join(root, page), fresh)
  console.log(`updated ${page}`)
}
