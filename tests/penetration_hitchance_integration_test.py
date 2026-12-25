#!/usr/bin/env python3
"""Exercise the actual hitchance loop with deterministic cover and spread."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/penetration_hitchance_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
source = (root / 'aimbot.cpp').read_text(encoding='utf-8')
start = source.index('bool Aimbot::CheckHitchance(')
method = source[start:source.index('\nbool AimPlayer::SetupHitboxPoints(', start)]
pre = r'''
#include <cassert>
#include <cmath>
#include "hitchance_math.h"
#include "feature_helpers.h"
constexpr int HITGROUP_GENERIC=0,HITGROUP_HEAD=1,ZEUS=31,CS_MASK_SHOOT=1,CONTENTS_HITBOX=2;
struct vec3_t {float x{},y{},z{};vec3_t operator+(vec3_t v)const{return{x+v.x,y+v.y,z+v.z};}vec3_t operator*(float n)const{return{x*n,y*n,z*n};}vec3_t normalized()const{float n=std::sqrt(x*x+y*y+z*z);return{x/n,y/n,z/n};}};
struct ang_t{};struct Player{};
struct HitscanData_t {bool m_can_pen{};float m_direct_threshold{},m_penetration_threshold{};};
struct Config {float value{};float get(){return value;}};struct Menu {struct {struct {Config hitchance_amount;}aimbot;}main;}g_menu;
int current_seed{},pellet_index{},pen_calls{},geometry_group{1},penetration_group{1},passing_seeds{256};bool geometry_hit{true},second_pellet_only{},through_cover{true},wrong_target{};float remaining_damage{80};
struct Weapon {float GetInaccuracy(){return 0;}float GetSpread(){return 0;}bool CalculateSpread(unsigned seed,float,float,vec3_t* out,unsigned pellets){current_seed=int(seed);pellet_index=0;for(unsigned i=0;i<pellets;i++)out[i]={0,0,0};return true;}};
struct WeaponInfo {int m_bullets{1};float m_range{1000};};
struct Client {int m_weapon_id{};vec3_t m_shoot_pos{};Player* m_local{};Weapon* m_weapon{};WeaponInfo* m_weapon_info{};}g_cl;
struct Ray {Ray(vec3_t,vec3_t){}};struct CGameTrace {Player* m_entity{};int m_hitgroup{};};
struct EngineTrace {void ClipRayToEntity(Ray,int,Player* p,CGameTrace* tr){++pellet_index;tr->m_entity=geometry_hit?p:nullptr;tr->m_hitgroup=geometry_group;}};
struct Csgo {EngineTrace trace;EngineTrace* m_engine_trace{&trace};}g_csgo;
namespace math {void AngleVectors(const ang_t&,vec3_t* f,vec3_t* r,vec3_t* u){*f={1,0,0};*r={0,1,0};*u={0,0,1};}}
namespace game {bool IsValidHitgroup(int h){return h>=1&&h<=7;}}
namespace penetration {
struct PenetrationInput_t {Player *m_from{},*m_target{};vec3_t m_pos{};float m_damage{},m_damage_pen{};bool m_can_pen{};};
struct PenetrationOutput_t {Player* m_target{};float m_damage{};int m_hitgroup{};bool m_pen{};};
bool run(PenetrationInput_t* in,PenetrationOutput_t* out){++pen_calls;assert(in->m_from==g_cl.m_local&&in->m_target);out->m_target=wrong_target?nullptr:in->m_target;out->m_hitgroup=penetration_group;out->m_damage=remaining_damage;out->m_pen=through_cover;return (!out->m_pen||in->m_can_pen)&&current_seed<passing_seeds&&(!second_pellet_only||pellet_index==2)&&remaining_damage>=(out->m_pen?in->m_damage_pen:in->m_damage);}
}
struct Aimbot {bool CheckHitchance(Player*,const ang_t&,int,const HitscanData_t&);};
'''
post = r'''
int main(){Player local,target;Weapon weapon;WeaponInfo info;g_cl.m_local=&local;g_cl.m_weapon=&weapon;g_cl.m_weapon_info=&info;Aimbot bot;ang_t angle;HitscanData_t selected;selected.m_direct_threshold=20;selected.m_penetration_threshold=60;
 g_menu.main.aimbot.hitchance_amount.value=100;through_cover=false;passing_seeds=256;assert(bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected)&&pen_calls==256);
 selected.m_direct_threshold=81;assert(!bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected));selected.m_direct_threshold=20;
 through_cover=true;assert(!bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected));selected.m_can_pen=true;
 g_menu.main.aimbot.hitchance_amount.value=50;passing_seeds=127;assert(!bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected));
 passing_seeds=128;assert(bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected));
 selected.m_penetration_threshold=81;passing_seeds=256;assert(!bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected));
 through_cover=false;assert(bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected));through_cover=true;selected.m_penetration_threshold=60;
 // A visible 75-damage hit cannot satisfy a 100-damage minimum; wall minimum stays separate.
 selected.m_direct_threshold=100;selected.m_penetration_threshold=40;remaining_damage=75;through_cover=false;passing_seeds=256;
 assert(!bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected));through_cover=true;assert(bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected));
 selected.m_direct_threshold=20;selected.m_penetration_threshold=60;remaining_damage=80;
 wrong_target=true;assert(!bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected));wrong_target=false;
 penetration_group=2;assert(!bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected));penetration_group=1;
 geometry_hit=false;pen_calls=0;assert(!bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected)&&pen_calls==0);geometry_hit=true;
 g_cl.m_weapon_id=ZEUS;penetration_group=HITGROUP_GENERIC;through_cover=false;selected.m_can_pen=false;assert(bot.CheckHitchance(&target,angle,HITGROUP_GENERIC,selected));
 g_cl.m_weapon_id=0;penetration_group=HITGROUP_HEAD;through_cover=true;selected.m_can_pen=true;
 info.m_bullets=2;second_pellet_only=true;pen_calls=0;g_menu.main.aimbot.hitchance_amount.value=100;assert(bot.CheckHitchance(&target,angle,HITGROUP_HEAD,selected)&&pen_calls==512);
}
'''
with tempfile.TemporaryDirectory(prefix='penetration-hitchance-') as tmp:
    src = Path(tmp) / 'test.cpp'
    src.write_text(pre + method + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(src), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('visible and covered hitchance respects damage, penetration, hitgroups, tasers, and pellet counting')
