#!/usr/bin/env python3
"""Exercise the adapted source methods against deterministic engine mocks."""
from pathlib import Path
import subprocess
import sys
import tempfile
if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/source_port_integration_test.py <patched-upstream>')
root = Path(sys.argv[1])
def extract(file, start, end):
    text = (root / file).read_text(encoding='utf-8', errors='replace')
    return text[text.index(start):text.index(end, text.index(start))]

auto = extract('hvh.cpp', 'void HVH::AutoDirection( )', '\nvoid HVH::UpdateManual( )')
real = extract('hvh.cpp', 'void HVH::DoRealAntiAim( )', '\nvoid HVH::DoFakeAntiAim( )')
aa_pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include "anti_aim_options.h"
struct vec3_t{float x{},y{},z{};vec3_t operator+(vec3_t v)const{return{x+v.x,y+v.y,z+v.z};}};
struct ang_t{float x{},y{},z{};};struct Player{vec3_t m_vecOrigin(){return{};}vec3_t m_vecViewOffset(){return{};}};
struct CTraceFilterSimple{explicit CTraceFilterSimple(Player*){}};struct Ray{vec3_t end;Ray(vec3_t,vec3_t e):end(e){}};struct CGameTrace{float m_fraction{1};};
struct Trace{int side{},calls{};void TraceRay(Ray r,int,CTraceFilterSimple*,CGameTrace* t){++calls;t->m_fraction=((side==1&&r.end.y>0.01f)||(side==-1&&r.end.y<-.01f))?.5f:1.f;}};
namespace math{constexpr float pi=3.14159265358979323846f;float rad_to_deg(float a){return a*180.f/pi;}float NormalizedAngle(float a){a=std::fmod(a,360.f);if(a>180)a-=360;if(a< -180)a+=360;return a;}void NormalizeAngle(float&a){a=NormalizedAngle(a);}}
namespace AntiAimMode{enum{STAND,WALK,AIR};}namespace gk_options{bool suppression(float,float,float,float,float&){return false;}}
struct Config{int value{};int get(){return value;}};struct Menu{struct{struct{Config body_fake_stand,body_fake_air,flick_twice;}antiaim;struct{Config lby_offset;}twist;}main;}g_menu;
struct Cmd{ang_t m_view_angles{};int m_command_number{2};};struct Client{Player* m_local{};ang_t m_view_angles{};Cmd* m_cmd{};int m_lag{};float m_body_pred{1.1f},m_anim_frame{.05f};}g_cl;
struct Globals{float m_curtime{1.08f},m_interval{1.f/64.f};};struct Csgo{Globals globals;Globals* m_globals{&globals};Trace trace;Trace* m_engine_trace{&trace};float RandomFloat(float a,float){return a;}}g_csgo;
struct HVH{int m_mode{},m_yaw{1};float m_view{},m_auto{},m_direction{},m_air_sweep_offset{},m_gk_last_move{},m_jitter_range{},m_rot_range{90},m_rot_speed{},m_next_random_update{},m_random_angle{},m_rand_update{};bool m_gk_last_valid{},m_negus_facing_left{},m_negus_facing_right{},m_negus_facing_back{};void AutoDirection();void DoRealAntiAim();};
'''
aa_post = r'''
int main(){Player p;Cmd cmd;g_cl.m_local=&p;g_cl.m_cmd=&cmd;HVH h;h.AutoDirection();assert(g_csgo.trace.calls==20&&h.m_negus_facing_back&&h.m_auto==180.f);
 g_csgo.trace.side=1;h.AutoDirection();assert(h.m_negus_facing_left&&std::fabs(h.m_auto-90.f)<.01f);g_csgo.trace.side=-1;h.AutoDirection();assert(h.m_negus_facing_right&&std::fabs(h.m_auto+90.f)<.01f);
 g_menu.main.antiaim.flick_twice.value=1;h.DoRealAntiAim();assert(std::fabs(cmd.m_view_angles.y+36.f)<.01f);g_csgo.globals.m_curtime=1.11f;h.DoRealAntiAim();assert(std::fabs(cmd.m_view_angles.y-36.f)<.01f);g_menu.main.antiaim.flick_twice.value=0;h.DoRealAntiAim();assert(cmd.m_view_angles.y==0.f);
 h.m_mode=AntiAimMode::AIR;h.m_yaw=5;h.m_direction=170;h.m_air_sweep_offset=115;h.DoRealAntiAim();assert(std::fabs(cmd.m_view_angles.y+75.f)<.01f);
}
'''
box = extract('visuals.cpp', 'bool Visuals::GetPlayerBoxRect( Player* player, Rect& box )', '\nvoid Visuals::DrawHistorySkeleton(')
box_pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include "feature_helpers.h"
struct vec3_t{float x{},y{},z{};};struct vec2_t{float x{},y{};};struct ang_t{float x{},y{},z{};};struct Rect{int x{},y{},w{},h{};};
struct matrix3x4_t{float v[3][4]{};void SetOrigin(vec3_t p){v[0][3]=p.x;v[1][3]=p.y;v[2][3]=p.z;}};
struct Player{ang_t angles{};vec3_t origin{100,50,10},mins{-2,-1,0},maxs{2,1,6};vec3_t m_vecMins(){return mins;}vec3_t m_vecMaxs(){return maxs;}ang_t GetAbsAngles(){return angles;}vec3_t GetAbsOrigin(){return origin;}};
void make_matrix(const ang_t& a,matrix3x4_t& m){float r=a.y*3.14159265f/180.f;m.v[0][0]=std::cos(r);m.v[0][1]=-std::sin(r);m.v[1][0]=std::sin(r);m.v[1][1]=std::cos(r);m.v[2][2]=1.f;}
struct Csgo{decltype(&make_matrix) AngleMatrix{make_matrix};}g_csgo;
namespace math{void VectorTransform(vec3_t p,const matrix3x4_t&m,vec3_t& out){out={m.v[0][0]*p.x+m.v[0][1]*p.y+m.v[0][2]*p.z+m.v[0][3],m.v[1][0]*p.x+m.v[1][1]*p.y+m.v[1][2]*p.z+m.v[1][3],m.v[2][0]*p.x+m.v[2][1]*p.y+m.v[2][2]*p.z+m.v[2][3]};}}
namespace render{bool visible=true;bool WorldToScreen(vec3_t p,vec2_t& out){out={p.x,-p.z};return visible;}}
struct Visuals{bool GetPlayerBoxRect(Player*,Rect&);};
'''
box_post = r'''
int main(){Player p;Rect box;Visuals v;assert(v.GetPlayerBoxRect(&p,box)&&box.w==4&&box.h==6);p.angles.y=90;assert(v.GetPlayerBoxRect(&p,box)&&box.w==2);render::visible=false;assert(!v.GetPlayerBoxRect(&p,box));render::visible=true;p.origin.x=200000;assert(!v.GetPlayerBoxRect(&p,box));g_csgo.AngleMatrix=nullptr;assert(!v.GetPlayerBoxRect(&p,box));assert(!v.GetPlayerBoxRect(nullptr,box));}
'''
valid = extract('lagrecord.h', '\tbool valid( ) {', '\n};\n\nclass LagRecordMove')
valid_pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <limits>
#include "feature_helpers.h"
struct INetChannel{enum{FLOW_OUTGOING,FLOW_INCOMING};float outgoing{.05f},incoming{.05f};float GetLatency(int flow){return flow==FLOW_OUTGOING?outgoing:incoming;}};
struct Local{int m_nTickBase(){return 640;}};struct Globals{};struct Cvar{float value{1.f};float GetFloat(){return value;}};
struct Csgo{INetChannel* m_net{};Globals* m_globals{};Cvar* sv_maxunlag{};}g_csgo;struct Client{Local* m_local{};float m_lerp{.05f};}g_cl;
namespace game{float TICKS_TO_TIME(int ticks){return ticks/64.f;}}
struct LagRecord{float m_sim_time{9.85f};
'''
valid_post = r'''
};
int main(){static INetChannel channel;static Globals globals;static Cvar cvar;static Local local;g_csgo={&channel,&globals,&cvar};g_cl.m_local=&local;LagRecord record;assert(record.valid());record.m_sim_time=8.f;assert(!record.valid());g_csgo.m_net=nullptr;assert(!record.valid());g_csgo.m_net=&channel;channel.incoming=std::numeric_limits<float>::quiet_NaN();assert(!record.valid());channel.incoming=.05f;cvar.value=-1;assert(!record.valid());}
'''
shot = extract('resolver.cpp', 'void Resolver::MatchShot( AimPlayer* data, LagRecord* record )', '\nnamespace {\n// Model groups')
shot_pre = r'''
#include <cassert>
#include <cmath>
#include <deque>
#include <limits>
#include <memory>
#include "feature_helpers.h"
struct Angle{float x{},y{},z{};};struct Weapon{float shot{};float m_fLastShotTime(){return shot;}};struct Player{Weapon* weapon{};Weapon* GetActiveWeapon(){return weapon;}};
struct LagRecord{float m_sim_time{},m_anim_time{};int m_lag{};bool m_shot{},m_dormant{};Angle m_eye_angles{};bool dormant(){return m_dormant;}};
struct AimPlayer{Player* m_player{};std::deque<std::shared_ptr<LagRecord>> m_records;};struct Config{int get(){return 0;}};struct Menu{struct{struct{Config mode;}config;}main;}g_menu;
struct Globals{float m_interval{1.f/64.f};};struct Csgo{Globals globals;Globals* m_globals{&globals};}g_csgo;
namespace game{int TIME_TO_TICKS(float t){return int(t*64.f+.5f);}}
struct Resolver{void MatchShot(AimPlayer*,LagRecord*);};
'''
shot_post = r'''
int main(){Weapon w;Player p{&w};AimPlayer data;data.m_player=&p;auto current=std::make_shared<LagRecord>(),prev=std::make_shared<LagRecord>();data.m_records={current,prev};Resolver r;
 current->m_sim_time=1.f;current->m_anim_time=60.f/64.f;current->m_lag=4;current->m_eye_angles.x=12;prev->m_eye_angles.x=45;w.shot=62.f/64.f;r.MatchShot(&data,current.get());assert(current->m_eye_angles.x==45&&!current->m_shot);
 current->m_eye_angles.x=12;prev->m_dormant=true;r.MatchShot(&data,current.get());assert(current->m_eye_angles.x==12);prev->m_dormant=false;current->m_lag=1;w.shot=63.f/64.f;r.MatchShot(&data,current.get());assert(current->m_shot);
}
'''
network = (root / 'netchannel.cpp').read_text(encoding='utf-8').split('int Hooks::SendDatagram',1)[1]
network = 'int Hooks::SendDatagram' + network
network_pre = r'''
#include <algorithm>
#include <cassert>
#include <deque>
#include <type_traits>
#include "network_history.h"
struct INetChannel{static constexpr int SENDDATAGRAM=1,PROCESSPACKET=2;int m_in_seq{100},m_in_rel_state{4};};
struct Hooks:INetChannel{int SendDatagram(void*);void ProcessPacket(void*,bool);};
using SendDatagram_t=int(*)(void*,void*);using ProcessPacket_t=void(*)(void*,void*,bool);
int seen_seq{},seen_state{},fires{},updates{};int send_old(void* p,void*){auto*c=static_cast<INetChannel*>(p);seen_seq=c->m_in_seq;seen_state=c->m_in_rel_state;return 123;}void process_old(void*,void*,bool){}
struct Table{template<class T>T GetOldMethod(int){if constexpr(std::is_same_v<T,SendDatagram_t>)return &send_old;else return &process_old;}};struct HookMgr{Table m_net_channel;}g_hooks;
struct Sequence{float m_time{};int m_state{},m_seq{};};struct Client{std::deque<Sequence> m_sequences;void UpdateIncomingSequences(){++updates;}}g_cl;
struct Config{float value{200};float get(){return value;}};struct Menu{struct{struct{Config fake_latency_amt;}misc;}main;}g_menu;
struct Aim{bool m_fake_latency{true};}g_aimbot;struct Globals{float m_realtime{100};};
struct Engine{bool IsInGame(){return true;}void FireEvents(){++fires;}};struct CEventInfo{int m_class_id{1};float m_fire_delay{2};CEventInfo* m_next{};};struct State{CEventInfo* m_events{};};
struct Csgo{INetChannel* m_net{};Globals* m_globals{};Engine* m_engine{};State* m_cl{};}g_csgo;
'''
network_post = r'''
int main(){static Hooks channel;static Globals globals;static Engine engine;static CEventInfo event;static State state{&event};g_csgo={&channel,&globals,&engine,&state};
 g_cl.m_sequences={{100.f,4,100},{99.75f,4,99},{99.5f,3,98}};int result=channel.SendDatagram(nullptr);assert(result==123&&seen_seq==99&&seen_state==4&&channel.m_in_seq==100&&channel.m_in_rel_state==4);
 g_menu.main.misc.fake_latency_amt.value=600;channel.SendDatagram(nullptr);assert(seen_seq==100);g_menu.main.misc.fake_latency_amt.value=200;int payload{};channel.SendDatagram(&payload);assert(seen_seq==100);
 channel.ProcessPacket(nullptr,false);assert(updates==1&&fires==0&&event.m_fire_delay==2);g_aimbot.m_fake_latency=false;channel.ProcessPacket(nullptr,false);assert(fires==1&&event.m_fire_delay==0);
}
'''

glow = extract('visuals.cpp', 'void Visuals::RenderGlow( )', '\nvoid Visuals::DrawHitboxMatrix(')
glow_pre = r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <cstring>
#include <vector>
#define HASH(x) x
struct vec3_t{float x{},y{},z{};};struct Color{int red{10},green{20},blue{30};int&r(){return red;}int&g(){return green;}int&b(){return blue;}};
struct Entity{bool player{},local{},enemy{};int id{1};const char* name{};bool IsPlayer(){return player;}template<class T>T as(){return reinterpret_cast<T>(this);}bool is(const char* s){return name&&std::strcmp(name,s)==0;}};
struct Player:Entity{bool m_bIsLocalPlayer(){return local;}int index(){return id;}bool enemy(Player*){return Entity::enemy;}};
struct GlowObjectDefinition_t{Entity* m_entity{};vec3_t m_color{};float m_alpha{};bool m_render_occluded{},m_render_unoccluded{},m_render_full_bloom{};};
struct Objects{std::vector<GlowObjectDefinition_t> values;int Count(){return static_cast<int>(values.size());}GlowObjectDefinition_t&operator[](int i){return values[static_cast<std::size_t>(i)];}};struct Glow{Objects m_object_definitions;};
struct Csgo{Glow* m_glow{};}g_csgo;struct Client{Player* m_local{};bool m_processing{true};}g_cl;
struct Flag{bool value{};bool get(){return value;}};struct Group{bool get(int){return true;}};struct Slider{float value{50};float get(){return value;}};struct Picker{Color get(){return {};}};
struct Menu{struct{struct{Group glow;Slider glow_blend,projectile_glow_blend;Flag projectile_glow,glow_target;Picker glow_enemy,glow_friendly,glow_target_color,projectile_glow_color;}players;}main;}g_menu;
struct Aimbot{Player* m_target{};}g_aimbot;
struct Visuals{std::array<float,64>m_opacities{};void RenderGlow();};
'''
glow_post = r'''
int main(){static Player local,enemy;enemy.player=true;enemy.Entity::enemy=true;enemy.id=1;static Entity projectile;projectile.name="CInferno";static Glow manager;manager.m_object_definitions.values={{&enemy},{&projectile}};g_csgo.m_glow=&manager;g_cl.m_local=&local;g_menu.main.players.projectile_glow.value=true;Visuals v;v.m_opacities[0]=.8f;v.RenderGlow();auto&a=manager.m_object_definitions.values[0];auto&b=manager.m_object_definitions.values[1];assert(a.m_render_occluded&&a.m_alpha>.39f&&a.m_alpha<.41f);assert(b.m_render_occluded&&b.m_alpha==.5f&&b.m_color.x>0.f);}
'''

