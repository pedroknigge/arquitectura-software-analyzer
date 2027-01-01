# Skill discovery & upgrade

How agents detect that Arquitectura Software Analyzer is installed and current. **No silent auto-patch.**

## Detect install

| Signal | Meaning |
|--------|---------|
| Skill path exists | `~/.agents/skills/arquitectura-software-analyzer/SKILL.md`, `~/.fx/skills/…`, `~/.claude/skills/…`, `~/.grok/skills/…`, or a clone |
| Host skill list | `npx skills list` / fx `/skills` / `fx doctor skills` / agent UI shows `arquitectura-software-analyzer` |
| Version | `VERSION` (one line) or YAML `metadata.version` in `SKILL.md` |

Announce when relevant:

```text
Arquitectura Software Analyzer: installed | version: <x.y.z> | path: <skill dir>
```

`<this-skill>` is that directory (the folder that contains this `SKILL.md`). Never assume Claude-only.

## Detect outdated

1. Read local version from `VERSION` or `SKILL.md` frontmatter.
2. Compare to published **0.1.0** on GitHub `pedroknigge/arquitectura-software-analyzer`.
3. If local **<** published: suggest update — do **not** overwrite without user OK.

```bash
npx skills update arquitectura-software-analyzer -g -y
```
