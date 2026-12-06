"""Shared text masking adapted from JAICE 1.0.0."""
import re

def mask_inline_code(line):
    """Mask matched backtick spans while preserving diagnostic columns."""
    return re.sub(r'(?<!`)(`+)(?!`)(.*?)\1(?!`)',lambda m:' '*len(m.group()),line)


def mask_fenced_code(text):
    """Preserve line offsets while excluding fenced examples from semantic review."""
    lines=[];fence=None
    for line in text.splitlines(keepends=True):
        m=re.match(r'^\s{0,3}(`{3,}|~{3,})([^\n]*)',line)
        if m:
            marker=m.group(1)
            if fence is None:fence=(marker[0],len(marker))
            elif marker[0]==fence[0] and len(marker)>=fence[1] and not m.group(2).strip():
                fence=None
            lines.append(''.join(c if c in '\r\n' else ' ' for c in line));continue
        lines.append(''.join(c if c in '\r\n' else ' ' for c in line) if fence else line)
    return ''.join(lines)