world = extract('visuals.cpp', 'void Visuals::ModulateWorld( )', '\nvoid Visuals::ThirdpersonThink(')
world_pre = r'''
#include <cassert>
#include <cstdint>
#include <string>
#define HASH(x) std::string(x)
namespace FNV1a{std::string get(const char* s){return std::string(s);}}
struct IMaterial{const char* group{};float r{},g{},b{},alpha{};const char* GetTextureGroupName(){return group;}void ColorModulate(float x,float y,float z){r=x;g=y;b=z;}void AlphaModulate(float x){alpha=x;}};
struct Materials{IMaterial world{"World textures"},prop{"StaticProp textures"};uint16_t FirstMaterial(){return 0;}uint16_t InvalidMaterial(){return 2;}uint16_t NextMaterial(uint16_t i){return i+1;}IMaterial* GetMaterial(uint16_t i){return i==0?&world:&prop;}};
struct Cvar{int value{-1};int GetInt(){return value;}void SetValue(int v){value=v;}};struct Csgo{Materials* m_material_system{};Cvar* r_DrawSpecificStaticProp{};}g_csgo;
struct Config{int value{};int get(){return value;}};struct Menu{struct{struct{Config world,transparent_props;}visuals;}main;}g_menu;struct Visuals{static void ModulateWorld();};
'''
world_post = r'''
int main(){static Materials m;static Cvar c;g_csgo={&m,&c};g_menu.main.visuals.world.value=1;Visuals::ModulateWorld();assert(c.value==0&&m.world.r==.17f&&m.prop.r==.5f&&m.prop.alpha==1.f);g_menu.main.visuals.world.value=0;Visuals::ModulateWorld();assert(c.value==-1&&m.world.r==1.f&&m.prop.r==1.f);g_menu.main.visuals.transparent_props.value=1;Visuals::ModulateWorld();assert(c.value==0&&m.prop.alpha==.85f);g_csgo.m_material_system=nullptr;Visuals::ModulateWorld();}
'''

