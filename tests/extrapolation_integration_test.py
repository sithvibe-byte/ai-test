#!/usr/bin/env python3
"""Exercise actual extrapolation and predicted animation reconstruction with mock traces."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/extrapolation_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
source = (root / 'lagcomp.cpp').read_text(encoding='utf-8')
start = source.index('void LagCompensation::PlayerMove(')
move = source[start:source.index('\nvoid LagCompensation::AirAccelerate(', start)]
start = source.index('void LagCompensation::PredictAnimations(')
animations = source[start:]
pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <vector>
#include "animation_reconstruction.h"
constexpr int FL_ONGROUND=1,CONTENTS_SOLID=2;
struct vec3_t {float x{},y{},z{};vec3_t operator+(vec3_t v)const{return{x+v.x,y+v.y,z+v.z};}vec3_t operator-(vec3_t v)const{return{x-v.x,y-v.y,z-v.z};}vec3_t operator*(float n)const{return{x*n,y*n,z*n};}vec3_t& operator-=(vec3_t v){x-=v.x;y-=v.y;z-=v.z;return *this;}float dot(vec3_t v)const{return x*v.x+y*v.y+z*v.z;}float length()const{return std::sqrt(dot(*this));}};
struct ang_t {float x{},y{},z{};};struct Layer{float m_cycle{},m_weight{};};using C_AnimationLayer=Layer;
struct CCSGOPlayerAnimState {int m_frame{};};
struct Player {int flags{4},eflags{16};vec3_t origin{9,8,7},abs_origin{9,8,7},velocity{2,3,4},abs_velocity{2,3,4};ang_t angles{};float poses[24]{};Layer layers[13]{};
 int& m_fFlags(){return flags;}int& m_iEFlags(){return eflags;}vec3_t& m_vecOrigin(){return origin;}vec3_t& m_vecVelocity(){return velocity;}vec3_t& m_vecAbsVelocity(){return abs_velocity;}vec3_t GetAbsOrigin(){return abs_origin;}ang_t GetAbsAngles(){return angles;}
 void SetAbsOrigin(vec3_t v){abs_origin=v;}void SetAbsAngles(ang_t a){angles=a;}void GetPoseParameters(float* out){std::copy(poses,poses+24,out);}void SetPoseParameters(float* in){std::copy(in,in+24,poses);}void GetAnimLayers(Layer* out){std::copy(layers,layers+13,out);}void SetAnimLayers(Layer* in){std::copy(in,in+13,layers);}};
struct LagRecord {Player* m_player{};vec3_t m_pred_origin{},m_pred_velocity{},m_mins{-1,-1,-1},m_maxs{1,1,1};int m_pred_flags{};float m_pred_time{10};ang_t m_eye_angles{},m_abs_ang{};Layer m_layers[13]{};float m_poses[24]{};};
struct Ray {vec3_t start,end,mins,maxs;Ray(vec3_t a,vec3_t b,vec3_t c,vec3_t d):start(a),end(b),mins(c),maxs(d){}};
struct CGameTrace{float m_fraction{};vec3_t m_endpos{};struct{vec3_t m_normal{};}m_plane;};struct CTraceFilterWorldOnly{};
struct TracePlan{float fraction;vec3_t end,normal;};struct EngineTrace{std::vector<TracePlan> plan;std::vector<Ray> rays;void TraceRay(Ray r,int mask,CTraceFilterWorldOnly* filter,CGameTrace* out){assert(mask==CONTENTS_SOLID&&filter&&r.mins.x==-1&&r.maxs.x==1&&rays.size()<plan.size());auto p=plan[rays.size()];rays.push_back(r);out->m_fraction=p.fraction;out->m_endpos=p.end;out->m_plane.m_normal=p.normal;}};
struct Globals{float m_interval{.1f},m_curtime{4},m_frametime{.01f};int m_frame{10};};struct Csgo{Globals globals;Globals* m_globals{&globals};EngineTrace trace;EngineTrace* m_engine_trace{&trace};}g_csgo;
struct Config{bool get(){return false;}};struct Menu{struct{struct{Config correct;}aimbot;}main;}g_menu;
struct Resolver{bool ShouldOverride(Player*){return false;}void ResolveAngles(Player*,LagRecord*){assert(false);}}g_resolver;
Player* animated_player{};namespace game{void UpdateAnimationState(CCSGOPlayerAnimState*,ang_t){assert(animation_reconstruction::historical_active());animated_player->layers[4]={.2f,.6f};animated_player->poses[0]=33;}}
struct LagCompensation{void PlayerMove(LagRecord*);void PredictAnimations(CCSGOPlayerAnimState*,LagRecord*);};
'''
post = r'''
int main(){LagCompensation lc;LagRecord record;auto& trace=g_csgo.trace;
 // Empty ground probe stays airborne even if its unused normal points up.
 record.m_pred_flags=FL_ONGROUND|8;record.m_pred_velocity={10,0,0};record.m_layers[4]={.4f,.8f};
 trace.plan={{1,{1,0,0},{}},{1,{1,0,-2},{0,0,1}}};lc.PlayerMove(&record);
 assert(record.m_pred_origin.x==1&&record.m_pred_flags==8&&record.m_layers[4].m_weight==.8f&&trace.rays.size()==2);
 // A steep hit does not establish ground.
 trace.rays.clear();record.m_pred_velocity={0,0,0};record.m_pred_flags=FL_ONGROUND|8;
 trace.plan={{1,{1,0,0},{}},{.5f,{1,0,-1},{0,0,.5f}}};lc.PlayerMove(&record);
 assert(record.m_pred_flags==8&&record.m_layers[4].m_cycle==.4f);
 trace.rays.clear();trace.plan={{1,{1,0,0},{}},{.5f,{1,0,-1},{0,0,.7f}}};lc.PlayerMove(&record);assert(record.m_pred_flags==8&&record.m_layers[4].m_weight==.8f);
 // A walkable hit marks ground, clears only layer 4, and leaves other flags and layers intact.
 trace.rays.clear();record.m_layers[3]={.3f,.7f};trace.plan={{1,{1,0,0},{}},{.5f,{1,0,-1},{0,0,.8f}}};lc.PlayerMove(&record);
 assert(record.m_pred_flags==(8|FL_ONGROUND)&&record.m_layers[4].m_cycle==0&&record.m_layers[4].m_weight==0&&record.m_layers[3].m_weight==.7f);
 // Collision with no velocity requires no repeated zero-length movement trace.
 trace.rays.clear();record.m_layers[4]={.4f,.8f};trace.plan={{0,{1,0,0},{1,0,0}},{1,{1,0,-2},{}}};lc.PlayerMove(&record);
 assert(trace.rays.size()==2&&record.m_pred_flags==8&&record.m_layers[4].m_weight==.8f);
 // A real wall hit slides using only the remaining tick time.
 trace.rays.clear();record.m_pred_origin={0,0,0};record.m_pred_velocity={10,10,0};
 trace.plan={{.5f,{.5f,.5f,0},{-1,0,0}},{1,{.5f,1,0},{}},{.5f,{.5f,1,-1},{0,0,1}}};lc.PlayerMove(&record);
 assert(trace.rays.size()==3&&std::fabs(trace.rays[1].end.y-1.f)<.0001f&&record.m_pred_origin.y==1&&record.m_pred_velocity.x==0&&record.m_pred_velocity.y==10);
 // A second collision removes velocity into its plane before the final movement trace.
 trace.rays.clear();record.m_pred_origin={0,0,0};record.m_pred_velocity={10,10,10};
 trace.plan={{.5f,{.5f,.5f,.5f},{-1,0,0}},{.5f,{.5f,.75f,.75f},{0,-1,0}},{1,{.5f,.75f,1.25f},{}},{1,{.5f,.75f,-.75f},{}}};lc.PlayerMove(&record);
 assert(trace.rays.size()==4&&record.m_pred_velocity.x==0&&record.m_pred_velocity.y==0&&record.m_pred_velocity.z==10&&record.m_pred_origin.z==1.25f);
 // Animation reconstruction must retain the requested predicted reset while restoring live layers.
 Player player;player.layers[4]={.9f,.9f};player.poses[0]=5;record.m_player=&player;record.m_pred_flags=FL_ONGROUND;record.m_layers[4]={0,0};animated_player=&player;CCSGOPlayerAnimState state{12};
 lc.PredictAnimations(&state,&record);assert(record.m_layers[4].m_cycle==0&&record.m_layers[4].m_weight==0&&record.m_poses[0]==33);
 assert(player.layers[4].m_cycle==.9f&&player.layers[4].m_weight==.9f&&player.poses[0]==5&&player.flags==4&&player.origin.x==9);
 record.m_pred_flags=0;lc.PredictAnimations(&state,&record);assert(record.m_layers[4].m_cycle==.2f&&record.m_layers[4].m_weight==.6f&&player.layers[4].m_weight==.9f);
}
'''
with tempfile.TemporaryDirectory(prefix='extrapolation-') as tmp:
    src = Path(tmp) / 'test.cpp'
    src.write_text(pre + move + animations + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Wno-unused-variable', '-Werror', '-I', str(root), str(src), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('collision sliding, ground detection and predicted animation isolation passed')
