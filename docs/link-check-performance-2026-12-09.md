# Documentation check performance

The Markdown link checker prunes the existing `.runtime`, `node_modules` and `.git` exclusions before descending into them. The same visible documents and local links are checked.

On Intel macOS with Python 3.10, nine alternating runs with 2,000 synthetic entries under the excluded directories took a median of 381.81 ms before and 111.39 ms after. The checks returned identical output for valid docs and rejected the same visible broken link.

The offline verification suite and documentation check passed locally.
