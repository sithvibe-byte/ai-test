#!/usr/bin/env python3
"""Check that the real penetration-crosshair probe only runs when displayed."""
from pathlib import Path
import subprocess
import sys
import tempfile
root=Path(sys.argv[1]).resolve()
source=(root/'client.cpp').read_text(encoding='utf-8')
start=source.index('// run autowall once for penetration crosshair')
fragment=source[start:source.index('// can the player fire.',start)]
pre=r'''
#include <cassert>
constexpr int WEAPONTYPE_KNIFE=1,WEAPONTYPE_C4=2,WEAPONTYPE_GRENADE=3;
struct vec3_t {float x{},y{},z{};vec3_t operator+(vec3_t v)const{return{x+v.x,y+v.y,z+v.z};}vec3_t operator*(float n)const{return{x*n,y*n,z*n};}};
struct Player{};struct WeaponInfo{float m_range{1000.f};};
struct Config {bool value{};bool get(){return value;}};struct Menu {struct {struct {Config pen_crosshair;}visuals;}main;}g_menu;
namespace penetration {
struct PenetrationInput_t {Player* m_from{};Player* m_target{};vec3_t m_pos{};float m_damage{},m_damage_pen{};bool m_can_pen{};};
struct PenetrationOutput_t {int marker{};};int calls{};
bool run(PenetrationInput_t* in,PenetrationOutput_t* out){++calls;assert(in->m_from&&in->m_target==nullptr&&in->m_pos.x==1000.f&&in->m_damage==1.f&&in->m_damage_pen==1.f&&in->m_can_pen);out->marker=42;return true;}
}
struct Client {int m_weapon_type{};Player* m_local{};WeaponInfo* m_weapon_info{};vec3_t m_shoot_pos{},m_forward_dir{1,0,0};penetration::PenetrationOutput_t m_pen_data{};void probe();};
void Client::probe(){penetration::PenetrationOutput_t tmp_pen_data{};
'''
post=r'''
}
int main(){Player p;WeaponInfo info;Client c;c.m_local=&p;c.m_weapon_info=&info;c.m_pen_data.marker=9;c.probe();assert(penetration::calls==0&&c.m_pen_data.marker==0);
 g_menu.main.visuals.pen_crosshair.value=true;c.probe();assert(penetration::calls==1&&c.m_pen_data.marker==42);
 for(int type=WEAPONTYPE_KNIFE;type<=WEAPONTYPE_GRENADE;++type){c.m_weapon_type=type;c.probe();assert(penetration::calls==1&&c.m_pen_data.marker==0);}
 c.m_weapon_type=0;c.probe();assert(penetration::calls==2&&c.m_pen_data.marker==42);
}
'''
with tempfile.TemporaryDirectory(prefix='crosshair-probe-') as temp:
 p=Path(temp);(p/'test.cpp').write_text(pre+fragment+post,encoding='utf-8')
 for flag in ('-ffast-math','-fno-fast-math'):
  exe=p/'test';subprocess.run(['g++','-std=c++17','-O2',flag,'-Wall','-Wextra','-Werror',str(p/'test.cpp'),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
print('crosshair probe skips unused traces and preserves enabled output')
