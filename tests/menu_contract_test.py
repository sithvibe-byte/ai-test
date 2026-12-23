#!/usr/bin/env python3
"""Check that the new navigation preserves the menu's serialized controls."""
from pathlib import Path
import re
import sys

if len(sys.argv) != 3:
    raise SystemExit('Usage: python3 tests/menu_contract_test.py <previous-menu.h> <new-menu.h>')
previous = Path(sys.argv[1]).read_bytes()
current = Path(sys.argv[2]).read_bytes()
nav = re.findall(rb'\n\t\t([A-Za-z_]+)\.SetNavigation\( ([0-5]), "([^"]+)" \);', current)
registered = re.findall(rb'RegisterTab\( &([A-Za-z_]+) \);', previous)
assert len(nav) == len(registered) and registered
assert set(name for name, _, _ in nav) == set(registered)
assert set(int(category) for _, category, _ in nav) == set(range(6))
current = re.sub(rb'\n\t\t[A-Za-z_]+\.SetNavigation\( [0-5], "[^"]+" \);', b'', current)
current = current.replace(b'SetPosition( 20, 20 );\n\t\tSetSize( 760, 560 );',
                          b'SetPosition( 50, 50 );\n\t\tSetSize( 630, 500 );')
assert current == previous, 'Menu controls, config identifiers, or callbacks changed'
print(f'all {len(registered)} tabs and original menu control/config definitions preserved')
