#!/usr/bin/env python3
"""Exercise the Raxt walking twist branch against mocked command state."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/raxt_antiaim_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
source = (root / 'hvh.cpp').read_text(encoding='utf-8')
a = source.index('    // Raxt\'s walk twist adapted')
b = source.index('    // Recovered walking twist', a)
branch = source[a:b]
assert '!g_menu.main.twist.raxt_moving_twist.get( )' in source[b:source.index('// On standing real commands', b)]
assert '!g_menu.main.twist.raxt_moving_twist.get( )' in source[source.index('void HVH::UpdateTwist'):source.index('void HVH::OneTapAntiAim')]
pre = r'''
#include <cassert>
#include <cmath>
#include "twist_math.h"
struct Anim{bool m_ground{true};float m_speed{100},m_walk_run_transition{.5f},m_update_delta{.02f};};
struct Player{Anim state;bool valid{true};float m_flSpawnTime(){return 1;}Anim* m_PlayerAnimState(){return valid?&state:nullptr;}};
using CCSGOPlayerAnimState=Anim;
struct Cmd{int m_command_number{11};struct{float y{};}m_view_angles;};
struct Client{Cmd* m_cmd{};Player* m_local{};float m_abs_yaw{};int m_lag{};}g_cl;
struct Config{float value{};float get(){return value;}};
struct Menu{struct{struct{Config fake_yaw;}antiaim;struct{Config raxt_moving_twist,raxt_twist_range,raxt_twist_tilt;}twist;}main;}g_menu;
namespace AntiAimMode{enum{STAND,WALK};}
struct HVH{int m_mode{AntiAimMode::WALK},m_yaw{1};twist_math::tracker m_twist{};void run(bool real_yaw,bool manual_direction);};
void HVH::run(bool real_yaw,bool manual_direction){
'''
post = r'''
}
int main(){Player player;Cmd cmd;g_cl.m_local=&player;g_cl.m_cmd=&cmd;auto& cfg=g_menu.main;cfg.twist.raxt_moving_twist.value=1;cfg.twist.raxt_twist_range.value=100;cfg.twist.raxt_twist_tilt.value=100;cfg.antiaim.fake_yaw.value=1;
 HVH hvh;hvh.m_twist.valid=true;hvh.m_twist.player=&player;hvh.m_twist.spawn=1;hvh.m_twist.command=10;hvh.m_twist.prediction={40,58};
 hvh.run(true,false);assert(std::fabs(cmd.m_view_angles.y-40.8f)<.001f&&hvh.m_twist.choice_valid);
 hvh.m_twist.command=11;cmd.m_view_angles.y=0;hvh.run(true,false);assert(std::fabs(cmd.m_view_angles.y-40.8f)<.001f);
 auto unchanged=[&](){cmd.m_view_angles.y=5;hvh.run(true,false);assert(cmd.m_view_angles.y==5);};
 cfg.twist.raxt_moving_twist.value=0;unchanged();cfg.twist.raxt_moving_twist.value=1;g_cl.m_lag=1;unchanged();g_cl.m_lag=0;
 cfg.antiaim.fake_yaw.value=0;unchanged();cfg.antiaim.fake_yaw.value=1;hvh.m_mode=AntiAimMode::STAND;unchanged();hvh.m_mode=AntiAimMode::WALK;
 cmd.m_view_angles.y=5;hvh.run(false,false);assert(cmd.m_view_angles.y==5);hvh.run(true,true);assert(cmd.m_view_angles.y==5);
 hvh.m_twist.choice_valid=false;hvh.m_twist.command=10;player.valid=false;unchanged();player.valid=true;player.state.m_ground=false;unchanged();player.state.m_ground=true;player.state.m_speed=0;unchanged();
}
'''
with tempfile.TemporaryDirectory(prefix='raxt-aa-') as tmp:
    src = Path(tmp) / 'test.cpp'
    src.write_text(pre + branch + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(src), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('Raxt moving twist respects command replay, manual direction, packet, movement and state guards')
