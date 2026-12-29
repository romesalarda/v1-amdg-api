# Working style

- Edit files with targeted replacements. Never regenerate or paste whole files, and do not write source through heredocs, redirects, `sed -i` or ad-hoc scripts. Output of a committed generator script is fine.
- Create a new file as a short skeleton, then add sections in separate edits of roughly 100 lines or fewer.
- View the region just before editing and again after multi-step changes. If an edit does not match, re-read and retry; do not rewrite the file.
- One logical change per edit and per commit. No drive-by refactors or reformatting of untouched code.
- Run lint and the relevant (small) tests after every few edits. Conventional commits; do not push.
- Report what was not run or not verified, plainly.
