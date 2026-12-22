# Skills

A repository of reusable agent skills and the tooling that maintains them.

## Language

**Skill**:
A self-contained directory whose entrypoint is `SKILL.md`, together with any supporting files the skill references.
_Avoid_: plugin, command

**Source**:
The public GitHub repository that hosts a **Skill**.
_Avoid_: remote, upstream repo

**Ref**:
A branch, tag, or commit SHA in a **Source** that selects which revision of a **Skill** is fetched.
_Avoid_: version, snapshot

**Pinned commit**:
The commit SHA at which a **Managed skill**'s files were last fetched.
_Avoid_: hash, revision

**Target directory**:
The local directory a **Managed skill** is copied into; defaults to `skills/`.
_Avoid_: install path, destination

**Managed skill**:
A **Skill** copied from a **Source** into a **Target directory** and recorded in the **State file**.
_Avoid_: installed skill, synced skill

**State file**:
The record of every **Managed skill**'s **Source**, **Ref**, **Pinned commit**, and per-file hashes.
_Avoid_: manifest, lockfile
