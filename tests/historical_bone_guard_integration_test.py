#!/usr/bin/env python3
"""Check that actual historical hit-test cache installation suppresses live bone processing."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/historical_bone_guard_integration_test.py <patched-upstream>')
root = Path(sys.argv[1])
source = (root / 'lagrecord.h').read_text(encoding='utf-8')
start = source.index('__forceinline bool cache( )')
end = source.index('\n\t}', start) + 3
method = source[start:end]
pre = r'''
#include <cassert>
#include "animation_reconstruction.h"
#include "bone_cache_isolation.h"
#define __forceinline inline
constexpr int BONE_USED_BY_HITBOX=1;
struct Bone {int value{};};struct Cache {Bone* m_pCachedBones{};int m_CachedBoneCount{};};struct Accessor {Bone* m_pBones{};};
struct Player {Bone bones[1]{{7}};Cache cache{bones,1};Accessor accessor{bones};int origin{},mins{},maxs{},abs_origin{},angles{};bool succeeds{true};
 int& m_vecOrigin(){return origin;}int& m_vecMins(){return mins;}int& m_vecMaxs(){return maxs;}void SetAbsAngles(int x){angles=x;}void SetAbsOrigin(int x){abs_origin=x;}
 bool SetupBones(void*,int,int,float){assert(animation_reconstruction::historical_active());return succeeds;}
 Cache& m_BoneCache(){return cache;}Accessor& m_BoneAccessor(){return accessor;}
};
struct Globals {float m_curtime{1};};struct Csgo {Globals globals;Globals* m_globals{&globals};}g_csgo;
struct LagRecord {Player* m_player{};bool m_setup{true};Bone m_bones[1]{{42}};int m_pred_origin{10},m_mins{},m_maxs{},m_abs_ang{};
'''
post = r'''
};
int main(){Player p;LagRecord record;record.m_player=&p;assert(!animation_reconstruction::historical_active());
 assert(record.cache()&&p.bones[0].value==42&&!animation_reconstruction::historical_active());
 p.succeeds=false;assert(!record.cache()&&!animation_reconstruction::historical_active());
 animation_reconstruction::historical_active()=true;assert(!record.cache()&&animation_reconstruction::historical_active());animation_reconstruction::historical_active()=false;
 g_csgo.m_globals=nullptr;assert(!record.cache()&&!animation_reconstruction::historical_active());
}
'''
with tempfile.TemporaryDirectory(prefix='historical-bone-') as tmp:
    src = Path(tmp) / 'test.cpp'
    src.write_text(pre + method + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(src), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('historical hit-test cache installation suppresses live bone processing')
