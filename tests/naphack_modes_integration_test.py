#!/usr/bin/env python3
"""Exercise actual lethal-first target selection and air-sweep activation."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/naphack_modes_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
aim = (root / 'aimbot.cpp').read_text(encoding='utf-8')
a = aim.index('void Aimbot::init( )'); init = aim[a:aim.index('\nvoid Aimbot::StripAttack(', a)]
a = aim.index('bool Aimbot::SelectTarget('); select = aim[a:aim.index('\nvoid Aimbot::apply(', a)]
hvh = (root / 'hvh.cpp').read_text(encoding='utf-8')
a = hvh.index('    const bool sweep_active ='); sweep = hvh[a:hvh.index('\n\t// set pitch.', a)]
pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <limits>
#include <vector>
#include "anti_aim_options.h"
constexpr int HITGROUP_GENERIC=0;
struct vec3_t {float x{},y{},z{};vec3_t operator-(vec3_t a)const{return{x-a.x,y-a.y,z-a.z};}float length()const{return std::sqrt(x*x+y*y+z*z);}};
struct ang_t{};struct Player{int health{100};float spawn{1};int m_iHealth(){return health;}float m_flSpawnTime(){return spawn;}vec3_t m_vecOrigin(){return{};}};
struct LagRecord{Player* m_player{};vec3_t m_pred_origin{};int m_lag{};};struct Cmd{int m_command_number{1};};
struct Config{int value{};int get(){return value;}};struct Menu{struct{struct{Config selection,fov,fov_amount;}aimbot;struct{Config manual_aa;}twist;}main;}g_menu;
struct Client{Player* m_local{};Cmd* m_cmd{};vec3_t m_shoot_pos{};ang_t m_view_angles{};}g_cl;
namespace math{float GetFOV(ang_t,vec3_t,vec3_t aim){return std::fabs(aim.x);}}
struct Aimbot{std::vector<int>m_targets;Player* m_target{};vec3_t m_aim{};ang_t m_angle{};float m_damage{};int m_hitgroup{};LagRecord* m_record{};bool m_stop{},m_best_lethal{};float m_best_dist{},m_best_fov{},m_best_damage{},m_best_lag{},m_best_height{};int m_best_hp{};void init();bool SelectTarget(LagRecord*,const vec3_t&,float);bool CanImproveRecord(LagRecord*)const;};
namespace AntiAimMode{enum{STAND,WALK,AIR};}namespace movement_options{enum{none,left};}
struct HVH{int m_mode{AntiAimMode::AIR},m_yaw{5};struct{int active{movement_options::none};}m_manual;anti_aim_options::air_sweep_state m_air_sweep{};float m_air_sweep_offset{};void step();};
'''
post = r'''
}
int main(){Player local,high,low;low.health=50;Cmd cmd;g_cl.m_local=&local;g_cl.m_cmd=&cmd;Aimbot bot;bot.init();g_menu.main.aimbot.selection.value=6;
 LagRecord close{&high,{10,0,0},1},far{&low,{100,0,0},2},near_lethal{&low,{30,0,0},2};
 assert(bot.SelectTarget(&close,{10,0,0},75)&&!bot.m_best_lethal);
 assert(bot.CanImproveRecord(&far)&&bot.SelectTarget(&far,{100,0,0},50)&&bot.m_best_lethal);
 assert(!bot.SelectTarget(&close,{10,0,0},99));assert(bot.SelectTarget(&near_lethal,{30,0,0},50));assert(!bot.SelectTarget(&far,{100,0,0},50));
 bot.init();assert(!bot.m_best_lethal&&bot.SelectTarget(&close,{10,0,0},75));
 g_menu.main.aimbot.fov.value=1;g_menu.main.aimbot.fov_amount.value=50;assert(!bot.SelectTarget(&far,{100,0,0},50));
 assert(!bot.SelectTarget(&near_lethal,{30,0,0},std::numeric_limits<float>::quiet_NaN()));
 g_menu.main.aimbot.fov.value=0;g_menu.main.aimbot.selection.value=0;bot.init();assert(bot.SelectTarget(&close,{10,0,0},10)&&!bot.SelectTarget(&far,{100,0,0},100));
 HVH h;h.step();assert(h.m_air_sweep_offset==115);h.step();assert(h.m_air_sweep_offset==115);cmd.m_command_number=2;h.step();assert(h.m_air_sweep_offset==120);
 g_menu.main.twist.manual_aa.value=1;h.m_manual.active=movement_options::left;cmd.m_command_number=3;h.step();assert(h.m_air_sweep_offset==0);
 h.m_manual.active=movement_options::none;cmd.m_command_number=4;h.step();assert(h.m_air_sweep_offset==115);
 h.m_mode=AntiAimMode::STAND;cmd.m_command_number=5;h.step();assert(h.m_air_sweep_offset==0);
 h.m_mode=AntiAimMode::AIR;cmd.m_command_number=6;h.step();assert(h.m_air_sweep_offset==115);
}
'''
with tempfile.TemporaryDirectory(prefix='naphack-modes-') as temp:
    src = Path(temp) / 'test.cpp';src.write_text(pre+init+select+'\nvoid HVH::step(){\n'+sweep+post,encoding='utf-8')
    for flag in ('-ffast-math','-fno-fast-math'):
        exe=Path(temp)/'test';subprocess.run(['g++','-std=c++17','-O2',flag,'-Wall','-Wextra','-Werror','-I',str(root),str(src),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
print('lethal-first selection, FOV, scan pruning guards, and airborne sweep activation passed')
