#!/usr/bin/env python3
"""Exercise the actual historical animation update against a live render cache."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/animation_state_isolation_integration_test.py <patched-upstream>')
root = Path(sys.argv[1])
source = (root / 'aimbot.cpp').read_text(encoding='utf-8')
start = source.index('void AimPlayer::UpdateAnimations(')
method = source[start:source.index('\nvoid AimPlayer::OnNetUpdate(', start)]
pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <deque>
#include <memory>
#include "animation_reconstruction.h"
#include "bone_cache_isolation.h"
#include "feature_helpers.h"
using ulong_t = std::uint32_t;
constexpr int FL_ONGROUND=1;
struct vec3_t {float x{},y{},z{};vec3_t operator-(vec3_t v)const{return{x-v.x,y-v.y,z-v.z};}vec3_t operator+(vec3_t v)const{return{x+v.x,y+v.y,z+v.z};}vec3_t operator*(float n)const{return{x*n,y*n,z*n};}vec3_t operator/(float n)const{return{x/n,y/n,z/n};}float length()const{return std::sqrt(x*x+y*y+z*z);}};
struct ang_t{float x{},y{},z{};};struct BoneArray{int value{};};struct C_AnimationLayer{float m_weight{},m_playback_rate{};};struct CCSGOPlayerAnimState{int m_frame{};};
struct Cache{BoneArray* m_pCachedBones{};int m_CachedBoneCount{};};struct Accessor{BoneArray* m_pBones{};int m_ReadableBones{},m_WritableBones{};};
struct Player {
 CCSGOPlayerAnimState state{5};BoneArray live[2]{{1},{2}},other[2]{{8},{9}};Cache cache{live,2};Accessor accessor{live,3,4};
 ulong_t counter{7};float setup_time{3.f},spawn{1.f},duck{},body{};int flags{1},eflags{123},invalidations{};vec3_t origin{10,0,0},abs_origin{11,0,0},velocity{1,0,0},abs_velocity{2,0,0};ang_t eye{},abs_angles{};float poses[24]{};C_AnimationLayer layers[13]{};
 CCSGOPlayerAnimState* m_PlayerAnimState(){return &state;}float m_flSpawnTime(){return spawn;}int index(){return 2;}
 Cache& m_BoneCache(){return cache;}Accessor& m_BoneAccessor(){return accessor;}ulong_t& m_iMostRecentModelBoneCounter(){return counter;}float& m_flLastBoneSetupTime(){return setup_time;}
 vec3_t& m_vecOrigin(){return origin;}vec3_t GetAbsOrigin(){return abs_origin;}vec3_t& m_vecVelocity(){return velocity;}vec3_t& m_vecAbsVelocity(){return abs_velocity;}int& m_fFlags(){return flags;}float& m_flDuckAmount(){return duck;}float& m_flLowerBodyYawTarget(){return body;}ang_t& m_angEyeAngles(){return eye;}ang_t GetAbsAngles(){return abs_angles;}int& m_iEFlags(){return eflags;}
 void GetPoseParameters(float* out){std::copy(poses,poses+24,out);}void GetAnimLayers(C_AnimationLayer* out){std::copy(layers,layers+13,out);}void SetPoseParameters(float* in){std::copy(in,in+24,poses);}void SetAnimLayers(C_AnimationLayer* in){std::copy(in,in+13,layers);}void SetAbsOrigin(vec3_t x){abs_origin=x;}void SetAbsAngles(ang_t x){abs_angles=x;}void InvalidateBoneCache(){++invalidations;}
};
struct LagRecord {int m_lag{1},m_flags{1},m_mode{};bool m_fake_walk{};float m_anim_time{1},m_body{},m_duck{},m_sim_time{1};vec3_t m_origin{50,0,0},m_velocity{3,0,0},m_anim_velocity{};ang_t m_eye_angles{},m_abs_ang{};C_AnimationLayer m_layers[13]{};float m_poses[24]{};bool dormant(){return false;}};
struct AnimationBackup_t {vec3_t m_origin,m_abs_origin,m_velocity,m_abs_velocity;int m_flags{},m_eflags{};float m_duck{},m_body{};ang_t m_eye_angles,m_abs_angles;float m_poses[24]{};C_AnimationLayer m_layers[13]{};};
struct Globals {float m_curtime{10},m_frametime{.02f},m_interval{1.f/64.f};int m_frame{5};};struct Csgo {Globals globals;Globals* m_globals{&globals};}g_csgo;
struct Config {bool value{};bool get(){return value;}};struct Menu {struct {struct {Config correct;} aimbot;} main;}g_menu;
struct Resolver {int observations{};void ObserveNetworkRecord(Player*,LagRecord*){++observations;}enum Modes {RESOLVE_NONE};bool PrepareMovementFootYaw(Player*,LagRecord*){return false;}bool ShouldOverride(Player*){return false;}void ResolveAngles(Player*,LagRecord*){}}g_resolver;
namespace game {void ResetAnimationState(CCSGOPlayerAnimState*){}bool IsFakePlayer(int){return false;}float TICKS_TO_TIME(int n){return n/64.f;}}
bool change_cache{};
void update(Player* p){assert(animation_reconstruction::historical_active());p->state.m_frame=99;p->live[0].value=99;p->accessor.m_ReadableBones=90;p->accessor.m_WritableBones=91;p->counter=92;p->setup_time=93.f;p->poses[0]=42.f;p->layers[0].m_weight=.7f;if(change_cache){p->cache.m_pCachedBones=p->other;p->accessor.m_pBones=p->other;}}
struct Hooks {void (*m_UpdateClientSideAnimation)(Player*){update};}g_hooks;
struct AimPlayer {Player* m_player{};float m_spawn{1};CCSGOPlayerAnimState m_resolver_anim_state{};bool m_resolver_anim_valid{};std::deque<std::shared_ptr<LagRecord>> m_records;void UpdateAnimations(LagRecord*);};
'''
post = r'''
int main(){Player p;AimPlayer a;g_menu.main.aimbot.correct.value=true;a.m_player=&p;auto record=std::make_shared<LagRecord>();a.m_records.push_back(record);a.UpdateAnimations(record.get());
 assert(g_resolver.observations==1&&!animation_reconstruction::historical_active()&&p.live[0].value==1&&p.live[1].value==2&&p.accessor.m_ReadableBones==3&&p.accessor.m_WritableBones==4&&p.counter==7&&p.setup_time==3.f&&p.invalidations==0);
 assert(p.origin.x==10&&p.abs_origin.x==11&&p.poses[0]==0&&p.layers[0].m_weight==0&&p.state.m_frame==5&&record->m_poses[0]==42&&a.m_resolver_anim_valid&&a.m_resolver_anim_state.m_frame==99);
 assert(g_csgo.globals.m_curtime==10&&g_csgo.globals.m_frametime==.02f);
 change_cache=true;animation_reconstruction::historical_active()=true;a.UpdateAnimations(record.get());assert(animation_reconstruction::historical_active()&&p.invalidations==1&&p.other[0].value==8);animation_reconstruction::historical_active()=false;
}
'''
with tempfile.TemporaryDirectory(prefix='animation-state-') as tmp:
    src = Path(tmp) / 'test.cpp'
    src.write_text(pre + method + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(src), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('historical animation restores live render cache and invalidates replaced caches')
