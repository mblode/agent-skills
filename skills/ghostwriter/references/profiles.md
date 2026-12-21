# Voice profiles

When the user pastes their own writing and asks for a profile, write `<data-root>/<platform>.md`: register, contexts, message shapes, a `Measured` section counted from the samples (median length, how messages open and sign off, emoji rate and position, dash, colon, and exclamation habits, apostrophe style, capitalisation), language, anti-patterns, `Not me` when the user has rejected drafts, an `Edits` ledger, redacted excerpts under 280 characters, and a provenance line ("quick profile from N pasted samples, <date>"). Say what the samples show and where evidence is thin; treat a word, joke or typo that occurs once as an isolated example. For a preview, show the profile without saving. For a requested save, confirm an ambiguous destination before writing, and make sure the old version of an existing file can be recovered. Git history is the backup, with no copy made, when `git -C <data-root> ls-files -- <file>` lists the file and `git -C <data-root> status --porcelain -- <file>` prints nothing with exit 0. Otherwise (no git repo, untracked, or uncommitted changes) copy it to `<data-root>/backups/` first. `soul.md` and a company profile are written the same way.

## Learn from an edit

When the user hands back an edit or says what was wrong, diff the two real texts, never from memory, and log each change in the profile's `Edits` ledger: your wording, theirs, and the preference it shows. A stated correction is a rule now; the same edit three times is a rule; one silent edit is a note. Before promoting a rule, apply it to one passage they did not touch; if that reads as a caricature, narrow the rule. Show the change, then write the profile as a new one is written.

## Evidence

Use only samples the writer identifies as their own. Separate replies, new threads and public posts. Exclude quotations, assistant drafts, forwarded messages, auto-replies and signatures from prose measurements. Keep spoken examples separate. Treat an account label as evidence of sending only. Remove identifying details from examples and edit pairs. Hold evaluation threads out before counting or choosing examples.
