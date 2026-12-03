# Contributing

Thanks for helping make AI agents better at Sage X3!

## What helps most

- **Corrections**: a column name that differs in your X3 version, a wrong convention.
- **New patterns**: a query you run every month (please anonymize it).
- **New skills**: open an issue first to discuss the scope.

## Rules

1. **No real data.** No server names, database names, IPs, customer names, amounts or account numbers from a real company.
2. **Read-only SQL**, parameterized (`?`), with `<FOLDER>` as the schema placeholder.
3. Each skill lives in `plugins/sage-x3/skills/<skill-name>/SKILL.md` with YAML front matter (`name` matching the folder, and a `description` saying *when* to use it).
4. Mention the Sage X3 version you tested on in the pull request.

## Contribuer en français

Les contributions en français sont les bienvenues : ouvrez une issue ou une pull request, je traduirai si besoin.
