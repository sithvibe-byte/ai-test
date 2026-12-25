#!/usr/bin/env python3
"""Run actual patched lag-prediction and packet routines against deterministic mocks."""
from pathlib import Path
import subprocess, sys, tempfile
if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/fakelag_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
def extract(path, start, end):
    content = (root / path).read_text(encoding='utf-8')
    return content[content.index(start):content.index(end, content.index(start))]
pred = extract('lagcomp.cpp', 'LagRecord* LagCompensation::StartPrediction(', '\nvoid LagCompensation::PlayerMove(')
packet = (root / 'hvh.cpp').read_text(encoding='utf-8').split('void HVH::SendPacket( ) {', 1)[1]
packet = 'void HVH::SendPacket( ) {' + packet
pre = r'''
#include <cassert>
#include <cmath>
#include <cstring>
#include <deque>
#include <memory>
#include "feature_helpers.h"
constexpr int FL_ONGROUND=1;
struct vec3_t { float x{},y{},z{}; vec3_t operator-(const vec3_t& b)const{return{x-b.x,y-b.y,z-b.z};} vec3_t& operator*=(float a){x*=a;y*=a;z*=a;return *this;} float length_2d()const{return std::sqrt(x*x+y*y);} float length()const{return std::sqrt(x*x+y*y+z*z);} float length_sqr()const{return x*x+y*y+z*z;} };
struct ang_t {float x{},y{},z{};};struct CCSGOPlayerAnimState{int frame{};};
struct Player {CCSGOPlayerAnimState state{77};bool asleep{}; bool dormant(){return asleep;} CCSGOPlayerAnimState* m_PlayerAnimState(){return &state;}float m_flMaxspeed(){return 260;}};
struct LagRecord {Player* m_player{}; vec3_t m_origin{},m_velocity{},m_pred_origin{},m_pred_velocity{}; ang_t m_eye_angles{};float m_sim_time{},m_pred_time{};int m_tick{},m_flags{},m_pred_flags{},bone{5},pose{3};bool m_broke_lc{},m_setup{true},asleep{};bool dormant()const{return asleep;}void predict(){m_broke_lc=false;m_pred_origin=m_origin;m_pred_velocity=m_velocity;m_pred_flags=m_flags;m_pred_time=m_sim_time;}void invalidate(){m_setup=false;}};
struct AimPlayer{Player* m_player{};std::deque<std::shared_ptr<LagRecord>> m_records;LagRecord m_predicted_record{};CCSGOPlayerAnimState m_resolver_anim_state{},m_override_anim{};bool m_resolver_anim_valid{},m_override_anim_valid{};LagRecord* override_record{};LagRecord* GetOverrideRecord(){return override_record;}};
struct Globals{float m_interval{1.f/64.f};};struct Cvar{float value{};int GetInt(){return int(value);}float GetFloat(){return value;}};Globals globals; Cvar bunny{0},jump{300},gravity{800};
struct Csgo{Globals* m_globals{&globals};Cvar* sv_enablebunnyhopping{&bunny};Cvar* sv_jump_impulse{&jump};Cvar* sv_gravity{&gravity};}g_csgo;
struct Client{int m_arrival_tick{110},m_server_tick{101},m_latency_ticks{2};}g_cl;
struct Config{bool value{};bool get(){return value;}};struct Menu{struct{struct{Config correct;}aimbot;}main;}g_menu;
struct Resolver{bool allow{true},active{};bool ShouldOverride(Player*){return active;}bool MatchesOverride(Player*,LagRecord*){return allow;}void ResolveAngles(Player*,LagRecord*){}}g_resolver;
struct Bones{int built_frame{-1};void setup(Player* p,void*,LagRecord* r){built_frame=p->state.frame;r->m_setup=true;r->bone=999;}}g_bones;
namespace game{int TIME_TO_TICKS(float t){return int(t*64.f+0.5f);}}
namespace math{template<class T> void clamp(T&x,T lo,T hi){if(x<lo)x=lo;if(x>hi)x=hi;}float NormalizedAngle(float x){return x;}float rad_to_deg(float x){return x*57.2957795f;}float deg_to_rad(float x){return x*.0174532925f;}}
struct LagCompensation{LagRecord* StartPrediction(AimPlayer*);void PlayerMove(LagRecord* r){r->m_pred_origin.x+=r->m_pred_velocity.x/64.f;r->m_pred_origin.y+=r->m_pred_velocity.y/64.f;r->m_pred_origin.z+=r->m_pred_velocity.z/64.f;if(r->m_pred_velocity.z>0)r->m_pred_flags&=~FL_ONGROUND;}void AirAccelerate(LagRecord* r,ang_t,float,float side){r->m_pred_velocity.y+=side/1000.f;}void PredictAnimations(CCSGOPlayerAnimState* s,LagRecord* r){s->frame++;r->pose=99;}};
'''
post = r'''
int main(){
 Player p; AimPlayer a; a.m_player=&p;auto current=std::make_shared<LagRecord>();auto previous=std::make_shared<LagRecord>();current->m_player=&p;current->m_origin={100,0,0};current->m_velocity={100,0,0};current->m_sim_time=100.f/64.f;current->m_tick=100;current->m_flags=FL_ONGROUND;previous->m_player=&p;previous->m_origin={0,0,0};previous->m_velocity={100,0,0};previous->m_sim_time=98.f/64.f;previous->m_flags=FL_ONGROUND;a.m_records={current,previous};LagCompensation lc;
 g_resolver.allow=false;assert(!lc.StartPrediction(&a));g_resolver.allow=true;LagRecord* out=lc.StartPrediction(&a);assert(out==&a.m_predicted_record&&out->m_broke_lc&&current->m_broke_lc);assert(out->m_pred_time>out->m_sim_time&&out->m_pred_origin.z==0.f);assert(out->bone==999&&out->pose==99);assert(current->bone==5&&current->pose==3&&current->m_origin.x==100&&p.state.frame==77&&g_bones.built_frame>77);
 const float x=out->m_pred_origin.x;out=lc.StartPrediction(&a);assert(out->m_pred_origin.x==x&&current->bone==5&&current->pose==3);
 a.m_resolver_anim_valid=true;a.m_resolver_anim_state.frame=7;out=lc.StartPrediction(&a);assert(g_bones.built_frame>7&&a.m_resolver_anim_state.frame==7&&p.state.frame==77);a.m_resolver_anim_valid=false;
 LagRecord override_pose=*current;override_pose.bone=44;a.override_record=&override_pose;a.m_override_anim_valid=true;a.m_override_anim.frame=9;g_resolver.active=true;out=lc.StartPrediction(&a);assert(out && g_bones.built_frame>9 && a.m_override_anim.frame==9 && p.state.frame==77 && current->bone==5);a.override_record=nullptr;assert(!lc.StartPrediction(&a));g_resolver.active=false;
 g_cl.m_arrival_tick=103;out=lc.StartPrediction(&a);assert(out->m_pred_time==out->m_sim_time&&out->bone==5&&out->pose==3);
 g_cl.m_arrival_tick=110;previous->m_flags=0;out=lc.StartPrediction(&a);assert(out->m_pred_origin.z==0.f&&current->pose==3);
 current->m_flags=0;previous->m_flags=0;current->m_velocity.z=300.f;out=lc.StartPrediction(&a);assert(out->m_pred_origin.z>0.f);current->m_velocity.z=0.f;
 out=lc.StartPrediction(&a);const float ax=out->m_pred_origin.x,ay=out->m_pred_origin.y;out=lc.StartPrediction(&a);assert(out->m_pred_origin.x==ax&&out->m_pred_origin.y==ay);
 current->m_origin={1,0,0};assert(!lc.StartPrediction(&a)&&!current->m_broke_lc);a.m_records.clear();assert(!lc.StartPrediction(&a));
}
'''
packet_pre = r'''
#include <algorithm>
#include <cassert>
#include <deque>
#include <vector>
constexpr int FL_ONGROUND=1,FL_FROZEN=2,IN_JUMP=4,MASK_SOLID=1;
struct vec3_t{float x{},y{},z{};vec3_t operator-(vec3_t b)const{return{x-b.x,y-b.y,z-b.z};}vec3_t operator*(float a)const{return{x*a,y*a,z*a};}vec3_t&operator+=(vec3_t b){x+=b.x;y+=b.y;z+=b.z;return *this;}float length_sqr()const{return x*x+y*y+z*z;}};
struct Player{vec3_t origin{20,0,0},velocity{};vec3_t m_vecOrigin(){return origin;}vec3_t m_vecVelocity(){return velocity;}bool m_bDucking(){return false;}};
struct Entry{vec3_t m_pos{};};struct Client{bool* m_packet{};bool* m_final_packet{};Player* m_local{};int m_flags{FL_ONGROUND},m_lag{},m_max_lag{14},m_buttons{};float m_speed{100};bool m_old_shot{},m_weapon_fire{true};std::deque<Entry> m_net_pos{{{0,0,0}}};}g_cl;
struct Config{float v{};float get(){return v;}};struct Active{std::vector<int> GetActiveIndices(){return{0};}};struct Menu{struct{struct{Config lag_enable,lag_limit,lag_mode,lag_land;Active lag_active;}antiaim;struct{Config fakewalk;}movement;}main;}g_menu;
struct Rules{bool m_bFreezePeriod(){return false;}};struct Globals{float m_interval{1.f/64.f};};struct Cvar{float GetFloat(){return 800;}};struct Ray{Ray(vec3_t,vec3_t){}};struct CTraceFilterWorldOnly{};struct CGameTrace{float m_fraction{1.f};struct{vec3_t m_normal{0,0,1};}m_plane;};struct Trace{void TraceRay(Ray,int,CTraceFilterWorldOnly*,CGameTrace* t){t->m_fraction=1.f;}};
struct Csgo{Rules rules;Globals globals;Cvar gravity;Trace trace;Rules* m_gamerules{&rules};Globals* m_globals{&globals};Cvar* sv_gravity{&gravity};Trace* m_engine_trace{&trace};int calls{};int RandomInt(int a,int b){assert(a<=b);++calls;return b;}}g_csgo;
struct Input{bool GetKeyState(float){return false;}}g_input;
struct HVH{int m_random_lag{};bool m_step_switch{};void SendPacket();};
'''
packet_post = r'''
int main(){Player p;bool send=true,last=true;g_cl.m_local=&p;g_cl.m_packet=&send;g_cl.m_final_packet=&last;g_menu.main.antiaim.lag_enable.v=1;g_menu.main.antiaim.lag_land.v=1;g_menu.main.antiaim.lag_mode.v=2;g_menu.main.antiaim.lag_limit.v=8;HVH h;
 h.SendPacket();assert(!send&&h.m_random_lag==8&&g_csgo.calls==1);g_cl.m_lag=7;send=true;h.SendPacket();assert(!send&&g_csgo.calls==1);g_cl.m_lag=8;send=true;h.SendPacket();assert(send);
 g_menu.main.antiaim.lag_limit.v=3;g_cl.m_lag=2;send=true;h.SendPacket();assert(!send&&h.m_random_lag==3&&g_csgo.calls==2);g_cl.m_lag=3;send=false;h.SendPacket();assert(send);
 last=false;g_cl.m_lag=14;send=true;h.SendPacket();assert(!send&&!g_cl.m_weapon_fire);last=true;send=false;h.SendPacket();assert(send);
 g_cl.m_lag=0;g_cl.m_weapon_fire=true;g_menu.main.antiaim.lag_limit.v=0;h.m_random_lag=0;send=true;h.SendPacket();assert(!send&&h.m_random_lag==1);g_cl.m_lag=1;h.SendPacket();assert(send);
 g_menu.main.antiaim.lag_mode.v=0;g_menu.main.antiaim.lag_limit.v=5;g_cl.m_lag=4;send=true;h.SendPacket();assert(!send);g_cl.m_lag=5;send=false;h.SendPacket();assert(send);
 g_cl.m_lag=1;g_cl.m_old_shot=true;last=true;send=false;h.SendPacket();assert(send);last=false;send=true;h.SendPacket();assert(!send);g_cl.m_old_shot=false;last=true;
 g_menu.main.antiaim.lag_mode.v=1;p.origin={100,0,0};send=true;h.SendPacket();assert(send);
}
'''
endmove = extract('client.cpp', 'void Client::EndMove( CUserCmd* cmd )', '\nvoid Client::OnTick(')
end_pre = r"""
#include <cassert>
#include <deque>
struct vec3_t{float x{},y{},z{};vec3_t operator-(vec3_t a)const{return{x-a.x,y-a.y,z-a.z};}float length_sqr()const{return x*x+y*y+z*z;}};struct Angles{void SanitizeAngle(){}void normalize(){}};struct CUserCmd{Angles m_view_angles;};struct Player{vec3_t m_vecOrigin(){return{10,0,0};}};struct NetPos{float time;vec3_t m_pos;NetPos(float t,vec3_t p):time(t),m_pos(p){}};
struct Client{void UpdateInformation(){};void EndMove(CUserCmd*);CUserCmd* m_cmd{};Player* m_local{};bool* m_packet{};Angles m_strafe_angles{},m_radar{};int m_lag{},m_old_lag{};bool m_lagcomp{},m_old_packet{},m_old_shot{},m_shot{};std::deque<NetPos> m_net_pos;};
struct Config{int get(){return 1;}};struct Menu{struct{struct{Config mode;}config;}main;}g_menu;struct HVH{int m_random_lag{7};bool m_step_switch{};}g_hvh;struct Globals{float m_curtime{1};};struct Csgo{Globals globals;Globals* m_globals{&globals};int RandomInt(int,int){return 1;}}g_csgo;struct Movement{void FixMove(CUserCmd*,Angles){}}g_movement;
"""
end_post = r"""
int main(){Client c;Player p;CUserCmd cmd;bool send=false;c.m_local=&p;c.m_cmd=&cmd;c.m_packet=&send;c.m_lag=3;c.EndMove(&cmd);assert(g_hvh.m_random_lag==7&&c.m_net_pos.empty());send=true;c.EndMove(&cmd);assert(g_hvh.m_random_lag==0&&c.m_old_lag==3&&c.m_net_pos.size()==1&&c.m_old_packet);}
"""
find = extract('aimbot.cpp', 'void Aimbot::find( )', '\nbool Aimbot::CheckHitchance(')
knife = extract('knifebot.cpp', 'void Aimbot::knife( )', '\nbool Aimbot::CanKnife(')
callers_pre = r"""
#include <cassert>
#include <memory>
#include <deque>
#include <vector>
#include "hitscan_math.h"
constexpr int ZEUS=100,AUG=101,SG553=102,WEAPONTYPE_SNIPER_RIFLE=99,REVOLVER=103,IN_JUMP=1,IN_ATTACK=2,IN_ATTACK2=4;
struct vec3_t{float x{},y{},z{};vec3_t operator-(vec3_t v)const{return{x-v.x,y-v.y,z-v.z};}};struct ang_t{float x{},y{},z{};};
struct HitscanData_t{bool m_can_pen{};float m_direct_threshold{},m_penetration_threshold{};};
struct Player{bool m_bIsScoped(){return false;}};struct LagRecord{float m_pred_time{};int tag{};bool m_setup{true};Player* m_player{};bool cache(){return true;}};
struct AimPlayer{hitscan_math::head_miss_fallback m_head_miss{};Player* m_player{};std::deque<std::shared_ptr<LagRecord>> m_records;std::vector<int>m_hitboxes;LagRecord* scanned{};bool last_preference{};void SetupHitboxes(LagRecord*,bool,bool pref){last_preference=pref;m_hitboxes={1};}bool GetBestAimPosition(vec3_t& p,float& damage,int& group,LagRecord* r,HitscanData_t* result){result->m_can_pen=r->tag==7;result->m_direct_threshold=10;result->m_penetration_threshold=20;scanned=r;p={float(r->tag),0,0};damage=10;group=1;return true;}};
struct Config{int value{};int get(){return value;}};struct Menu{struct{struct{Config lagfix,zeusbot,hitchance,zoom,body_preference;}aimbot;struct{Config mode;}config;}main;}g_menu;
struct Cmd{int m_buttons{},m_tick{};ang_t m_view_angles{};};struct Client{int m_weapon_id{},m_weapon_type{},m_buttons{};vec3_t m_shoot_pos{};Player* m_local{};Cmd* m_cmd{};float m_lerp{};bool* m_packet{};}g_cl;
struct LagCompensation{LagRecord* result{};LagRecord* StartPrediction(AimPlayer*){return result;}}g_lagcomp;struct Resolver{LagRecord* FindIdealRecord(AimPlayer* a){return a->m_records.front().get();}LagRecord* FindLastRecord(AimPlayer*){return nullptr;}}g_resolver;
namespace math{void VectorAngles(vec3_t p,ang_t& out){out.x=p.x;}}namespace game{int TIME_TO_TICKS(float x){return int(x);}}
struct Aimbot{unsigned m_body_preference_shots{};std::vector<AimPlayer*>m_targets;std::vector<ang_t>m_knife_ang{ang_t{}};Player* m_target{};vec3_t m_aim{};float m_damage{};int m_hitgroup{};LagRecord* m_record{};ang_t m_angle{};bool m_stop{},saw_penetration_allowed{},force_hitchance_fail{};LagRecord* knife_record{};bool CanImproveRecord(LagRecord*)const{return true;}bool SelectTarget(LagRecord*,vec3_t,float){return true;}bool CheckHitchance(Player*,ang_t,int,const HitscanData_t& scan){assert(scan.m_direct_threshold==10&&scan.m_penetration_threshold==20);saw_penetration_allowed=scan.m_can_pen;return !force_hitchance_fail;}bool CanKnife(LagRecord* r,ang_t,bool& stab){knife_record=r;stab=true;return true;}void find();void knife();};
"""
callers_post = r"""
int main(){Player p;Cmd cmd;bool send=true;g_cl.m_local=&p;g_cl.m_cmd=&cmd;g_cl.m_packet=&send;g_menu.main.aimbot.lagfix.value=1;g_menu.main.aimbot.hitchance.value=1;auto source=std::make_shared<LagRecord>();source->tag=3;source->m_pred_time=10;LagRecord predicted;predicted.tag=7;predicted.m_pred_time=20;AimPlayer a;a.m_player=&p;a.m_records.push_back(source);Aimbot bot;bot.m_targets.push_back(&a);g_lagcomp.result=&predicted;a.m_head_miss.miss(1);bot.find();assert(a.last_preference&&bot.saw_penetration_allowed&&bot.m_record==&predicted&&a.scanned==&predicted&&bot.m_aim.x==7&&bot.m_target==&p);a.m_head_miss.consume();bot.knife();assert(bot.knife_record==&predicted&&cmd.m_tick==20&&!send);g_lagcomp.result=nullptr;cmd.m_buttons=0;send=true;bot.find();assert(!a.last_preference&&!bot.saw_penetration_allowed&&bot.m_record==source.get()&&a.scanned==source.get()&&bot.m_aim.x==3);bot.knife();assert(bot.knife_record==source.get()&&cmd.m_tick==10&&!send);
 // A manual shot must not be redirected to a target that failed hitchance.
 bot.force_hitchance_fail=true;cmd.m_buttons=IN_ATTACK;bot.find();assert(!bot.m_target&&!bot.m_record&&(cmd.m_buttons&IN_ATTACK));
 // Auto-scope may still request the scope when hitchance fails.
 g_cl.m_weapon_type=WEAPONTYPE_SNIPER_RIFLE;g_menu.main.aimbot.zoom.value=2;cmd.m_buttons=IN_ATTACK;bot.find();assert(!bot.m_target&&!bot.m_record&&(cmd.m_buttons&IN_ATTACK)&&(cmd.m_buttons&IN_ATTACK2));
 // With hitchance disabled manual aim retains its original behavior.
 g_menu.main.aimbot.zoom.value=0;g_menu.main.aimbot.hitchance.value=0;cmd.m_buttons=IN_ATTACK;bot.find();assert(bot.m_target==&p&&bot.m_record==source.get()&&(cmd.m_buttons&IN_ATTACK));}
"""
with tempfile.TemporaryDirectory(prefix='csgo-fakelag-test-') as tmp:
    for name, code in [('prediction', pre + pred + post), ('packet', packet_pre + packet + packet_post), ('endmove', end_pre + endmove + end_post), ('callers', callers_pre + find + knife + callers_post)]:
        src = Path(tmp) / (name + '.cpp'); out = Path(tmp) / name; src.write_text(code)
        for floating_point in ('-ffast-math', '-fno-fast-math'):
            subprocess.run(['g++', '-std=c++17', '-O2', floating_point, '-Wall', '-Wextra', '-Wno-unused-variable', '-Werror', '-I', str(root), str(src), '-o', str(out)], check=True)
            subprocess.run([str(out)], check=True)
print('actual prediction and packet integration checks passed')
