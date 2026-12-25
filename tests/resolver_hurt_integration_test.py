#!/usr/bin/env python3
"""Exercise actual hurt-event matching and late resolver-log correction."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
source = (root / 'shots.cpp').read_text(encoding='utf-8')
hurt = source[source.index('void Shots::OnHurt('):]
pre = r'''
#include <array>
#include <cassert>
#include <cmath>
#include <cstring>
#include <deque>
#include <memory>
#include <string>
#include <vector>
#include "hitscan_math.h"
#include "resolver_feedback.h"
#include <tinyformat.h>
#define XOR(x) x
#define HASH(x) x
constexpr int HITGROUP_GENERIC=0,HITGROUP_HEAD=1;
struct vec3_t {float x{},y{},z{};};
struct Value {int value{};int GetInt(){return value;}};
struct Keys {Value attacker{1},victim{2},group{1},damage{40},health{60};Value* FindKey(const char* key){if(!std::strcmp(key,"attacker"))return &attacker;if(!std::strcmp(key,"userid"))return &victim;if(!std::strcmp(key,"hitgroup"))return &group;if(!std::strcmp(key,"dmg_health"))return &damage;return &health;}};
struct IGameEvent {Keys* m_keys{};};
struct Player {float spawn{1};int tick{64};float m_flSpawnTime(){return spawn;}int m_nTickBase(){return tick;}vec3_t m_vecOrigin(){return{};}};
struct player_info_t {char m_name[128]{};};
struct Engine {int GetPlayerForUserID(int x){return x;}int GetLocalPlayer(){return 1;}bool GetPlayerInfo(int,player_info_t* p){std::strcpy(p->m_name,"target");return true;}};
struct EntityList {Player* target{};template<typename T>T GetClientEntity(int){return target;}};
struct Globals {float m_curtime{1},m_realtime{1};};struct Sound {void EmitAmbientSound(const char*,float){}};
struct Csgo {Engine* m_engine{};EntityList* m_entlist{};Globals* m_globals{};Sound* m_sound{};} g_csgo;
struct Client {Player* m_local{};}g_cl;
struct Config {bool get(int=0){return false;}};struct Menu {struct {struct {Config hitmarker,hitmarker3d,notifications;}misc;}main;}g_menu;
struct Markers {void hurt(vec3_t,float){}};struct Visuals {float m_hit_duration{},m_hit_start{},m_hit_end{};Markers m_world_hitmarkers;}g_visuals;
struct Notify {void add(const std::string&){}}g_notify;
namespace Resolver {enum Modes {RESOLVE_BODY=1,RESOLVE_AIR=2};}
struct LagRecord {int m_mode{},m_resolver_hypothesis{},m_resolver_context{};struct {float y{};} m_eye_angles;float m_body{},m_network_yaw{},m_sim_time{};};
struct State {int add{},removed{};void add_feedback(unsigned,int,int,float,float,float,float,bool){++add;}void remove_feedback(unsigned){++removed;}};
struct AimPlayer {Player* m_player{};unsigned m_resolver_epoch{};int m_body_index{},m_missed_shots{};hitscan_math::head_miss_fallback m_head_miss;State m_resolver_state;std::deque<float>m_prefer_air,m_prefer_stand;};
struct Aimbot {std::array<AimPlayer,64>m_players;}g_aimbot;
struct ShotRecord {Player* m_target{};int m_target_index{};float m_target_spawn{},m_time{},m_lat{},m_damage{100.f};unsigned m_resolver_epoch{},m_resolver_ticket{};bool m_log_waiting{};std::shared_ptr<LagRecord>m_record;resolver_feedback::shot_state m_feedback;};
struct VisualImpact {int m_tickbase{};bool m_hit_player{};};
namespace game {float TICKS_TO_TIME(int tick){return tick/64.f;}}
struct Shots {std::array<std::string,8>m_groups{"body","head","chest","stomach","left arm","right arm","left leg","right leg"};std::deque<ShotRecord>m_shots;std::vector<VisualImpact>m_vis_impacts;std::vector<std::string>logs;void OnHurt(IGameEvent*);void LogShot(const ShotRecord&,const char* outcome,const std::string& detail){logs.push_back(std::string(outcome)+" "+detail);}};
'''
post = r'''
int main(){
 Player local,target;Engine engine;EntityList entities{&target};Globals globals;Sound sound;g_cl={&local};g_csgo={&engine,&entities,&globals,&sound};auto& data=g_aimbot.m_players[1];data.m_player=&target;
 Shots shots;ShotRecord shot;shot.m_target=&target;shot.m_target_index=2;shot.m_target_spawn=1;shot.m_time=1;shot.m_resolver_ticket=1;shot.m_record=std::make_shared<LagRecord>();shots.m_shots.push_front(shot);
 Keys keys;IGameEvent evt{&keys};shots.OnHurt(&evt);assert(shots.logs.size()==1&&shots.logs.back().find("hit head for 40")!=std::string::npos&&shots.logs.back().find("predicted 100")!=std::string::npos);assert(data.m_resolver_state.add==1);
 shots.OnHurt(&evt);assert(shots.logs.size()==1);
 shot.m_resolver_ticket=2;shot.m_feedback.processed=true;shot.m_feedback.counted=true;data.m_missed_shots=1;shots.m_shots.push_front(shot);keys.group.value=2;shots.OnHurt(&evt);
 assert(shots.logs.size()==2&&shots.logs.back().find("late hit chest for 40")!=std::string::npos);assert(data.m_resolver_state.removed==1&&data.m_missed_shots==0&&data.m_resolver_state.add==1);
 ShotRecord next;next.m_target=&target;next.m_target_index=2;next.m_target_spawn=1;next.m_time=1;next.m_resolver_ticket=3;next.m_damage=75;next.m_record=std::make_shared<LagRecord>();shots.m_shots.push_front(next);keys.damage.value=75;shots.OnHurt(&evt);
 assert(shots.logs.back().find("chest for 75")!=std::string::npos&&shots.logs.back().find("predicted 75")!=std::string::npos);
}
'''
with tempfile.TemporaryDirectory(prefix='resolver-hurt-') as temp:
    cpp = Path(temp) / 'test.cpp'
    cpp.write_text(pre + hurt + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(temp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-isystem', str(root), str(cpp), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('hit matching and late miss correction log passed')
