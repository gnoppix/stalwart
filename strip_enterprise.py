#!/usr/bin/env python3
"""
Strip enterprise-only code from the gnoppix-mail tree.

Rules:
1. Delete `// SPDX-SnippetBegin` .. `// SPDX-SnippetEnd` regions (enterprise
   snippets inside dual-licensed files).
2. Delete items carrying `#[cfg(feature = "enterprise")]` or
   `#[cfg(all(feature = "enterprise", ...))]` attributes (brace/paren-matched
   item following the attribute line).
3. Unwrap `#[cfg(not(feature = "enterprise"))]` attributes (remove attribute,
   keep item).
4. Drop `#[cfg_attr(not(feature = "enterprise"), ...)]` attributes (keep item).
5. Rewrite SPDX header: 'AGPL-3.0-only OR LicenseRef-SEL' -> 'AGPL-3.0-only'.

Idempotent. Only touches .rs files under crates/.
"""
import re
import sys
from pathlib import Path

ENT_ATTR = re.compile(r'^(\s*)#\[cfg\((all\()?feature = "enterprise"\)?\)\]\s*$')
NOT_ENT_ATTR = re.compile(r'^(\s*)#\[cfg\(not\(feature = "enterprise"\)\)\]\s*$')
CFG_ATTR_ENT = re.compile(r'^(\s*)#\[cfg_attr\(not\(feature = "enterprise"\),\s*(.*)\)\]\s*$')
SNIP_BEGIN = re.compile(r'^(\s*)// SPDX-SnippetBegin\s*$')
SNIP_END = re.compile(r'// SPDX-SnippetEnd\s*$')
HEADER_DUAL = 'SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-SEL'
HEADER_NEW = 'SPDX-License-Identifier: AGPL-3.0-only'


def depth_advance(line: str, state: dict) -> None:
    """Update bracket depth across a line, skipping strings/comments crudely."""
    i, n = 0, len(line)
    while i < n:
        c = line[i]
        if state.get('block_comment'):
            if line.startswith('*/', i):
                state['block_comment'] = False
                i += 2
                continue
            i += 1
            continue
        if state.get('in_str'):
            if c == '\\':
                i += 2
                continue
            if c == '"':
                if line.startswith('r#"', i) or (i > 0 and False):
                    pass
                state['in_str'] = False
            i += 1
            continue
        if c == '/' and i + 1 < n:
            if line[i + 1] == '/':
                return  # line comment
            if line[i + 1] == '*':
                state['block_comment'] = True
                i += 2
                continue
        if c == '"':
            state['in_str'] = True
            i += 1
            continue
        if c in '{[(':
            state['depth'] += 1
        elif c in '}])':
            state['depth'] -= 1
        i += 1


def item_end(lines: list, idx: int) -> int:
    """Return index AFTER the item that starts at lines[idx]."""
    state = {'depth': 0, 'in_str': False, 'block_comment': False}
    j = idx
    n = len(lines)
    while j < n:
        depth_advance(lines[j], state)
        stripped = lines[j].strip()
        # done when brackets are balanced (nothing open), we are not inside a
        # string/block comment, and the line terminates an item.
        if (state['depth'] <= 0 and not state['in_str']
                and not state['block_comment']):
            if stripped.endswith((';', ',', '{', '}')):
                return j + 1
        j += 1
    return n


def find_item_start(lines: list, attr_idx: int) -> int:
    """Skip further attribute/comment lines after the cfg attribute."""
    i = attr_idx + 1
    n = len(lines)
    while i < n:
        s = lines[i].strip()
        if s.startswith('#[') or s.startswith('//') or s.startswith('#![') or s == '':
            if s == '':
                # blank could precede item; keep scanning but stop if next real
                # line is not attr/comment
                j = i
                while j < n and lines[j].strip() == '':
                    j += 1
                if j < n and (lines[j].strip().startswith('#[') or lines[j].strip().startswith('//')):
                    i = j
                    continue
                return i if j >= n else i
            i += 1
            continue
        return i
    return n


def strip_snippets(lines):
    """Delete SPDX-Snippet regions whose SPDX-License-Identifier is
    LicenseRef-SEL. Non-SEL snippets (e.g. MIT-vendored journald writer)
    are kept intact."""
    out, i, n = [], 0, len(lines)
    while i < n:
        if SNIP_BEGIN.match(lines[i]):
            # find matching end, collect block
            j = i + 1
            block = []
            sel = False
            while j < n:
                if SNIP_END.search(lines[j]):
                    residual = SNIP_END.sub('', lines[j]).rstrip()
                    if residual.strip() and residual.strip() != '}':
                        block.append(residual)
                    break
                if 'SPDX-License-Identifier: LicenseRef-SEL' in lines[j]:
                    sel = True
                block.append(lines[j])
                j += 1
            if sel:
                i = j + 1
                continue
            # keep snippet (drop nothing); note SEL cfg lines inside
            # non-SEL snippets still get handled by strip_attrs later
            out.append(lines[i])
            out.extend(block)
            i = j + 1 if j < n else n
            continue
        out.append(lines[i])
        i += 1
    return out


def strip_attrs(lines):
    out, i, n = [], 0, len(lines)
    while i < n:
        line = lines[i]
        if ENT_ATTR.match(line) or line.strip().startswith('#[cfg(all(feature = "enterprise"'):
            # drop attribute and its item
            start = find_item_start(lines, i)
            end = item_end(lines, start) if start < n else n
            i = max(end, i + 1)
            continue
        m = CFG_ATTR_ENT.match(line)
        if m:
            # unwrap: cfg_attr(not(enterprise), X) -> X  (e.g. #[default],
            # #[allow(unused_variables)])
            inner = m.group(2).strip()
            if inner and inner != ')':
                out.append(f'{m.group(1)}#[{inner}]')
            i += 1
            continue
        if NOT_ENT_ATTR.match(line):
            # unwrap: keep item, drop attribute
            i += 1
            continue
        out.append(line)
        i += 1
    return out


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else 'crates')
    changed = 0
    for path in sorted(root.rglob('*.rs')):
        text = path.read_text()
        if ('feature = "enterprise"' not in text and 'SPDX-SnippetBegin' not in text
                and HEADER_DUAL not in text):
            continue
        lines = text.splitlines()
        lines = strip_snippets(lines)
        lines = strip_attrs(lines)
        new = '\n'.join(lines) + ('\n' if text.endswith('\n') else '')
        new = new.replace(HEADER_DUAL, HEADER_NEW)
        if new != text:
            path.write_text(new)
            changed += 1
    print(f'rewrote {changed} files')


if __name__ == '__main__':
    main()
