#!/usr/bin/env python3
"""Compare the original and optimized hitbox scanners with deterministic traces."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 3:
    raise SystemExit('Usage: python3 tests/aimbot_performance_integration_test.py <before-upstream> <patched-upstream>')

def method(root):
    source = (Path(root) / 'aimbot.cpp').read_text(encoding='utf-8')
    start = source.index('bool AimPlayer::GetBestAimPosition(')
    end = source.index('\nbool Aimbot::SelectTarget(', start)
    return source[start:end]

before = method(sys.argv[1]).replace('AimPlayer::GetBestAimPosition(', 'AimPlayer::Baseline(', 1)
# Compare caching with the same minimum-damage policy on both scanners.
old_policy = """\t\t\t// ignore mindmg.
\t\t\tif ( it.m_mode == HitscanMode::LETHAL )
\t\t\t\tin.m_damage = in.m_damage_pen = hp;
\t\t\telse if( it.m_mode == HitscanMode::LETHAL2 )
\t\t\t\tin.m_damage = in.m_damage_pen = hp * 0.5f;"""
new_policy = """            if ( it.m_mode == HitscanMode::LETHAL || it.m_mode == HitscanMode::LETHAL2 ) {
                const float required = it.m_mode == HitscanMode::LETHAL ? static_cast< float >( hp ) : hp * .5f;
                in.m_damage = std::max( in.m_damage, required );
                in.m_damage_pen = std::max( in.m_damage_pen, required );
            }"""
assert before.count(old_policy) == 1, 'Expected original lethal policy in baseline'
before = before.replace(old_policy, new_policy, 1)
after = method(sys.argv[2])
pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <vector>
#include "hitscan_math.h"
constexpr int HITGROUP_GENERIC=0,ZEUS=31;
struct vec3_t {float x{},y{},z{};bool operator==(const vec3_t& b)const{return x==b.x&&y==b.y&&z==b.z;}};
enum HitscanMode:int{NORMAL=0,LETHAL=1,LETHAL2=3,PREFER=4,BODY_PREFERENCE=5};
struct HitscanBox_t{int m_index;HitscanMode m_mode;};
struct HitscanData_t{float m_damage{};vec3_t m_pos{};int m_hitgroup{};bool m_can_pen{};float m_direct_threshold{},m_penetration_threshold{};};
struct Player {int health{100};int m_iHealth(){return health;}};
struct LagRecord {bool m_setup{true},cache_result{true};Player* m_player{};void* m_bones{};bool cache(){return cache_result;}};
struct Config {float value{};float get(){return value;}};
struct AimbotOverride { bool m_damage_override{}; } g_aimbot;
struct Menu {struct {struct {Config lethal_min_damage,minimal_damage,minimal_damage_hp,penetrate_minimal_damage,penetrate_minimal_damage_hp,penetrate,damage_override_amount;}aimbot;}main;}g_menu;
struct Client {int m_weapon_id{};Player* m_local{};}g_cl;
int scenario{}, setup_calls{}, traces{};
struct AimPlayer {
 Player* m_player{};std::vector<HitscanBox_t> m_hitboxes;
 bool SetupHitboxPoints(LagRecord*,void*,int index,std::vector<vec3_t>& points,int& group){
  ++setup_calls;points.clear();group=index+1;if(scenario==11 && index==2)return false;
  for(int i=0;i<3;++i){points.push_back({float(index*10+i),0,0});}return true;
 }
 bool Baseline(vec3_t&,float&,int&,LagRecord*);bool GetBestAimPosition(vec3_t&,float&,int&,LagRecord*,HitscanData_t* = nullptr);
};
namespace penetration {
 struct PenetrationInput_t {Player *m_from{},*m_target{};vec3_t m_pos{};float m_damage{},m_damage_pen{};bool m_can_pen{};};
 struct PenetrationOutput_t {Player *m_target{};float m_damage{};int m_hitgroup{-1};bool m_pen{};};
 bool run(PenetrationInput_t* in,PenetrationOutput_t* out){
  ++traces;const int code=int(in->m_pos.x),index=code/10,point=code%10;
  if((scenario%7)==2 && point==1)return false;
  out->m_pen=((scenario+point)%2)!=0;if(out->m_pen&&!in->m_can_pen)return false;
  out->m_target=in->m_target;out->m_hitgroup=(g_cl.m_weapon_id==ZEUS?HITGROUP_GENERIC:index+1);
  if((scenario%7)==3&&point==1&&g_cl.m_weapon_id!=ZEUS)++out->m_hitgroup;
  out->m_damage=scenario==0?10.f:float((scenario*7+point*17+index*3)%130);
  return out->m_damage >= (out->m_pen?in->m_damage_pen:in->m_damage);
 }
}
'''
post = r'''
int main(){
 Player target,local;g_cl.m_local=&local;LagRecord record;record.m_player=&target;AimPlayer a;a.m_player=&target;
 g_menu.main.aimbot.minimal_damage.value=10;g_menu.main.aimbot.penetrate_minimal_damage.value=20;g_menu.main.aimbot.penetrate.value=1;
 a.m_hitboxes={{2,PREFER},{2,LETHAL},{2,LETHAL2},{2,NORMAL},{3,NORMAL}};
 int before_calls=0,after_calls=0;
 for(scenario=0;scenario<50;++scenario)for(int config=0;config<8;++config){
  g_cl.m_weapon_id=(config&1)?ZEUS:0;g_menu.main.aimbot.penetrate.value=(config&2)?1:0;g_menu.main.aimbot.minimal_damage_hp.value=(config&4)?1:0;
  vec3_t pos1{999,0,0},pos2=pos1;float dmg1=-1,dmg2=-1;int group1=-1,group2=-1;
  traces=setup_calls=0;bool r1=a.Baseline(pos1,dmg1,group1,&record);const int c1=traces,s1=setup_calls;
  traces=setup_calls=0;bool r2=a.GetBestAimPosition(pos2,dmg2,group2,&record);const int c2=traces,s2=setup_calls;
  assert(r1==r2&&pos1==pos2&&dmg1==dmg2&&group1==group2);assert(c2<=c1&&s2<=s1);before_calls+=c1;after_calls+=c2;
 }
 assert(after_calls<before_calls);scenario=0;g_cl.m_weapon_id=0;g_menu.main.aimbot.penetrate.value=1;g_menu.main.aimbot.minimal_damage_hp.value=0;
 vec3_t p1,p2;float d1{},d2{};int h1{},h2{};traces=0;a.Baseline(p1,d1,h1,&record);const int original=traces;traces=0;a.GetBestAimPosition(p2,d2,h2,&record);assert(original==15&&traces==6);
 record.cache_result=false;traces=0;assert(!a.GetBestAimPosition(p2,d2,h2,&record)&&traces==0);
}
'''
with tempfile.TemporaryDirectory(prefix='csgo-aimopt-') as tmp:
    path = Path(tmp) / 'compare.cpp'
    path.write_text(pre + before + after + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        out = Path(tmp) / 'compare'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', sys.argv[2], str(path), '-o', str(out)], check=True)
        subprocess.run([str(out)], check=True)
print('400 scenarios match the baseline; representative scan uses 6 traces instead of 15')
