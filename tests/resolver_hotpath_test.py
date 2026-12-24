#!/usr/bin/env python3
"""Check resolver decisions and count angle normalizations for a busy history."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parent.parent
header = (root / 'overlay/adaptive_resolver.h').read_text(encoding='utf-8')
needle = 'std::fmod( value, 360.f )'
assert header.count(needle) == 1
header = header.replace(needle, 'counted_fmod( value, 360.f )')
code = r'''
#include <cmath>
#include <cassert>
static unsigned calls{};
float counted_fmod(float a,float b){++calls;return std::fmod(a,b);}
#include "instrumented_resolver.h"
int main(){
 using namespace adaptive_resolver;
 state player;sample s{};s.time=1.f;s.grounded=true;s.eye=60.f;
 for(int i=0;i<4;++i){s.time=1.f+.05f*i;s.eye=i%2?-60.f:60.f;player.observe(s);}
 s.time=1.4f;s.eye=-60.f;
 for(unsigned i=1;i<=32;++i)player.add_feedback(i,standing,int(i%10),float(int(i%7)*15-45),0.f,i%2?-60.f:60.f,1.2f+(i%3)*.01f,i%3!=0);
 calls=0;auto result=player.choose(s,false);
 assert(result.valid&&result.candidate==body&&result.yaw==0.f&&result.alternating);
 assert(calls<=190); // Baseline: 595; do not re-filter every event per candidate.
}
'''
with tempfile.TemporaryDirectory(prefix='resolver-hotpath-') as temp:
    path = Path(temp)
    (path / 'instrumented_resolver.h').write_text(header, encoding='utf-8')
    (path / 'test.cpp').write_text(code, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        binary = path / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root / 'overlay'), str(path / 'test.cpp'), '-o', str(binary)], check=True)
        subprocess.run([str(binary)], check=True)
print('resolver busy-history decision preserved with bounded normalization work')
