# Checker false positives

A false positive of one checker gets that checker's ignore comment on its line, and the code keeps the shape the other
two accept, because a shape made for a checker's bug stays when the bug is fixed. Each ignore has a dated entry in
`.claude/rules/typing.md`, which lists each checker's comment and what reports an unused one, so an ignore expires with
its bug. mypy's `ignore-without-code` makes each of its ignores name the code, and `RUF100` checks ruff's
`# noqa: CODE`. On 2026-11-11, 17 of those had outlived their rule, among them an `E402` in every wrapper.

**Rejected**

- shaping the code so that the checker passes (2026-11-06 to 2026-11-11): `_make_step` no longer needed its explicit
  type arguments, and nothing said so
- one `# type: ignore` for mypy and pyright together (an ignore for the false positive of one blinds the other on that
  line, and pyright reports the one mypy alone needs as unnecessary)
- ty's default, a warning for an unused ignore (`ty check` passes with it)
