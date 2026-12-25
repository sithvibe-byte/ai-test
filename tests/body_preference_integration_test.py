#!/usr/bin/env python3
"""Exercise actual hitbox setup and scanning with controlled hit traces."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
source = (root / 'aimbot.cpp').read_text(encoding='utf-8')
header = (root / 'aimbot.h').read_text(encoding='utf-8')
declaration = re.search(r'void SetupHitboxes\s*\([^;]+\);', header)
if not declaration:
    raise SystemExit('SetupHitboxes declaration not found')
setup = source[source.index('void AimPlayer::SetupHitboxes('):source.index('\nvoid Aimbot::init(', source.index('void AimPlayer::SetupHitboxes('))]
scan = source[source.index('bool AimPlayer::GetBestAimPosition('):source.index('\nbool Aimbot::SelectTarget(', source.index('bool AimPlayer::GetBestAimPosition('))]
pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <deque>
#include <vector>
#include "hitscan_math.h"
constexpr int ZEUS=31, HITGROUP_GENERIC=0, FL_ONGROUND=1;
enum { HITBOX_HEAD=1,HITBOX_BODY,HITBOX_PELVIS,HITBOX_CHEST,HITBOX_THORAX,HITBOX_UPPER_CHEST,HITBOX_L_UPPER_ARM,HITBOX_R_UPPER_ARM,HITBOX_L_THIGH,HITBOX_R_THIGH,HITBOX_L_CALF,HITBOX_R_CALF,HITBOX_L_FOOT,HITBOX_R_FOOT };
enum HitscanMode:int { NORMAL=0,LETHAL=1,LETHAL2=3,PREFER=4,BODY_PREFERENCE=5 };
struct HitscanBox_t {int m_index; HitscanMode m_mode;};
struct vec3_t {float x{},y{},z{}; bool operator==(const vec3_t& b)const{return x==b.x&&y==b.y&&z==b.z;} float length_2d()const{return x;}};
struct HitscanData_t {float m_damage{}; vec3_t m_pos{}; int m_hitgroup{}; bool m_can_pen{}; float m_direct_threshold{},m_penetration_threshold{};};
struct Player {int health{100};int m_iHealth(){return health;}};
namespace Resolver {enum Modes {RESOLVE_NONE,RESOLVE_WALK};}
namespace math {float NormalizedAngle(float x){return x;}}
struct LagRecord {bool m_setup{true}; Player* m_player{}; void* m_bones{}; int m_flags{FL_ONGROUND},m_pred_flags{FL_ONGROUND},m_mode{}; vec3_t m_velocity{1,0,0},m_eye_angles{}; bool cache(){return true;}};
struct Config {float value{}; float get(){return value;}};
struct Multi {bool active[5]{}; bool get(int i){return active[i];} std::vector<size_t> GetActiveIndices(){std::vector<size_t> v;for(size_t i=0;i<5;++i)if(active[i])v.push_back(i);return v;}};
struct AimbotOverride { bool m_damage_override{}; } g_aimbot;
struct Menu {struct {struct {Multi hitbox,hitbox_history,baim1,baim2; Config baim_hp,baim_key,lethal_min_damage,minimal_damage,minimal_damage_hp,penetrate_minimal_damage,penetrate_minimal_damage_hp,penetrate,damage_override_amount;} aimbot;} main;} g_menu;
struct Client {int m_weapon_id{};Player* m_local{};} g_cl;
struct Input {bool GetKeyState(float){return false;}} g_input;
bool block_body{},through_wall{};float body_damage{30.f};
struct AimPlayer {Player* m_player{};std::vector<HitscanBox_t> m_hitboxes;std::deque<float> m_prefer_stand,m_prefer_air;
 HITBOX_DECLARATION bool GetBestAimPosition(vec3_t&,float&,int&,LagRecord*,HitscanData_t* = nullptr);
 bool SetupHitboxPoints(LagRecord*,void*,int index,std::vector<vec3_t>& points,int& group){points={{float(index),0,0}};group=index;return true;}
};
namespace penetration {
 struct PenetrationInput_t {Player *m_from{},*m_target{};vec3_t m_pos{};float m_damage{},m_damage_pen{};bool m_can_pen{};};
 struct PenetrationOutput_t {Player* m_target{};float m_damage{};int m_hitgroup{-1};bool m_pen{};};
 bool run(PenetrationInput_t* in,PenetrationOutput_t* out){int index=int(in->m_pos.x);if(block_body && index!=HITBOX_HEAD)return false;out->m_target=in->m_target;out->m_hitgroup=index;out->m_damage=index==HITBOX_HEAD?100.f:body_damage;out->m_pen=through_wall;return out->m_damage>=(out->m_pen?in->m_damage_pen:in->m_damage);}
}
'''.replace('HITBOX_DECLARATION', declaration.group())
post = r'''
int main(){
 Player target,local;g_cl.m_local=&local;LagRecord record;record.m_player=&target;AimPlayer a;a.m_player=&target;
 auto& cfg=g_menu.main.aimbot;cfg.minimal_damage.value=20;cfg.penetrate_minimal_damage.value=20;
 cfg.hitbox.active[0]=true;cfg.hitbox.active[2]=true;
 vec3_t pos;float damage;int group;
 auto check=[&](bool history,bool pref,int expected){a.SetupHitboxes(&record,history,pref);assert(a.GetBestAimPosition(pos,damage,group,&record));assert(group==expected);};
 a.SetupHitboxes(&record,false);assert(a.GetBestAimPosition(pos,damage,group,&record)&&group==HITBOX_HEAD);
 check(false,false,HITBOX_HEAD);check(false,true,HITBOX_BODY);
 block_body=true;check(false,true,HITBOX_HEAD);block_body=false;
 cfg.minimal_damage.value=40;check(false,true,HITBOX_HEAD);cfg.minimal_damage.value=20;
 cfg.hitbox.active[2]=false;check(false,true,HITBOX_HEAD);
 cfg.hitbox.active[1]=true;check(false,true,HITBOX_CHEST);
 cfg.hitbox_history.active[0]=true;check(true,true,HITBOX_HEAD);
 cfg.hitbox_history.active[2]=true;check(true,true,HITBOX_BODY);
 cfg.baim2.active[0]=true;check(false,true,HITBOX_BODY);
 cfg.baim2.active[0]=false;cfg.hitbox.active[0]=false;cfg.hitbox.active[1]=false;cfg.hitbox.active[2]=true;
 cfg.baim1.active[1]=true;cfg.penetrate.value=1;body_damage=120.f;through_wall=true;HitscanData_t selected;
 a.SetupHitboxes(&record,false,false);assert(a.GetBestAimPosition(pos,damage,group,&record,&selected));
 assert(group==HITBOX_BODY&&selected.m_can_pen&&selected.m_direct_threshold==100.f&&selected.m_penetration_threshold==100.f);
 through_wall=false;cfg.penetrate.value=0;assert(a.GetBestAimPosition(pos,damage,group,&record,&selected)&&!selected.m_can_pen);
 // Override changes both thresholds, preserves wall permission and lethal hitbox modes.
 cfg.baim1.active[1]=false;cfg.minimal_damage.value=50;cfg.penetrate_minimal_damage.value=60;cfg.damage_override_amount.value=25;body_damage=30;
 g_aimbot.m_damage_override=true;a.SetupHitboxes(&record,false,false);assert(a.GetBestAimPosition(pos,damage,group,&record,&selected));
 assert(selected.m_direct_threshold==25.f&&selected.m_penetration_threshold==25.f&&!selected.m_can_pen);
 through_wall=true;cfg.penetrate.value=1;assert(a.GetBestAimPosition(pos,damage,group,&record,&selected)&&selected.m_can_pen);
 a.m_hitboxes={{HITBOX_BODY,LETHAL}};assert(!a.GetBestAimPosition(pos,damage,group,&record,&selected));
 cfg.baim1.active[1]=false;g_aimbot.m_damage_override=false;a.SetupHitboxes(&record,false,false);assert(!a.GetBestAimPosition(pos,damage,group,&record,&selected));
 // Lethal preferences must add a damage requirement, not lower active minimums.
 through_wall=false;cfg.penetrate.value=0;cfg.minimal_damage.value=100;cfg.penetrate_minimal_damage.value=100;
 cfg.baim1.active[2]=true;body_damage=75;a.SetupHitboxes(&record,false,false);assert(!a.GetBestAimPosition(pos,damage,group,&record,&selected));
 body_damage=100;assert(a.GetBestAimPosition(pos,damage,group,&record,&selected)&&selected.m_direct_threshold==100.f);
 // Penetration retains its own configured minimum and lethal-x2 requirement.
 through_wall=true;cfg.penetrate.value=1;cfg.penetrate_minimal_damage.value=40;body_damage=75;
 assert(a.GetBestAimPosition(pos,damage,group,&record,&selected)&&selected.m_direct_threshold==100.f&&selected.m_penetration_threshold==50.f);
 // A single lethal hit below minimum requires the explicit lethal-minimum option.
 cfg.baim1.active[2]=false;cfg.baim1.active[1]=true;target.health=60;through_wall=false;
 cfg.penetrate_minimal_damage.value=100;a.SetupHitboxes(&record,false,false);assert(!a.GetBestAimPosition(pos,damage,group,&record,&selected));
 cfg.lethal_min_damage.value=1;assert(a.GetBestAimPosition(pos,damage,group,&record,&selected)&&selected.m_direct_threshold==60.f);
 // Health-scaled and override settings remain effective before preference requirements.
 cfg.lethal_min_damage.value=0;cfg.minimal_damage_hp.value=1;assert(a.GetBestAimPosition(pos,damage,group,&record,&selected)&&selected.m_direct_threshold==60.f);
 cfg.minimal_damage_hp.value=0;cfg.baim1.active[1]=false;cfg.baim1.active[2]=true;g_aimbot.m_damage_override=true;cfg.damage_override_amount.value=20;
 body_damage=40;a.SetupHitboxes(&record,false,false);assert(a.GetBestAimPosition(pos,damage,group,&record,&selected)&&selected.m_direct_threshold==30.f);
}
'''
with tempfile.TemporaryDirectory(prefix='body-preference-') as tmp:
    path = Path(tmp) / 'test.cpp'
    path.write_text(pre + setup + scan + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(path), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('body preference, hitbox selection, fallback, and body-only behavior passed')
