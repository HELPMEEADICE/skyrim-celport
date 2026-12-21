# Contributing

Submit original contributions under AGPL-3.0-only. Describe provenance and upstream dependencies. Keep tools external if permission or compatibility is uncertain.

1. Work on a private copy. Put local settings and test inputs in ignored locations. Use synthetic arrays, invented identifiers and header-only dialogue files in public tests.
2. Run the checks in the README. Describe the affected stage, expected outcome, actual outcome and which game checks remain open. Paraphrase errors without logs.
3. Review the full PR history, filenames, author metadata and patches. Review staged contents with `git diff --cached`. Never force-add ignored files.
4. Exclude models, textures, plugins, game data, speech, transcripts, screenshots, archives, proprietary tools, personal paths, account identifiers, credentials and generated content. This applies to issue attachments too.

If sensitive data enters a local commit, stop before pushing and rebuild clean history. Rotate any exposed credentials. A deletion commit leaves earlier blobs accessible.
