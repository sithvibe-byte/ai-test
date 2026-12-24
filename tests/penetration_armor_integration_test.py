#!/usr/bin/env python3
"""Exercise the actual damage scaler at heavy-armor boundaries."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/penetration_armor_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
source = (root / 'penetration.cpp').read_text(encoding='utf-8')
start = source.index('float penetration::scale(')
scale = source[start:source.index('\nbool penetration::TraceToExit(', start)]
pre = r'''
#include <cassert>
#include <cmath>
constexpr int HITGROUP_GENERIC=0,HITGROUP_HEAD=1,HITGROUP_CHEST=2,HITGROUP_STOMACH=3,HITGROUP_LEFTARM=4,HITGROUP_RIGHTARM=5,HITGROUP_LEFTLEG=6,HITGROUP_RIGHTLEG=7;
struct Player {bool heavy{},helmet{};int armor{};bool m_bHasHeavyArmor(){return heavy;}bool m_bHasHelmet(){return helmet;}int m_ArmorValue(){return armor;}};
namespace penetration {float scale(Player*,float,float,int);}
'''
post = r'''
int main(){Player p{true,true,33};
 // 400 pre-armor head damage, 0.25 armor ratio and 0.85 health multiplier.
 // Armor consumption uses 400 - 400 * 0.25, before the 0.85 multiplier.
 assert(penetration::scale(&p,200.f,1.f,HITGROUP_HEAD)==85.f);
 p.armor=32;assert(penetration::scale(&p,200.f,1.f,HITGROUP_HEAD)==303.f);
 p.heavy=false;p.armor=30;assert(penetration::scale(&p,50.f,1.f,HITGROUP_HEAD)==140.f);
 p.armor=100;assert(penetration::scale(&p,40.f,1.f,HITGROUP_CHEST)==20.f);
 assert(penetration::scale(&p,40.f,1.f,HITGROUP_LEFTLEG)==30.f);
 p.armor=0;assert(penetration::scale(&p,40.f,1.f,HITGROUP_CHEST)==40.f);
}
'''
with tempfile.TemporaryDirectory(prefix='penetration-armor-') as tmp:
    src = Path(tmp) / 'test.cpp'
    src.write_text(pre + scale + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', str(src), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('heavy and ordinary armor damage thresholds passed')
