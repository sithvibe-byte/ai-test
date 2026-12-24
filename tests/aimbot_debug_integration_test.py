#!/usr/bin/env python3
"""Compile and exercise the actual aimbot debug visual against its declaration."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/aimbot_debug_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
header = (root / 'aimbot.h').read_text(encoding='utf-8')
match = re.search(r'void SetupHitboxes\s*\([^;]+\);', header)
if not match:
    raise SystemExit('SetupHitboxes declaration not found')
source = (root / 'visuals.cpp').read_text(encoding='utf-8')
start = source.index('void Visuals::DebugAimbotPoints(')
end = source.index('\n}', start) + 2
method = source[start:end]
pre = r'''
#include <array>
#include <cassert>
#include <deque>
#include <memory>
#include <vector>
struct vec3_t {float x{},y{},z{};};struct vec2_t {int x{},y{};};struct BoneArray{};
struct Player {int index(){return 1;}};
struct LagRecord {bool hidden{};bool dormant(){return hidden;}};
struct HitscanBox {int m_index;};
struct AimPlayer {
 std::deque<std::shared_ptr<LagRecord>> m_records;std::vector<HitscanBox> m_hitboxes;bool used_preference{true};
 DECLARATION
 bool SetupHitboxPoints(LagRecord*,BoneArray*,int,std::vector<vec3_t>& points){points.push_back({});return true;}
};
void AimPlayer::SetupHitboxes(LagRecord*,bool,bool preference){used_preference=preference;m_hitboxes={{1}};}
struct Aimbot {std::array<AimPlayer,64> m_players;}g_aimbot;
struct Bones {bool setup(Player*,BoneArray*,LagRecord*){return true;}}g_bones;
struct Color {int r,g,b,a;};
int rectangles{};
namespace render {bool WorldToScreen(vec3_t,vec2_t&){return true;}void rect_filled(int,int,int,int,Color){++rectangles;}}
struct Visuals {void DebugAimbotPoints(Player*);};
'''.replace('DECLARATION', match.group())
post = r'''
int main(){Player player;Visuals visuals;auto& data=g_aimbot.m_players[0];
 visuals.DebugAimbotPoints(&player);assert(rectangles==0);
 data.m_records.push_back(std::make_shared<LagRecord>());
 visuals.DebugAimbotPoints(&player);assert(rectangles==1&&!data.used_preference);
 data.m_records.front()->hidden=true;visuals.DebugAimbotPoints(&player);assert(rectangles==1);
}
'''
with tempfile.TemporaryDirectory(prefix='aimbot-debug-') as tmp:
    src = Path(tmp) / 'test.cpp'
    src.write_text(pre + method + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        binary = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', str(src), '-o', str(binary)], check=True)
        subprocess.run([str(binary)], check=True)
print('actual debug visual compiles with the hitbox interface and uses the default preference')