marker = extract('visuals.cpp', 'void Visuals::Hitmarker3D( )', '\nvoid Visuals::NoSmoke(')
marker_pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include "impact_marker.h"
struct vec3_t{float x{},y{},z{};};struct vec2_t{float x{},y{};};struct Color{Color(int,int,int,int){}};
struct Config{bool value{true};bool get(){return value;}};struct Menu{struct{struct{Config hitmarker3d;}misc;}main;}g_menu;
struct Globals{float m_realtime{1.1f};};struct Csgo{Globals globals;Globals* m_globals{&globals};}g_csgo;struct Client{bool m_processing{true};}g_cl;
namespace render{int lines{};bool WorldToScreen(vec3_t p,vec2_t&out){out={p.x,p.y};return true;}void line(int,int,int,int,Color){++lines;}}
struct Visuals{impact_marker::state m_world_hitmarkers;void Hitmarker3D();};
'''
marker_post = r'''
int main(){Visuals v;v.m_world_hitmarkers.impact({10,10,0},1.f);v.m_world_hitmarkers.hurt({10,10,0},1.1f);v.Hitmarker3D();assert(render::lines==4);g_menu.main.misc.hitmarker3d.value=false;v.Hitmarker3D();assert(v.m_world_hitmarkers.markers().empty());}
'''

shot_source = (root / 'shots.cpp').read_text(encoding='utf-8')
a = shot_source.index('if ( g_menu.main.misc.hitmarker3d.get( ) && g_csgo.m_globals )', shot_source.index('void Shots::OnImpact'))
b = shot_source.index('// get prediction time at this point.', a)
impact_hook = shot_source[a:b]
a = shot_source.index('if ( group == HITGROUP_GENERIC )', shot_source.index('void Shots::OnHurt'))
b = shot_source.index('// if we hit a player, mark vis impacts.', a)
hurt_hook = shot_source[a:b]
hooks_pre = r'''
#include <cassert>
#include "impact_marker.h"
constexpr int HITGROUP_GENERIC=0;
struct vec3_t{float x{},y{},z{};};struct Player{vec3_t m_vecOrigin(){return{10,10,0};}};
struct Config{bool value{true};bool get(){return value;}};struct Menu{struct{struct{Config hitmarker3d;}misc;}main;}g_menu;
struct Globals{float m_realtime{1.f};};struct Csgo{Globals globals;Globals* m_globals{&globals};}g_csgo;
struct Visuals{impact_marker::state m_world_hitmarkers;}g_visuals;
void impact(vec3_t pos){
'''
hooks_middle = r'''
}
void hurt(int group,Player* target){
'''
hooks_post = r'''
}
int main(){Player p;impact({10,10,0});g_csgo.globals.m_realtime=1.1f;hurt(1,&p);assert(g_visuals.m_world_hitmarkers.markers().size()==1);g_visuals.m_world_hitmarkers.clear();hurt(1,&p);g_csgo.globals.m_realtime=1.2f;impact({10,10,0});assert(g_visuals.m_world_hitmarkers.markers().size()==1);g_visuals.m_world_hitmarkers.clear();g_menu.main.misc.hitmarker3d.value=false;hurt(1,&p);impact({10,10,0});assert(g_visuals.m_world_hitmarkers.markers().empty());}
'''

with tempfile.TemporaryDirectory(prefix='csgo-source-port-') as tmp:
    for name, code in [('antiaim', aa_pre+auto+real+aa_post), ('player_box',box_pre+box+box_post), ('record_valid',valid_pre+valid+valid_post), ('shot',shot_pre+shot+shot_post), ('network',network_pre+network+network_post), ('glow',glow_pre+glow+glow_post), ('world',world_pre+world+world_post), ('marker',marker_pre+marker+marker_post), ('marker_hooks',hooks_pre+impact_hook+hooks_middle+hurt_hook+hooks_post)]:
        src=Path(tmp)/(name+'.cpp');src.write_text(code,encoding='utf-8')
        for flag in ('-ffast-math','-fno-fast-math'):
            out=Path(tmp)/name
            subprocess.run(['g++','-std=c++17','-O2',flag,'-Wall','-Wextra','-Werror','-I',str(root),str(src),'-o',str(out)],check=True)
            subprocess.run([str(out)],check=True)
print('actual anti-aim, player visuals, fake-ping, and resolver checks passed')
