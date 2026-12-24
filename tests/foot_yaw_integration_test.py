#!/usr/bin/env python3
"""Exercise the patched resolver methods with movement records and override mocks."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/foot_yaw_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
source = (root / 'resolver.cpp').read_text(encoding='utf-8')
methods = source[source.index('bool Resolver::PrepareMovementFootYaw('):]
pre = r'''
#include <array>
#include <cassert>
#include <cmath>
#include <deque>
#include <memory>
#include "foot_yaw.h"
#include "adaptive_resolver.h"
#include "resolver_feedback.h"
#include "anti_aim_options.h"
constexpr int FL_ONGROUND=1;
struct vec3_t { float x{},y{},z{}; float length_2d()const{return std::sqrt(x*x+y*y);} };
struct Layer {int m_sequence{24};float m_weight{},m_playback_rate{.02f},m_cycle{.37f};};
struct CCSGOPlayerAnimState{float m_aim_yaw_min{-58.f},m_aim_yaw_max{58.f},m_walk_fraction{},m_crouch_fraction{},m_walk_run_transition{},m_dip_cycle{};};
struct Player {int id{1};bool anim_available{true};CCSGOPlayerAnimState state{};int index(){return id;}CCSGOPlayerAnimState* m_PlayerAnimState(){return anim_available?&state:nullptr;}};
struct LagRecord {
 Player* m_player{};int m_flags{1},m_pred_flags{1},m_lag{1};bool m_dormant{},m_fake_walk{},m_shot{},m_resolver_body_update{},m_setup{};
 float m_sim_time{1},m_pred_time{1},m_anim_time{1},m_network_yaw{20},m_body{},m_away{};
 vec3_t m_origin{},m_pred_origin{},m_velocity{},m_anim_velocity{},m_pred_velocity{},m_eye_angles{};std::array<Layer,13> m_layers{};
 std::array<float,8> m_start_feet_yaw{};int m_start_feet_count{},m_resolver_hypothesis{},m_resolver_context{},m_mode{};unsigned m_start_feet_mask{};
 std::uint32_t m_resolver_feedback_revision{};
};
struct AimPlayer{Player* m_player{};std::deque<std::shared_ptr<LagRecord>>m_records;adaptive_resolver::state m_resolver_state{};float m_body_update{};int m_body_index{};};
struct Aimbot{AimPlayer m_players[64];}g_aimbot;
struct Globals{float m_interval{1.f/64.f};};struct Csgo{Globals globals;Globals* m_globals{&globals};}g_csgo;
struct Config{float get(){return 30.f;}};struct Menu{struct{struct{Config override_yaw;}resolver_extra;}main;}g_menu;
namespace math{float rad_to_deg(float x){return x*57.2957795f;}void NormalizeAngle(float& x){x=foot_yaw::normalized_yaw(x);}}
namespace Modes{enum{RESOLVE_BODY,RESOLVE_WALK,RESOLVE_AIR,RESOLVE_STAND,RESOLVE_SHOT};}
struct Resolver {bool overridden{};struct {float yaw{30.f};} m_override_yaw;bool ShouldOverride(Player*){return overridden;}void MatchShot(AimPlayer*,LagRecord*){}float GetAwayAngle(LagRecord*){return 0;}bool PrepareMovementFootYaw(Player*,LagRecord*);void ObserveNetworkRecord(Player*,LagRecord*);void ResolveAngles(Player*,LagRecord*);};
foot_yaw::tags supplied_tags{};bool tags_available{true};
bool movement_tags(Player*,int sequence,foot_yaw::tags& tags){tags=supplied_tags;return tags_available&&sequence==24;}
'''
post = r'''
int main(){
 Player player; Resolver resolver; auto& data=g_aimbot.m_players[0]; data.m_player=&player;
 auto current=std::make_shared<LagRecord>();auto previous=std::make_shared<LagRecord>();
 current->m_player=previous->m_player=&player;current->m_anim_velocity={0,100,0};previous->m_sim_time=current->m_sim_time-1.f/64.f;
 data.m_records={current,previous}; supplied_tags.present=0xffu;supplied_tags.cycle={.35f,.5f,.47f,.25f,.59f,.59f,.43f,.5f};
 assert(resolver.PrepareMovementFootYaw(&player,current.get()));assert(current->m_start_feet_count==1&&current->m_start_feet_mask==1);
 resolver.ResolveAngles(&player,current.get());assert(current->m_resolver_hypothesis==adaptive_resolver::start_feet_0&&std::fabs(current->m_eye_angles.y-90.f)<.01f);
 current->m_shot=true;resolver.ResolveAngles(&player,current.get());assert(current->m_mode==Modes::RESOLVE_SHOT&&current->m_eye_angles.y==20.f);
 resolver.overridden=true;resolver.ResolveAngles(&player,current.get());assert(current->m_eye_angles.y==30.f&&current->m_resolver_hypothesis==-1);resolver.overridden=false;current->m_shot=false;
 current->m_pred_time=2.f;current->m_pred_velocity=current->m_anim_velocity;resolver.ResolveAngles(&player,current.get());assert(current->m_resolver_hypothesis==adaptive_resolver::body);
 current->m_pred_time=current->m_sim_time;current->m_layers[6].m_cycle=.52f;assert(resolver.PrepareMovementFootYaw(&player,current.get()));
 assert(current->m_start_feet_count==2&&current->m_start_feet_mask==((1u<<1)|(1u<<7)));resolver.ResolveAngles(&player,current.get());assert(current->m_resolver_hypothesis==adaptive_resolver::body);
 supplied_tags.present=0x7fu;assert(!resolver.PrepareMovementFootYaw(&player,current.get())&&current->m_start_feet_count==0);supplied_tags.present=0xffu;
 previous->m_dormant=true;assert(!resolver.PrepareMovementFootYaw(&player,current.get()));previous->m_dormant=false;
 current->m_lag=2;assert(!resolver.PrepareMovementFootYaw(&player,current.get()));current->m_lag=1;
 current->m_flags=0;assert(!resolver.PrepareMovementFootYaw(&player,current.get()));current->m_flags=1;
 tags_available=false;assert(!resolver.PrepareMovementFootYaw(&player,current.get()));tags_available=true;
 auto stale=*current;assert(!resolver.PrepareMovementFootYaw(&player,&stale));
 // A continuous record can add the supplied lean-side hypothesis without bypassing feedback.
 data.m_resolver_state.clear();current->m_start_feet_count=0;current->m_velocity={100,0,0};current->m_anim_velocity={100,0,0};current->m_lag=2;
 current->m_layers[6].m_weight=.5f;current->m_layers[7].m_weight=0.f;current->m_layers[12].m_weight=.4f;
 resolver.ResolveAngles(&player,current.get());assert(current->m_resolver_hypothesis==adaptive_resolver::layer_side);
 const float selected=current->m_eye_angles.y;
 data.m_resolver_state.add_feedback(33,current->m_resolver_context,current->m_resolver_hypothesis,selected,current->m_body,current->m_network_yaw,current->m_sim_time,false);
 resolver.ResolveAngles(&player,current.get());assert(current->m_resolver_hypothesis!=adaptive_resolver::layer_side&&current->m_resolver_feedback_revision==data.m_resolver_state.feedback_revision);
 data.m_resolver_state.clear();previous->m_dormant=true;resolver.ResolveAngles(&player,current.get());assert(current->m_resolver_hypothesis!=adaptive_resolver::layer_side);
 previous->m_dormant=false;current->m_shot=true;current->m_lag=1;resolver.ResolveAngles(&player,current.get());assert(current->m_mode==Modes::RESOLVE_SHOT&&current->m_eye_angles.y==20.f);
 resolver.overridden=true;resolver.ResolveAngles(&player,current.get());assert(current->m_eye_angles.y==30.f&&current->m_resolver_hypothesis==-1);
 // Observe ordinary unchoked moving records even before a record requires resolving.
 resolver.overridden=false;data.m_resolver_state.clear();auto first=std::make_shared<LagRecord>();first->m_player=&player;first->m_sim_time=first->m_pred_time=10.f;first->m_anim_time=10.f;first->m_lag=1;first->m_body=30.f;first->m_origin={10,0,0};first->m_pred_origin=first->m_origin;first->m_anim_velocity={100,0,0};data.m_records={first};resolver.ObserveNetworkRecord(&player,first.get());
 auto last=std::make_shared<LagRecord>(*first);last->m_sim_time=last->m_pred_time=10.1f;last->m_anim_time=10.1f;last->m_body=50.f;last->m_origin={20,0,0};last->m_pred_origin=last->m_origin;data.m_records.push_front(last);resolver.ObserveNetworkRecord(&player,last.get());assert(data.m_resolver_state.last_move_yaw==50.f);
 auto stopped=std::make_shared<LagRecord>(*last);stopped->m_sim_time=stopped->m_pred_time=10.5f;stopped->m_anim_time=10.5f;stopped->m_body=90.f;stopped->m_origin={21,0,0};stopped->m_pred_origin=stopped->m_origin;stopped->m_anim_velocity={0,0,0};data.m_records.push_front(stopped);resolver.ResolveAngles(&player,stopped.get());assert(stopped->m_resolver_hypothesis==adaptive_resolver::last_move&&stopped->m_eye_angles.y==50.f);
 stopped->m_pred_time=11.f;stopped->m_pred_origin={200,0,0};resolver.ResolveAngles(&player,stopped.get());assert(stopped->m_resolver_hypothesis!=adaptive_resolver::last_move);
 // The modeled standing twist enters the real resolver only with recent network evidence.
 data.m_resolver_state.clear();auto anchor=std::make_shared<LagRecord>();anchor->m_player=&player;anchor->m_sim_time=anchor->m_pred_time=20.f;anchor->m_lag=1;anchor->m_body=0.f;anchor->m_network_yaw=0.f;anchor->m_anim_velocity={100,0,0};data.m_records={anchor};resolver.ObserveNetworkRecord(&player,anchor.get());
 auto preceding=std::make_shared<LagRecord>(*anchor);preceding->m_sim_time=preceding->m_pred_time=20.35f;preceding->m_anim_velocity={0,0,0};
 auto modeled=std::make_shared<LagRecord>(*preceding);modeled->m_sim_time=modeled->m_pred_time=20.4f;modeled->m_anim_time=20.4f;data.m_records={modeled,preceding};
 resolver.ResolveAngles(&player,modeled.get());assert(modeled->m_resolver_hypothesis==adaptive_resolver::last_move);
 data.m_resolver_state.add_feedback(71,modeled->m_resolver_context,modeled->m_resolver_hypothesis,modeled->m_eye_angles.y,modeled->m_body,modeled->m_network_yaw,modeled->m_sim_time,false);
 resolver.ResolveAngles(&player,modeled.get());assert(modeled->m_resolver_hypothesis==adaptive_resolver::twist_positive&&std::fabs(modeled->m_eye_angles.y-48.45f)<.01f);
 data.m_resolver_state.add_feedback(72,modeled->m_resolver_context,modeled->m_resolver_hypothesis,modeled->m_eye_angles.y,modeled->m_body,modeled->m_network_yaw,modeled->m_sim_time,false);
 resolver.ResolveAngles(&player,modeled.get());assert(modeled->m_resolver_hypothesis==adaptive_resolver::twist_negative);
 modeled->m_resolver_body_update=true;resolver.ResolveAngles(&player,modeled.get());assert(modeled->m_resolver_hypothesis==adaptive_resolver::body);modeled->m_resolver_body_update=false;
 modeled->m_pred_time=21.f;resolver.ResolveAngles(&player,modeled.get());assert(modeled->m_resolver_hypothesis!=adaptive_resolver::twist_negative&&modeled->m_resolver_hypothesis!=adaptive_resolver::twist_positive);modeled->m_pred_time=modeled->m_sim_time;
 preceding->m_dormant=true;resolver.ResolveAngles(&player,modeled.get());assert(modeled->m_resolver_hypothesis!=adaptive_resolver::twist_negative&&modeled->m_resolver_hypothesis!=adaptive_resolver::twist_positive);preceding->m_dormant=false;
 player.anim_available=false;resolver.ResolveAngles(&player,modeled.get());assert(modeled->m_resolver_hypothesis!=adaptive_resolver::twist_negative&&modeled->m_resolver_hypothesis!=adaptive_resolver::twist_positive);player.anim_available=true;
 modeled->m_origin={200,0,0};resolver.ResolveAngles(&player,modeled.get());assert(modeled->m_resolver_hypothesis!=adaptive_resolver::twist_negative&&modeled->m_resolver_hypothesis!=adaptive_resolver::twist_positive);modeled->m_origin={0,0,0};
 modeled->m_shot=true;resolver.ResolveAngles(&player,modeled.get());assert(modeled->m_mode==Modes::RESOLVE_SHOT&&modeled->m_eye_angles.y==0.f);modeled->m_shot=false;
 resolver.overridden=true;resolver.ResolveAngles(&player,modeled.get());assert(modeled->m_eye_angles.y==30.f&&modeled->m_resolver_hypothesis==-1);
 // Recent air records contribute a candidate, but misses and unsafe history still win.
 resolver.overridden=false;data.m_resolver_state.clear();auto air=std::make_shared<LagRecord>();air->m_player=&player;air->m_flags=0;air->m_pred_flags=0;air->m_sim_time=air->m_pred_time=50.f;air->m_lag=2;air->m_body=0.f;air->m_network_yaw=0.f;auto air_prev=std::make_shared<LagRecord>(*air);air_prev->m_sim_time=49.98f;air_prev->m_resolver_context=adaptive_resolver::airborne;air_prev->m_resolver_hypothesis=adaptive_resolver::network;air_prev->m_eye_angles.y=70.f;air_prev->m_setup=true;data.m_records={air,air_prev};
 resolver.ResolveAngles(&player,air.get());assert(air->m_resolver_hypothesis==adaptive_resolver::previous_air&&air->m_eye_angles.y==70.f);
 data.m_resolver_state.add_feedback(80,air->m_resolver_context,air->m_resolver_hypothesis,air->m_eye_angles.y,air->m_body,air->m_network_yaw,air->m_sim_time,false);
 resolver.ResolveAngles(&player,air.get());assert(air->m_resolver_hypothesis!=adaptive_resolver::previous_air);
 data.m_resolver_state.clear();air_prev->m_dormant=true;resolver.ResolveAngles(&player,air.get());assert(air->m_resolver_hypothesis!=adaptive_resolver::previous_air);air_prev->m_dormant=false;
 air_prev->m_sim_time=49.f;resolver.ResolveAngles(&player,air.get());assert(air->m_resolver_hypothesis!=adaptive_resolver::previous_air);air_prev->m_sim_time=49.98f;
 air->m_pred_time=51.f;resolver.ResolveAngles(&player,air.get());assert(air->m_resolver_hypothesis!=adaptive_resolver::previous_air);air->m_pred_time=50.f;
 resolver.overridden=true;resolver.ResolveAngles(&player,air.get());assert(air->m_resolver_hypothesis==-1&&air->m_eye_angles.y==30.f);resolver.overridden=false;
 // Moving twist uses the original moving selector after the current body yaw misses.
 resolver.overridden=false;data.m_resolver_state.clear();auto walking=std::make_shared<LagRecord>(*anchor);walking->m_sim_time=walking->m_pred_time=30.f;walking->m_network_yaw=80.f;auto walk_before=std::make_shared<LagRecord>(*walking);walk_before->m_sim_time=walk_before->m_pred_time=30.f-1.f/64.f;data.m_records={walking,walk_before};
 resolver.ResolveAngles(&player,walking.get());assert(walking->m_resolver_hypothesis==adaptive_resolver::body);
 data.m_resolver_state.add_feedback(74,walking->m_resolver_context,walking->m_resolver_hypothesis,walking->m_eye_angles.y,walking->m_body,walking->m_network_yaw,walking->m_sim_time,false);
 resolver.ResolveAngles(&player,walking.get());assert(walking->m_resolver_hypothesis==adaptive_resolver::twist_moving&&std::fabs(walking->m_eye_angles.y-57.f)<.01f);
}
'''
with tempfile.TemporaryDirectory(prefix='csgo-foot-yaw-') as tmp:
    path = Path(tmp) / 'integration.cpp'
    path.write_text(pre + methods + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        binary = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(path), '-o', str(binary)], check=True)
        subprocess.run([str(binary)], check=True)
print('patched movement-start resolver and override integration passed')
