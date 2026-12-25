#!/usr/bin/env python3
"""Compare target scans and record installation before and after pruning."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 3:
    raise SystemExit('Usage: scan_pruning_integration_test.py <baseline-aimbot.cpp> <patched-upstream>')
before = Path(sys.argv[1]).read_text(encoding='utf-8')
after = (Path(sys.argv[2]) / 'aimbot.cpp').read_text(encoding='utf-8')
def extract(source, start, end):
    return source[source.index(start):source.index(end, source.index(start))]
old_find = extract(before, 'void Aimbot::find( )', '\nbool Aimbot::CheckHitchance(').replace('Aimbot::find( )', 'Aimbot::Baseline( )', 1)
new_find = extract(after, 'void Aimbot::find( )', '\nbool Aimbot::CheckHitchance(')
select = extract(after, 'bool Aimbot::SelectTarget(', '\nvoid Aimbot::apply(')
pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <deque>
#include <limits>
#include <memory>
#include <vector>
#include "hitscan_math.h"
#include "feature_helpers.h"
constexpr int ZEUS=100,AUG=101,SG553=102,WEAPONTYPE_SNIPER_RIFLE=99,REVOLVER=103,IN_JUMP=1,IN_ATTACK=2,IN_ATTACK2=4;
struct vec3_t {float x{},y{},z{};vec3_t operator-(vec3_t b)const{return{x-b.x,y-b.y,z-b.z};}float length()const{return std::sqrt(x*x+y*y+z*z);}bool operator==(vec3_t b)const{return x==b.x&&y==b.y&&z==b.z;}};
struct ang_t {float x{},y{},z{};};
struct Player {int hp{100},pose{};bool m_bIsScoped(){return false;}int m_iHealth(){return hp;}vec3_t m_vecOrigin(){return{};}};
int scan_count{},scenario{};std::vector<int> cache_sequence;std::vector<Player*> players;
struct LagRecord {Player* m_player{};bool m_setup{true},cache_ok{true};int m_lag{},tag{};vec3_t m_pred_origin{};bool cache(){cache_sequence.push_back(tag);m_player->pose=tag;return cache_ok;}};
struct HitscanData_t {bool m_can_pen{};float m_direct_threshold{},m_penetration_threshold{};};
struct AimPlayer {hitscan_math::head_miss_fallback m_head_miss{};Player* m_player{};std::deque<std::shared_ptr<LagRecord>>m_records;std::vector<int>m_hitboxes;LagRecord* predicted{};bool empty{};
 void SetupHitboxes(LagRecord*,bool,bool){m_hitboxes.clear();if(!empty)m_hitboxes.push_back(1);}
 bool GetBestAimPosition(vec3_t& pos,float& damage,int& hitgroup,LagRecord* record,HitscanData_t* scan){
  if(!record||!record->m_setup||!m_player||record->m_player!=m_player)return false;
  if(!record->cache())return false;
  ++scan_count;int other_poses=0;for(auto* p:players)other_poses+=p->pose;
  if((record->tag+scenario)%7==0)return false;
  pos={record->m_pred_origin.x,float(record->tag%3),record->m_pred_origin.z};damage=float(10+(record->tag*3+other_poses+scenario)%80);hitgroup=1;scan->m_direct_threshold=damage;return true;
 }
};
struct Config {float value{};int get(){return int(value);}};
struct Menu {struct {struct {Config lagfix,zeusbot,hitchance,zoom,body_preference,selection,fov,fov_amount;}aimbot;struct {Config mode;}config;}main;}g_menu;
struct Cmd {int m_buttons{};};struct Client {int m_weapon_id{},m_weapon_type{},m_buttons{};vec3_t m_shoot_pos{};ang_t m_view_angles{};Player* m_local{};Cmd* m_cmd{};}g_cl;
struct LagComp {LagRecord* StartPrediction(AimPlayer* p){return p->predicted;}}g_lagcomp;
struct Resolver {LagRecord* FindIdealRecord(AimPlayer* p){return p->m_records.front().get();}LagRecord* FindLastRecord(AimPlayer* p){return p->m_records.size()>1?p->m_records.back().get():nullptr;}}g_resolver;
namespace math {void VectorAngles(vec3_t p,ang_t& out){out={p.x,p.y,p.z};}float GetFOV(ang_t,vec3_t,vec3_t aim){return std::fabs(aim.x);}}
struct Aimbot {
 unsigned m_body_preference_shots{};std::vector<AimPlayer*>m_targets;Player* m_target{};vec3_t m_aim{};float m_damage{};int m_hitgroup{};LagRecord* m_record{};ang_t m_angle{};bool m_stop{},m_best_lethal{};
 float m_best_dist{std::numeric_limits<float>::max()},m_best_fov{181},m_best_damage{},m_best_lag{std::numeric_limits<float>::max()},m_best_height{std::numeric_limits<float>::max()};int m_best_hp{101};
 bool CanImproveRecord(LagRecord*)const;bool SelectTarget(LagRecord*,const vec3_t&,float);bool CheckHitchance(Player*,ang_t,int,const HitscanData_t&){return true;}void find();void Baseline();
};
'''
post = r'''
int main(){
 Player local;Cmd cmd;g_cl.m_local=&local;g_cl.m_cmd=&cmd;
 int saved_scans=0,original_scans=0;
 for(scenario=0;scenario<72;++scenario)for(int mode=0;mode<6;++mode){
  std::array<Player,5> pool{};std::array<AimPlayer,5> targets{};players.clear();
  Aimbot oldbot,newbot;
  for(int i=0;i<5;++i){
   pool[i].hp=100-((scenario*7+i*13)%80);players.push_back(&pool[i]);targets[i].m_player=&pool[i];targets[i].empty=(scenario%17==0&&i==2);
   for(int j=0;j<2;++j){auto r=std::make_shared<LagRecord>();r->m_player=(scenario%29==0&&i==4&&j==0)?nullptr:&pool[i];r->tag=i*2+j+1;r->m_lag=(scenario+i+j)%8;r->m_pred_origin={float(10+i*5-j*3),0,float(i-j*2)};r->m_setup=(scenario%19!=0||i!=3||j!=0);r->cache_ok=(scenario%23!=0||i!=1||j!=1);targets[i].m_records.push_back(r);}
   if(scenario%4==0&&i%2==0)targets[i].predicted=targets[i].m_records.back().get();
   oldbot.m_targets.push_back(&targets[i]);newbot.m_targets.push_back(&targets[i]);
  }
  g_menu.main.aimbot.selection.value=float(mode);g_menu.main.aimbot.lagfix.value=scenario%4==0;g_menu.main.aimbot.fov.value=scenario%3==0;g_menu.main.aimbot.fov_amount.value=24;
  scan_count=0;cache_sequence.clear();cmd.m_buttons=0;oldbot.Baseline();const int old_count=scan_count,old_buttons=cmd.m_buttons;auto old_cache=cache_sequence;int old_pose[5];for(int i=0;i<5;++i){old_pose[i]=pool[i].pose;pool[i].pose=0;}
  scan_count=0;cache_sequence.clear();cmd.m_buttons=0;newbot.find();const int new_count=scan_count;
  assert(oldbot.m_target==newbot.m_target&&oldbot.m_record==newbot.m_record&&oldbot.m_aim==newbot.m_aim&&oldbot.m_damage==newbot.m_damage&&oldbot.m_hitgroup==newbot.m_hitgroup&&old_buttons==cmd.m_buttons);
  assert(oldbot.m_best_dist==newbot.m_best_dist&&oldbot.m_best_fov==newbot.m_best_fov&&oldbot.m_best_damage==newbot.m_best_damage&&oldbot.m_best_lag==newbot.m_best_lag&&oldbot.m_best_height==newbot.m_best_height&&oldbot.m_best_hp==newbot.m_best_hp);
  assert(old_cache==cache_sequence);for(int i=0;i<5;++i)assert(old_pose[i]==pool[i].pose);
  assert(new_count<=old_count);if(mode==1||mode==2)assert(new_count==old_count);original_scans+=old_count;saved_scans+=old_count-new_count;
 }
 assert(saved_scans>500);std::printf("432 scenarios match; %d of %d record scans avoided\n",saved_scans,original_scans);
}
'''
with tempfile.TemporaryDirectory(prefix='scan-pruning-') as temp:
    cpp = Path(temp) / 'test.cpp'
    cpp.write_text('#include <array>\n#include <cstdio>\n' + pre + old_find + new_find + select + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(temp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', sys.argv[2], str(cpp), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
