#!/usr/bin/env python3
"""Compile actual impact matching and exercise simultaneous shot directions."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
source = (root / 'shots.cpp').read_text(encoding='utf-8')
impact = source[source.index('void Shots::OnImpact('):source.index('\nvoid Shots::Reset(')]
pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstring>
#include <deque>
#include <limits>
#include <vector>
#include "resolver_feedback.h"
#define HASH(x) x
struct vec3_t {float x{},y{},z{};vec3_t operator-(vec3_t b)const{return{x-b.x,y-b.y,z-b.z};}float dot(vec3_t b)const{return x*b.x+y*b.y+z*b.z;}float normalize(){float n=std::sqrt(dot(*this));if(n){x/=n;y/=n;z/=n;}return n;}};
struct Player {float spawn{1};int tick{64};float m_flSpawnTime(){return spawn;}int m_nTickBase(){return tick;}vec3_t GetShootPosition(){return{};}};
struct Value {float value{};int GetInt(){return static_cast<int>(value);}float GetFloat(){return value;}};
struct Keys {Value user{1},x{},y{},z{};Value* FindKey(const char* key){if(!std::strcmp(key,"userid"))return &user;if(!std::strcmp(key,"x"))return &x;if(!std::strcmp(key,"y"))return &y;return &z;}};
struct IGameEvent {Keys* m_keys{};};
struct Engine {int GetPlayerForUserID(int n){return n;}int GetLocalPlayer(){return 1;}};
struct EntityList {Player* target{};template<class T>T GetClientEntity(int){return static_cast<T>(target);}};
struct Globals {float m_realtime{1};};struct Csgo {Engine* m_engine{};EntityList* m_entlist{};Globals* m_globals{};} g_csgo;
struct Client {Player* m_local{};}g_cl;
struct Config {bool get(){return false;}};struct Menu {struct {struct {Config hitmarker3d;} misc;struct {Config impact_beams;} visuals;}main;}g_menu;
struct Markers {void impact(vec3_t,float){}};struct Visuals {Markers m_world_hitmarkers;}g_visuals;
struct ShotRecord {Player* m_target{};int m_target_index{};float m_target_spawn{},m_time{},m_lat{};vec3_t m_pos{},m_impact_pos{},m_aim_direction{};bool m_aim_direction_valid{};resolver_feedback::shot_state m_feedback;};
struct VisualImpact {VisualImpact(vec3_t,vec3_t,int){}};
namespace game {float TICKS_TO_TIME(int n){return n/64.f;}}
struct Shots {std::deque<ShotRecord>m_shots;std::vector<VisualImpact>m_vis_impacts;void OnImpact(IGameEvent*);};
'''
post = r'''
int main(){
 Player local,target;Engine engine;EntityList ents{&target};Globals globals;g_cl={&local};g_csgo={&engine,&ents,&globals};Keys keys;IGameEvent event{&keys};Shots shots;
 ShotRecord east;east.m_target=&target;east.m_target_index=2;east.m_target_spawn=1;east.m_time=1;east.m_aim_direction={1,0,0};east.m_aim_direction_valid=true;
 ShotRecord north=east;north.m_aim_direction={0,1,0};shots.m_shots={north,east};keys.x.value=500;shots.OnImpact(&event);
 assert(!shots.m_shots[0].m_feedback.impact && shots.m_shots[1].m_feedback.impact);
 keys.x.value=0;keys.y.value=500;shots.OnImpact(&event);assert(shots.m_shots[0].m_feedback.impact);
 // Round-trip arrival estimates distinguish successive similar shots.
 ShotRecord later=east;later.m_time=1.06f;later.m_lat=.1f;east.m_lat=.1f;local.tick=70;shots.m_shots={later,east};keys.x.value=500;keys.y.value=0;shots.OnImpact(&event);assert(!shots.m_shots[0].m_feedback.impact&&shots.m_shots[1].m_feedback.impact);local.tick=64;east.m_lat=0;
 // Wrong-direction events must not poison a pending record.
 shots.m_shots={east};keys.y.value=0;keys.x.value=-200;shots.OnImpact(&event);assert(!shots.m_shots[0].m_feedback.impact);
 keys.x.value=std::numeric_limits<float>::quiet_NaN();shots.OnImpact(&event);assert(!shots.m_shots[0].m_feedback.impact);
 // Nearby wall impacts remain eligible despite uncertain muzzle position.
 keys.x.value=-4;shots.OnImpact(&event);assert(shots.m_shots[0].m_feedback.impact);
 // Legacy/no aim direction retains time matching and stale targets stay unmatched.
 east.m_aim_direction_valid=false;shots.m_shots={east};keys.x.value=-200;shots.OnImpact(&event);assert(shots.m_shots[0].m_feedback.impact);
 shots.m_shots={east};target.spawn=2;shots.OnImpact(&event);assert(!shots.m_shots[0].m_feedback.impact);
}
'''
with tempfile.TemporaryDirectory(prefix='shot-impact-') as tmp:
    cpp = Path(tmp) / 'test.cpp'
    cpp.write_text(pre + impact + post)
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(cpp), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('impact direction matching and invalid event handling passed')
