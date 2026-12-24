#!/usr/bin/env python3
"""Exercise actual shot tracking and miss processing against deterministic events."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
source = (root / 'shots.cpp').read_text(encoding='utf-8')
fire = source[source.index('void Shots::OnShotFire('):source.index('\nvoid Shots::OnImpact(')]
process = source[source.index('void Shots::Process('):source.index('\nvoid Shots::OnHurt(')]
pre = r'''
#include <array>
#include <cassert>
#include <cmath>
#include <deque>
#include <memory>
#include <string>
#include <vector>
#include "hitscan_math.h"
#include "resolver_feedback.h"
#include "adaptive_resolver.h"
constexpr int HITGROUP_HEAD=1,CS_MASK_SHOOT=1,CONTENTS_HITBOX=2;
struct vec3_t {float x{},y{},z{}; vec3_t operator-(vec3_t b)const{return{x-b.x,y-b.y,z-b.z};} vec3_t operator+(vec3_t b)const{return{x+b.x,y+b.y,z+b.z};} vec3_t operator*(float n)const{return{x*n,y*n,z*n};} float length()const{return std::sqrt(x*x+y*y+z*z);} float normalize(){float n=length();if(n){x/=n;y/=n;z/=n;}return n;}};
struct Player {bool active{true},sleeping{}; int index(){return 1;} float m_flSpawnTime(){return 1.f;} bool alive(){return active;} bool dormant(){return sleeping;} int m_nTickBase(){return 64;} vec3_t GetShootPosition(){return{};}};
namespace Resolver {enum Modes {RESOLVE_BODY=1,RESOLVE_AIR=2};}
struct LagRecord {Player* m_player{};bool m_setup{true};int m_resolver_hypothesis{},m_resolver_context{},m_mode{};struct{float y{};}m_eye_angles;float m_body{},m_network_yaw{},m_sim_time{};bool cache_ok{true};bool cache(){return cache_ok;}};
struct State : adaptive_resolver::state {int calls{};void add_feedback(unsigned ticket,int movement,int candidate,float yaw,float body,float network,float time,bool hit){++calls;adaptive_resolver::state::add_feedback(ticket,movement,candidate,yaw,body,network,time,hit);}};
struct AimPlayer {Player* m_player{};unsigned m_resolver_epoch{},m_resolver_ticket{};int m_shots{},m_body_index{},m_missed_shots{};hitscan_math::head_miss_fallback m_head_miss{};State m_resolver_state{};std::deque<float> m_prefer_air,m_prefer_stand;};
struct Aimbot {std::array<AimPlayer,64> m_players;} g_aimbot;
struct WeaponInfo {float m_range{1000};};struct Client {Player* m_local{};WeaponInfo* m_weapon_info{};float m_latency{};} g_cl;
struct ShotRecord {Player* m_target{};std::shared_ptr<LagRecord> m_record;int m_target_index{};unsigned m_resolver_epoch{},m_resolver_ticket{};int m_aimed_hitgroup{};float m_target_spawn{},m_range{8192},m_time{},m_lat{},m_damage{};vec3_t m_pos{},m_impact_pos{};std::string m_log_target_name;float m_log_fire_time{};bool m_log_waiting{};resolver_feedback::shot_state m_feedback;};
std::string resolver_player_name(int){return "target";}
struct Globals {float m_realtime{1};};struct EntityList {Player* target{};template<typename T>T GetClientEntity(int){return target;}};
struct Ray {Ray(vec3_t,vec3_t){}};struct CGameTrace {Player* m_entity{};vec3_t m_endpos{};int m_hitgroup{};};
struct EngineTrace {bool hit{};float distance{10.f};Player* target{};void ClipRayToEntity(Ray,int,Player*,CGameTrace* t){if(hit){t->m_entity=target;t->m_hitgroup=HITGROUP_HEAD;t->m_endpos={distance,0,0};}}};
struct Csgo {Globals* m_globals{};EntityList* m_entlist{};EngineTrace* m_engine_trace{};} g_csgo;
struct Config {int value{};int get(){return value;}};struct Menu {struct {struct {Config mode;} config;} main;} g_menu;
struct BackupRecord {void store(Player*){}void restore(Player*){}};
namespace game {float TICKS_TO_TIME(int n){return n/64.f;}}
struct Shots {std::deque<ShotRecord> m_shots;std::vector<std::string> logs;void OnShotFire(Player*,float,int,LagRecord*);void Process();void LogShot(const ShotRecord&,const char* outcome,const std::string& detail){logs.push_back(std::string(outcome)+" "+detail);}};
'''
post = r'''
int main(){
 Player local,target;WeaponInfo weapon;Globals globals;EntityList entities;EngineTrace trace;
 g_cl={&local,&weapon,0};g_csgo={&globals,&entities,&trace};entities.target=&target;trace.target=&target;
 auto& data=g_aimbot.m_players[0];data.m_player=&target;LagRecord record;record.m_player=&target;Shots shots;
 auto impact=[&](){auto& s=shots.m_shots.front();s.m_impact_pos={50,0,0};assert(s.m_feedback.note_impact(0));};
 shots.OnShotFire(&target,50,HITGROUP_HEAD,&record);impact();shots.Process();assert(data.m_head_miss.pending()&&data.m_resolver_state.calls==0);
 const unsigned first=data.m_head_miss.ticket;data.m_head_miss.hurt(first);assert(!data.m_head_miss.pending());
 shots.OnShotFire(&target,50,HITGROUP_HEAD,&record);impact();shots.Process();assert(data.m_head_miss.pending());
 shots.OnShotFire(&target,30,2,&record);assert(!data.m_head_miss.pending());impact();shots.Process();assert(!data.m_head_miss.pending());
 shots.OnShotFire(&target,50,HITGROUP_HEAD,&record);impact();shots.m_shots.front().m_feedback.note_hurt();shots.Process();assert(!data.m_head_miss.pending());
 shots.OnShotFire(&target,50,HITGROUP_HEAD,&record);impact();g_menu.main.config.mode.value=1;shots.Process();assert(data.m_head_miss.pending());data.m_head_miss.consume();
 g_menu.main.config.mode.value=0;trace.hit=true;shots.OnShotFire(&target,50,HITGROUP_HEAD,&record);impact();shots.Process();assert(data.m_head_miss.pending()&&data.m_resolver_state.calls==1&&data.m_missed_shots==1);
 data.m_head_miss.consume();shots.OnShotFire(&target,50,HITGROUP_HEAD,&record);impact();target.sleeping=true;shots.Process();assert(!data.m_head_miss.pending());target.sleeping=false;
 shots.OnShotFire(&target,50,HITGROUP_HEAD,&record);assert(shots.m_shots.front().m_feedback.note_impact(0));shots.Process();assert(!data.m_head_miss.pending());
 // No impact is reported as pending once; a later impact is still processed.
 shots.OnShotFire(&target,50,HITGROUP_HEAD,&record);auto& delayed=shots.m_shots.front();globals.m_realtime=2.f;const auto count=shots.logs.size();shots.Process();assert(shots.logs.size()==count+1&&shots.logs.back().find("pending")!=std::string::npos);shots.Process();assert(shots.logs.size()==count+1);delayed.m_impact_pos={50,0,0};assert(delayed.m_feedback.note_impact(2.f));globals.m_realtime=2.3f;shots.Process();assert(shots.logs.back().find("possible resolver / pose")!=std::string::npos);
 trace.distance=60.f;shots.OnShotFire(&target,50,HITGROUP_HEAD,&record);impact();shots.Process();assert(shots.logs.back().find("possible obstruction")!=std::string::npos);
 trace.hit=false;shots.OnShotFire(&target,50,HITGROUP_HEAD,&record);impact();shots.Process();assert(shots.logs.back().find("spread, pose or obstruction")!=std::string::npos);
 // Actual miss processing must change the real resolver after earlier hits.
 data.m_resolver_state.clear();data.m_resolver_ticket=10;record.m_sim_time=50.f;record.m_network_yaw=70.f;record.m_body=0.f;record.m_eye_angles.y=0.f;record.m_resolver_context=adaptive_resolver::standing;record.m_resolver_hypothesis=adaptive_resolver::body;trace.hit=true;trace.distance=10.f;
 data.m_resolver_state.add_feedback(8,adaptive_resolver::standing,adaptive_resolver::body,0.f,0.f,70.f,50.f,true);
 data.m_resolver_state.add_feedback(9,adaptive_resolver::standing,adaptive_resolver::body,0.f,0.f,70.f,50.f,true);
 shots.OnShotFire(&target,50,HITGROUP_HEAD,&record);impact();shots.Process();
 shots.OnShotFire(&target,50,HITGROUP_HEAD,&record);impact();shots.Process();
 adaptive_resolver::sample check{50.f,70.f,0.f,0.f,0.f,0.f,true,false,false};assert(adaptive_resolver::distance(data.m_resolver_state.choose(check,false).yaw,0.f)>12.f);
}
'''
with tempfile.TemporaryDirectory(prefix='head-miss-') as tmp:
    src = Path(tmp) / 'test.cpp'
    src.write_text(pre + fire + process + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(src), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('head miss fallback, late hurt, target state, and resolver feedback passed')
