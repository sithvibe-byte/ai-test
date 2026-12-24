#!/usr/bin/env python3
"""Exercise actual ammo flag and glow code with mocked engine objects."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/raxt_visual_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
source = (root / 'visuals.cpp').read_text(encoding='utf-8')
start = source.index('void Visuals::RenderGlow( )')
glow = source[start:source.index('\nvoid Visuals::DrawHitboxMatrix(', start)]
start = source.index('            // Only display ammo for live, clip-based weapons.')
end = source.index('\n\t\t}', start)
ammo = source[start:end].replace('*it', 'flag')
pre = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <string>
#include <utility>
#include <vector>
#define XOR(x) x
#define HASH(x) 1
struct Color { int red{},green{},blue{},alpha{}; int r()const{return red;}int g()const{return green;}int b()const{return blue;} };
struct WeaponInfo{int m_max_clip1{};};
struct Weapon{WeaponInfo info{};int clip{};WeaponInfo* GetWpnData(){return &info;}int m_iClip1(){return clip;}};
struct Entity{bool player{},projectile{};bool IsPlayer(){return player;}bool is(int){return projectile;}template<class T>T as(){return static_cast<T>(this);}};
struct Player:Entity{int id{1};bool local{},is_enemy{},asleep{};Weapon* weapon{};int index(){return id;}bool m_bIsLocalPlayer(){return local;}bool enemy(Player*){return is_enemy;}bool dormant(){return asleep;}Weapon* GetActiveWeapon(){return weapon;}};
struct Vec{float x{},y{},z{};};
struct GlowObjectDefinition_t {Entity* m_entity{};bool m_render_occluded{},m_render_unoccluded{},m_render_full_bloom{};Vec m_color{};float m_alpha{};};
struct Definitions {std::vector<GlowObjectDefinition_t> data;int Count(){return int(data.size());}GlowObjectDefinition_t& operator[](int i){return data[i];}};
struct Glow {Definitions m_object_definitions;};struct Csgo{Glow glow;Glow* m_glow{&glow};}g_csgo;
struct Config{bool value{};bool get(){return value;}};struct Multi{bool value[2]{};bool get(int i){return value[i];}};
struct Slider{float value{60.f};float get(){return value;}};struct ColorOpt{Color value{};Color get(){return value;}};
struct Menu{struct{struct{Config glow_target,projectile_glow;Multi glow;ColorOpt glow_target_color,glow_enemy,glow_friendly,projectile_glow_color;Slider glow_blend,projectile_glow_blend;}players;}main;}g_menu;
struct Client{Player* m_local{};bool m_processing{true};}g_cl;struct Aimbot{Player* m_target{};}g_aimbot;
struct Visuals{float m_opacities[64]{};void RenderGlow();};
std::string ammo_flag(Player* player,int flag){std::vector<std::pair<std::string,Color>> flags;int low_alpha=100;
'''
post_ammo = r'''
return flags.empty()?std::string{}:flags.front().first;
}
'''
post = r'''
int main(){
 Player local,enemy,friendly;local.player=enemy.player=friendly.player=true;local.local=true;enemy.id=2;enemy.is_enemy=true;friendly.id=3;g_cl.m_local=&local;
 Weapon gun;gun.info.m_max_clip1=30;enemy.weapon=&gun;gun.clip=0;assert(ammo_flag(&enemy,6)=="NO AMMO");gun.clip=1;assert(ammo_flag(&enemy,6)=="LOW AMMO");gun.clip=2;assert(ammo_flag(&enemy,6)=="LOW AMMO");gun.clip=3;assert(ammo_flag(&enemy,6).empty());gun.clip=-1;assert(ammo_flag(&enemy,6).empty());gun.clip=0;enemy.asleep=true;assert(ammo_flag(&enemy,6).empty());enemy.asleep=false;gun.info.m_max_clip1=0;assert(ammo_flag(&enemy,6).empty());enemy.weapon=nullptr;assert(ammo_flag(&enemy,6).empty());
 auto& opt=g_menu.main.players;opt.glow_target.value=true;opt.glow_target_color.value={255,0,0,0};opt.glow_enemy.value={0,255,0,0};opt.glow_friendly.value={0,0,255,0};g_aimbot.m_target=&enemy;
 auto& defs=g_csgo.glow.m_object_definitions.data;defs.resize(2);defs[0].m_entity=&enemy;defs[1].m_entity=&friendly;Visuals visual;visual.m_opacities[1]=1;visual.m_opacities[2]=1;visual.RenderGlow();assert(defs[0].m_render_occluded&&defs[0].m_color.x==1&&defs[0].m_color.y==0&&std::fabs(defs[0].m_alpha-.6f)<.001f);assert(!defs[1].m_render_occluded);
 defs[0].m_render_occluded=false;g_cl.m_processing=false;visual.RenderGlow();assert(!defs[0].m_render_occluded);g_cl.m_processing=true;opt.glow_target.value=false;visual.RenderGlow();assert(!defs[0].m_render_occluded);opt.glow.value[0]=true;opt.glow.value[1]=true;visual.RenderGlow();assert(defs[0].m_color.y==1&&defs[1].m_color.z==1);
 g_aimbot.m_target=&friendly;opt.glow_target.value=true;visual.RenderGlow();assert(defs[1].m_color.z==1);
 Entity projectile;projectile.projectile=true;defs.resize(1);defs[0]={};defs[0].m_entity=&projectile;opt.projectile_glow.value=true;opt.projectile_glow_color.value={255,255,0,0};visual.RenderGlow();assert(defs[0].m_render_occluded&&defs[0].m_color.y==1);
}
'''
with tempfile.TemporaryDirectory(prefix='raxt-visual-') as tmp:
    path = Path(tmp) / 'test.cpp'
    path.write_text(pre + ammo + post_ammo + glow + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', str(path), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('target, enemy, friendly and projectile glow and ammo flags passed')
