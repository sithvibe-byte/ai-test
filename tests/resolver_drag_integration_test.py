#!/usr/bin/env python3
"""Exercise actual mouse override selection, record safety, and arrow drawing."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/resolver_drag_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
source = (root / 'resolver.cpp').read_text(encoding='utf-8')
methods = source[source.index('void Resolver::UpdateMouse('):source.index('float Resolver::GetAwayAngle(')]
paint = (root / 'client.cpp').read_text(encoding='utf-8').split('void Client::OnPaint( ) {', 1)[1].split('void Client::OnMapload( )', 1)[0]
assert paint.index('g_gui.think( )') < paint.index('g_resolver.UpdateOverride( )') < paint.index('g_resolver.DrawOverride( )')
pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <deque>
#include <memory>
#include <vector>
#include "resolver_controls.h"
#include "adaptive_resolver.h"
struct vec2_t { float x{}, y{}; };
struct vec3_t { float x{}, y{}, z{}; vec3_t operator-(vec3_t b) const{return{x-b.x,y-b.y,z-b.z};}vec3_t operator+(vec3_t b) const{return{x+b.x,y+b.y,z+b.z};}float normalize(){float d=std::sqrt(x*x+y*y+z*z);if(d){x/=d;y/=d;z/=d;}return d;}float dot(vec3_t b){return x*b.x+y*b.y+z*b.z;} };
struct ang_t {float x{},y{},z{};};
struct Player {bool valid{true};vec3_t center{};float body{};ang_t eye{};bool alive(){return valid;}vec3_t WorldSpaceCenter(){return center;}vec3_t GetShootPosition(){return{};}float& m_flLowerBodyYawTarget(){return body;}ang_t& m_angEyeAngles(){return eye;}};
struct LagRecord {bool asleep{},immune_value{},valid_value{true},m_setup{true},m_shot{};int m_lag{},m_mode{},m_resolver_hypothesis{-1},m_resolver_context{-1};std::uint32_t m_resolver_feedback_revision{};float m_sim_time{},m_body{},m_network_yaw{};ang_t m_eye_angles{};bool dormant(){return asleep;}bool immune(){return immune_value;}bool valid(){return valid_value;}};
struct AimPlayer {Player* m_player{};std::deque<std::shared_ptr<LagRecord>> m_records;adaptive_resolver::state m_resolver_state; LagRecord* selected{}; LagRecord* GetOverrideRecord(){return selected;} };
struct GUI {bool m_open{};} g_gui;
struct Config {int value{};int get(){return value;}};
struct Menu {struct {struct {Config override_key,override_mode;} resolver_extra;} main;} g_menu;
struct Input {bool down{};bool GetKeyState(int){return down;}} g_input;
struct Engine {ang_t view{};bool in_game{true};bool IsInGame(){return in_game;}void GetViewAngles(ang_t& a){a=view;}} engine;
struct EntList {Player* entries[65]{};template<class T>T GetClientEntity(int i){return static_cast<T>(entries[i]);}} ents;
struct Globals {int m_max_clients{64};} globals;
struct Csgo {Engine* m_engine{&engine};EntList* m_entlist{&ents};Globals* m_globals{&globals};}g_csgo;
struct Client {Player* m_local{};bool m_processing{true};}g_cl;
struct Aimbot {bool IsValidTarget(Player* p){return p&&p->valid;}} g_aimbot;
namespace math {void AngleVectors(ang_t a,vec3_t* v){float r=a.y*.0174532925199f;*v={std::cos(r),std::sin(r),0};}float deg_to_rad(float a){return a*.0174532925199f;}float NormalizedAngle(float a){return std::remainder(a,360.f);}}
namespace Modes {enum {RESOLVE_BODY=1};}
struct Color {int r,g,b,a;};
namespace render {struct Line{vec2_t a,b;};std::vector<Line> lines;bool WorldToScreen(vec3_t p,vec2_t& o){o={p.x,p.y};return true;}void line(vec2_t a,vec2_t b,Color){lines.push_back({a,b});}}
struct Resolver {resolver_controls::key_state m_override_key{};bool m_override_active{};Player* m_override_target{};int m_override_index{};resolver_controls::yaw_drag m_override_yaw{};void UpdateMouse(int);bool ShouldOverride(Player*)const;bool MatchesOverride(Player*,LagRecord*)const;void UpdateOverride();void DrawOverride();LagRecord* FindIdealRecord(AimPlayer*);LagRecord* FindLastRecord(AimPlayer*);};
'''
post = r'''
int main(){
 Player local,first,second;first.center={100,0,0};first.body=30;second.center={100,100,0};second.body=90;g_cl.m_local=&local;ents.entries[1]=&first;ents.entries[2]=&second;
 Resolver r;g_menu.main.resolver_extra.override_key.value=10;r.UpdateOverride();assert(!r.m_override_active);
 g_input.down=true;r.UpdateOverride();assert(r.ShouldOverride(&first)&&!r.ShouldOverride(&second)&&r.m_override_yaw.yaw==30);
 r.UpdateMouse(80);assert(r.m_override_yaw.yaw==10);engine.view.y=45;r.UpdateOverride();assert(r.ShouldOverride(&first));
 r.DrawOverride();assert(render::lines.size()==3);assert(std::fabs(render::lines[0].b.y + std::cos(math::deg_to_rad(10-45))*26)<.01f);
 // Facing directly along the selected yaw must still draw a visible arrow.
 render::lines.clear();engine.view.y=10;r.DrawOverride();assert(render::lines.size()==3);assert(std::fabs(render::lines[0].b.x-render::lines[0].a.x)<.01f);assert(std::fabs(render::lines[0].b.y-render::lines[0].a.y+26)<.01f);
 render::lines.clear();engine.view.y=190;r.DrawOverride();assert(render::lines.size()==3);assert(std::fabs(render::lines[0].b.y-render::lines[0].a.y-26)<.01f);engine.view.y=45;
 AimPlayer data;data.m_player=&first;auto newest=std::make_shared<LagRecord>();auto older=std::make_shared<LagRecord>();newest->m_eye_angles.y=10;older->m_eye_angles.y=10;data.m_records={newest,older};data.selected=newest.get();assert(r.MatchesOverride(&first,newest.get()));assert(r.FindIdealRecord(&data)==newest.get());assert(!r.FindLastRecord(&data));
 newest->m_eye_angles.y=30;data.selected=nullptr;assert(!r.MatchesOverride(&first,newest.get())&&!r.FindIdealRecord(&data));newest->m_eye_angles.y=std::numeric_limits<float>::quiet_NaN();assert(!r.MatchesOverride(&first,newest.get()));newest->m_eye_angles.y=10;
 g_gui.m_open=true;r.UpdateMouse(-80);assert(r.m_override_yaw.yaw==10);g_gui.m_open=false;
 first.valid=false;r.UpdateOverride();assert(r.ShouldOverride(&second)&&r.m_override_yaw.yaw==90);
 g_input.down=false;r.UpdateOverride();assert(!r.m_override_active&&!r.m_override_yaw.valid);r.UpdateMouse(20);assert(!r.m_override_yaw.valid);
 data.m_player=&first;newest->m_eye_angles.y=30;assert(r.FindIdealRecord(&data)==newest.get()&&r.FindLastRecord(&data)==older.get());
 // An older body-update snapshot normally outranks the newest record.
 newest->m_sim_time=10.1f;newest->m_eye_angles.y=30.f;older->m_sim_time=10.f;older->m_mode=Modes::RESOLVE_BODY;older->m_resolver_hypothesis=adaptive_resolver::body;older->m_resolver_context=adaptive_resolver::standing;older->m_eye_angles.y=10.f;older->m_body=10.f;older->m_network_yaw=50.f;
 auto oldest=std::make_shared<LagRecord>(*older);oldest->m_sim_time=9.95f;data.m_records={newest,older,oldest};
 assert(r.FindIdealRecord(&data)==older.get());
 data.m_resolver_state.add_feedback(5,adaptive_resolver::standing,adaptive_resolver::body,10.f,10.f,50.f,10.f,false);
 assert(r.FindIdealRecord(&data)==newest.get()&&r.FindLastRecord(&data)==newest.get());
 // A record with a later simulation time can still predate feedback processing.
 newest->m_eye_angles.y=10.f;newest->m_body=10.f;newest->m_network_yaw=50.f;newest->m_resolver_context=adaptive_resolver::standing;newest->m_resolver_hypothesis=adaptive_resolver::body;
 assert(r.FindIdealRecord(&data)==newest.get()&&r.FindLastRecord(&data)==nullptr);
 newest->m_resolver_feedback_revision=data.m_resolver_state.feedback_revision;assert(r.FindIdealRecord(&data)==newest.get()&&r.FindLastRecord(&data)==newest.get());
 newest->m_resolver_hypothesis=-1;newest->m_eye_angles.y=30.f;
 older->m_shot=true;older->m_lag=1;assert(r.FindIdealRecord(&data)==older.get()&&r.FindLastRecord(&data)==older.get());older->m_shot=false;
 data.m_resolver_state.add_feedback(5,adaptive_resolver::standing,adaptive_resolver::body,10.f,10.f,50.f,10.f,true);
 assert(r.FindIdealRecord(&data)==older.get()&&r.FindLastRecord(&data)==oldest.get());
 data.m_resolver_state.add_feedback(6,adaptive_resolver::standing,adaptive_resolver::body,10.f,10.f,50.f,10.f,false);
 data.m_records={older};assert(r.FindIdealRecord(&data)==older.get()&&r.FindLastRecord(&data)==nullptr);
 // A reliable short-lag shot and a manual override retain their existing priority.
 data.m_records={newest,older};data.selected=newest.get();newest->m_shot=true;newest->m_lag=1;assert(r.FindIdealRecord(&data)==newest.get());newest->m_shot=false;
 r.m_override_active=true;r.m_override_target=&first;r.m_override_yaw.begin(10.f);newest->m_eye_angles.y=10.f;newest->m_body=10.f;newest->m_network_yaw=50.f;newest->m_resolver_context=adaptive_resolver::standing;newest->m_resolver_hypothesis=adaptive_resolver::body;
 data.m_resolver_state.add_feedback(7,adaptive_resolver::standing,adaptive_resolver::body,10.f,10.f,50.f,10.1f,false);
 assert(r.FindIdealRecord(&data)==newest.get()&&r.FindLastRecord(&data)==nullptr);
}
'''
with tempfile.TemporaryDirectory(prefix='csgo-resolver-drag-') as tmp:
    path = Path(tmp) / 'integration.cpp'
    path.write_text(pre + methods + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        binary = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(path), '-o', str(binary)], check=True)
        subprocess.run([str(binary)], check=True)
print('mouse override target locking, records, and direction arrow passed')
