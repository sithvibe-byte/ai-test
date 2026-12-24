#!/usr/bin/env python3
"""Exercise the live-player bone hook using the actual patched method."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/live_player_animation_integration_test.py <patched-upstream>')
root = Path(sys.argv[1])
source = (root / 'player.cpp').read_text(encoding='utf-8')
method = source[source.index('void Hooks::DoExtraBoneProcessing('):source.index('\nvoid Hooks::BuildTransformations(')]
pre = r'''
#include <array>
#include <cassert>
#include "animation_reconstruction.h"
struct Player {static constexpr int DOEXTRABONEPROCESSING=192;int id{};int index(){return id;}};
struct Engine {int GetLocalPlayer(){return 1;}};
struct Csgo {Engine engine;Engine* m_engine{&engine};}g_csgo;
struct Bones {bool m_running{};}g_bones;
using Fn=void(*)(void*,int,int,int,int,int,int);
int enemy_calls{},team_calls{};
void enemy_original(void* p,int a,int b,int c,int d,int e,int f){assert(static_cast<Player*>(p)->id==2&&a==1&&b==2&&c==3&&d==4&&e==5&&f==6);++enemy_calls;}
void team_original(void* p,int,int,int,int,int,int){assert(static_cast<Player*>(p)->id==3);++team_calls;}
struct VMT {Fn original{};template<typename T>T GetOldMethod(int slot){assert(slot==192);return reinterpret_cast<T>(original);}};
struct HookState {std::array<VMT,64> m_player;}g_hooks;
struct Hooks:Player {using DoExtraBoneProcessing_t=Fn;void DoExtraBoneProcessing(int,int,int,int,int,int);};
'''
post = r'''
int main(){Hooks enemy,team,local,invalid;enemy.id=2;team.id=3;local.id=1;invalid.id=0;
 g_hooks.m_player[1].original=enemy_original;g_hooks.m_player[2].original=team_original;
 enemy.DoExtraBoneProcessing(1,2,3,4,5,6);team.DoExtraBoneProcessing(1,2,3,4,5,6);assert(enemy_calls==1&&team_calls==1);
 g_bones.m_running=true;enemy.DoExtraBoneProcessing(1,2,3,4,5,6);g_bones.m_running=false;
 animation_reconstruction::historical_active()=true;team.DoExtraBoneProcessing(1,2,3,4,5,6);animation_reconstruction::historical_active()=false;
 local.DoExtraBoneProcessing(1,2,3,4,5,6);invalid.DoExtraBoneProcessing(1,2,3,4,5,6);g_csgo.m_engine=nullptr;enemy.DoExtraBoneProcessing(1,2,3,4,5,6);
 assert(enemy_calls==1&&team_calls==1);
}
'''
with tempfile.TemporaryDirectory(prefix='live-animation-') as tmp:
    src = Path(tmp) / 'test.cpp'
    src.write_text(pre + method + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(src), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('live teammate and enemy bone processing forwards while historical processing stays isolated')
