#!/usr/bin/env python3
"""Exercise shot recoil alignment and target/wall trace ordering."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] not in ('shot', 'clip')):
    raise SystemExit('Usage: python3 tests/aim_alignment_integration_test.py <patched-upstream> [shot|clip]')
root = Path(sys.argv[1])
aim = (root / 'aimbot.cpp').read_text(encoding='utf-8')
apply = aim[aim.index('void Aimbot::apply( )'):]
pre = r'''
#include <cassert>
#include <cmath>
#include <limits>
#include "feature_helpers.h"
constexpr int IN_ATTACK=1,IN_ATTACK2=2,REVOLVER=64;
struct ang_t{float x{},y{},z{};ang_t operator*(float f)const{return{x*f,y*f,z*f};}ang_t&operator-=(const ang_t&a){x-=a.x;y-=a.y;z-=a.z;return *this;}};
struct Cmd{int m_buttons{},m_tick{};ang_t m_view_angles{};};struct Player{ang_t punch{2,1,0};ang_t m_aimPunchAngle(){return punch;}};struct LagRecord{float m_pred_time{2};};
struct Client{Cmd* m_cmd{};bool* m_packet{};Player* m_local{};int m_weapon_id{},m_lag{},m_max_lag{14};float m_lerp{.1f};bool m_shot{};}g_cl;
struct Config{bool v{};bool get(){return v;}};struct Menu{struct{struct{Config silent,norecoil;}aimbot;}main;}g_menu;
struct Cvar{float value{2};float GetFloat(){return value;}};struct Engine{ang_t view{};void SetViewAngles(ang_t a){view=a;}};struct Csgo{Cvar* weapon_recoil_scale{};Engine* m_engine{};}g_csgo;
struct Shots{int count{};void OnShotFire(Player*,float,int,LagRecord*){++count;}}g_shots;namespace game{int TIME_TO_TICKS(float t){return int(t*64+.5f);}}
struct Aimbot{unsigned m_body_preference_shots{};Player* m_target{};LagRecord* m_record{};ang_t m_angle{10,20,0};float m_damage{};int m_hitgroup{};void apply();};
'''
post = r'''
int main(){static Cmd cmd;static Player player,target;static LagRecord record;static Cvar scale;static Engine engine;static bool packet=true;g_cl.m_cmd=&cmd;g_cl.m_local=&player;g_cl.m_packet=&packet;g_csgo={&scale,&engine};Aimbot bot;
 cmd.m_buttons=IN_ATTACK;cmd.m_view_angles={10,20,0};bot.apply();assert(cmd.m_view_angles.x==10&&cmd.m_view_angles.y==20&&g_shots.count==0&&bot.m_body_preference_shots==0);
 bot.m_target=&target;bot.m_record=&record;cmd.m_view_angles={0,0,0};bot.apply();assert(cmd.m_view_angles.x==6&&cmd.m_view_angles.y==18&&g_shots.count==1&&cmd.m_tick==134&&bot.m_body_preference_shots==1);assert(cmd.m_view_angles.x+player.punch.x*scale.value==bot.m_angle.x);
 g_menu.main.aimbot.norecoil.v=true;cmd.m_view_angles={0,0,0};bot.apply();assert(cmd.m_view_angles.x==6&&cmd.m_view_angles.y==18&&g_shots.count==2);
 bot.m_target=nullptr;bot.m_record=nullptr;cmd.m_view_angles={10,20,0};bot.apply();assert(cmd.m_view_angles.x==6&&cmd.m_view_angles.y==18);
 bot.m_target=&target;bot.m_record=&record;g_menu.main.aimbot.norecoil.v=false;cmd.m_buttons=IN_ATTACK2;g_cl.m_weapon_id=0;cmd.m_view_angles={3,4,0};bot.apply();assert(cmd.m_view_angles.x==3&&cmd.m_view_angles.y==4&&bot.m_body_preference_shots==2);
 g_cl.m_weapon_id=REVOLVER;bot.apply();assert(cmd.m_view_angles.x==6&&cmd.m_view_angles.y==18);g_csgo.weapon_recoil_scale=nullptr;bot.apply();assert(cmd.m_view_angles.x==10&&cmd.m_view_angles.y==20);
 g_csgo.weapon_recoil_scale=&scale;player.punch.x=std::numeric_limits<float>::quiet_NaN();bot.apply();assert(cmd.m_view_angles.x==10&&cmd.m_view_angles.y==20);
}
'''
pen = (root / 'penetration.cpp').read_text(encoding='utf-8')
a = pen.index('void penetration::ClipTraceToPlayer(');b = pen.index('\nbool penetration::run(',a)
clip = pen[a:b]
matches = re.findall(r'ClipTraceToPlayer\( start, .*?, CS_MASK_SHOOT \| CONTENTS_HITBOX, &trace, in->m_target, -60.f \);', pen)
if len(matches) != 1:
    raise SystemExit('Expected exactly one target clip call')
call = matches[0]
clip_pre = r'''
#include <cassert>
#include <cmath>
#include <cstdint>
#include "feature_helpers.h"
constexpr uint32_t CS_MASK_SHOOT=1,CONTENTS_HITBOX=2;
struct vec3_t{float x{},y{},z{};vec3_t operator+(vec3_t b)const{return{x+b.x,y+b.y,z+b.z};}vec3_t operator-(vec3_t b)const{return{x-b.x,y-b.y,z-b.z};}vec3_t operator*(float f)const{return{x*f,y*f,z*f};}float dot(vec3_t b)const{return x*b.x+y*b.y+z*b.z;}float length()const{return std::sqrt(dot(*this));}float normalize(){float n=length();if(n>0){x/=n;y/=n;z/=n;}return n;}};
struct Player{vec3_t pos{};vec3_t m_vecOrigin(){return pos;}vec3_t m_vecMins(){return{};}vec3_t m_vecMaxs(){return{};}};
struct CGameTrace{float m_fraction{1.f};Player* m_entity{};};struct Ray{vec3_t start{},end{};Ray()=default;Ray(vec3_t a,vec3_t b):start(a),end(b){}};
struct Trace{void ClipRayToEntity(Ray ray,uint32_t,Player* p,CGameTrace* out){const float length=ray.end.x-ray.start.x;const float dist=p->pos.x-ray.start.x;out->m_fraction=dist<=length?dist/length:1.f;out->m_entity=out->m_fraction<1.f?p:nullptr;}};
struct Csgo{Trace trace;Trace* m_engine_trace{&trace};}g_csgo;
namespace penetration{void ClipTraceToPlayer(const vec3_t&,const vec3_t&,uint32_t,CGameTrace*,Player*,float);}
'''
clip_middle = r'''
namespace penetration {struct Input{Player* m_target;};void run_target(vec3_t start,vec3_t end,CGameTrace& trace,Input* in){vec3_t dir{1,0,0};
'''
clip_post = r'''
}}
int main(){Player player;penetration::Input input{&player};vec3_t start{0,0,0},end{100,0,0};CGameTrace wall;
 player.pos={52,0,0};wall.m_fraction=.5f;penetration::run_target(start,end,wall,&input);assert(wall.m_entity==nullptr&&wall.m_fraction==.5f);
 player.pos={48,0,0};wall.m_fraction=.5f;penetration::run_target(start,end,wall,&input);assert(wall.m_entity==&player&&std::fabs(wall.m_fraction-.48f)<.0001f);
 player.pos={101,0,0};wall={};penetration::run_target(start,end,wall,&input);assert(wall.m_entity==nullptr);
}
'''
with tempfile.TemporaryDirectory(prefix='csgo-aim-align-') as tmp:
    for name, code in [('shot',pre+apply+post),('clip',clip_pre+clip+clip_middle+call+clip_post)]:
        if len(sys.argv) == 3 and sys.argv[2] != name:
            continue
        src=Path(tmp)/(name+'.cpp');src.write_text(code,encoding='utf-8')
        for flag in ('-ffast-math','-fno-fast-math'):
            out=Path(tmp)/name
            subprocess.run(['g++','-std=c++17','-O2',flag,'-Wall','-Wextra','-Wno-unused-variable','-Werror','-I',str(root),str(src),'-o',str(out)],check=True)
            subprocess.run([str(out)],check=True)
print('shot recoil alignment and target/wall trace ordering passed')
