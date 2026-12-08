"""Read the inputs an EA actually trades with.

wrapper .mq5 -> every local include it reaches (guard / helper files excluded) -> every `input` line
(name, type, code default, comment, group) + the installed value from the .set file. Enum codes and MT5 timeframe
codes are decoded to their names. Guard (FTMO*) and Calyx helper inputs (InpCalyx*) are returned separately."""
import re
from pathlib import Path

INPUT_RE = re.compile(r'^\s*(?:sinput|input)\s+(?!group\b)([\w<>]+)\s+(\w+)\s*(?:=\s*([^;]*))?;\s*(?://\s*(.*))?$')
GROUP_RE = re.compile(r'^\s*(?:sinput|input)\s+group\s+"([^"]*)"')
INCLUDE_RE = re.compile(r'#include\s+"([^"]+)"')
ENUM_RE = re.compile(r'enum\s+(\w+)\s*\{([^}]*)\}', re.S)
COMMENT_RE = re.compile(r'//[^\n]*')
DEFINE_RE = re.compile(r'^\s*#define\s+(\w+)\s+(.+?)\s*(?://.*)?$', re.M)
MT5_PERIODS = {1: 'M1', 5: 'M5', 10: 'M10', 15: 'M15', 30: 'M30', 16385: 'H1', 16388: 'H4', 16408: 'D1'}


def read_text(p: Path) -> str:
    b = p.read_bytes()
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return b.decode('utf-16')
    try:
        return b.decode('utf-8-sig')
    except UnicodeDecodeError:
        return b.decode('cp1252')


def read_set(p: Path) -> dict:
    out = {}
    for line in read_text(p).splitlines():
        line = line.strip()
        if not line or line.startswith(';') or '=' not in line:
            continue
        k, v = line.split('=', 1)
        out[k.strip()] = v.split('||')[0].strip()
    return out


def source_inputs(src: Path) -> list:
    rows, group = [], ''
    for line in read_text(src).splitlines():
        g = GROUP_RE.match(line)
        if g:
            group = g.group(1)
            continue
        m = INPUT_RE.match(line)
        if m:
            rows.append(dict(type=m.group(1), name=m.group(2), default=(m.group(3) or '').strip().strip('"'),
                             comment=(m.group(4) or '').strip(), group=group))
    return rows


def _helper_file(name: str) -> bool:
    return any(k in name for k in ('Guard', 'CNO', 'NoOpposite'))


def strategy_sources(wrapper: Path) -> list:
    """Every local include reached from the wrapper, in order, guard / helper files excluded."""
    out, todo = [], [wrapper]
    while todo:
        f = todo.pop(0)
        for inc in INCLUDE_RE.findall(read_text(f)):
            p = f.parent / inc
            if p.exists() and not _helper_file(p.name) and p not in out and p != wrapper:
                out.append(p)
                todo.append(p)
    return out


def enums(files: list) -> dict:
    types, members = {}, {}
    for f in files:
        for name, body in ENUM_RE.findall(COMMENT_RE.sub('', read_text(f))):
            v, mp = -1, {}
            for part in body.split(','):
                part = part.strip()
                if not part:
                    continue
                if '=' in part:
                    k, val = part.split('=', 1)
                    k = k.strip()
                    try:
                        v = int(val.strip(), 0)
                    except ValueError:
                        v = members.get(val.strip(), v + 1)
                else:
                    k, v = part, v + 1
                mp[v] = k
                members[k] = v
            types[name] = mp
    return dict(types=types, members=members)


def decode(typ: str, val: str, en: dict) -> str:
    if typ in en['types']:
        try:
            return f"{val} ({en['types'][typ][int(val)]})"
        except (ValueError, KeyError):
            return val
    if typ == 'ENUM_TIMEFRAMES':
        try:
            return f"{val} ({MT5_PERIODS.get(int(val), '?')})"
        except ValueError:
            return val
    return val


def is_helper(name: str) -> bool:
    return name.startswith('FTMO') or name.startswith('InpCalyx')


def _norm(v: str) -> str:
    v = v.strip().strip('"').lower()
    try:
        return repr(float(v))
    except ValueError:
        return v


def _default_code(default: str, en: dict) -> str:
    if default in en['members']:
        return str(en['members'][default])
    if default.startswith('PERIOD_'):
        inv = {v: k for k, v in MT5_PERIODS.items()}
        return str(inv.get(default[7:], default))
    return default


def ea_inputs(wrapper: Path, setfile: Path) -> dict:
    srcs = strategy_sources(wrapper)
    s = read_set(setfile)
    en = enums(srcs)
    defines = {k: v.strip().strip('"') for f in [wrapper] + srcs for k, v in DEFINE_RE.findall(read_text(f))}
    seen, strat = set(), []
    for f in srcs:
        for r in source_inputs(f):
            if is_helper(r['name']) or r['name'] in seen:
                continue
            seen.add(r['name'])
            dcode = _default_code(defines.get(r['default'], r['default']), en)
            val = s.get(r['name'], dcode)
            strat.append(dict(r, file=f.name, value=val, shown=decode(r['type'], val, en),
                              default_shown=decode(r['type'], dcode, en),
                              changed=r['name'] in s and _norm(s[r['name']]) != _norm(dcode)))
    extra = [dict(name=k, value=v) for k, v in s.items() if k not in seen and not is_helper(k)]
    helpers = {k: v for k, v in s.items() if is_helper(k)}
    return dict(sources=[f.name for f in srcs], strategy=strat, set_only=extra, helpers=helpers)
