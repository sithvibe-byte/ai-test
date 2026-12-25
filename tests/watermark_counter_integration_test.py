#!/usr/bin/env python3
"""Compile the real HUD and death-event handlers with deterministic game mocks."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
client = (root / 'client.cpp').read_text(encoding='utf-8')
events = (root / 'events.cpp').read_text(encoding='utf-8')
hud = client[client.index('void Client::DrawHUD('):client.index('\nvoid Client::KillFeed(')]
death = events[events.index('void events::player_death('):events.index('\nvoid events::player_given_c4(')]
pre = r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <ctime>
#include <cstring>
#include <iomanip>
#include <limits>
#include <sstream>
#include <string>
#include "tinyformat.h"
#define XOR(x) x
#define HASH(x) x
struct Color {int r,g,b,a;};
namespace render {
struct FontSize_t {int m_width{},m_height{};};
struct Font {std::string drawn;FontSize_t size(const std::string& s){return{static_cast<int>(s.size()),12};}void string(int,int,Color,const std::string& s,int){drawn=s;}}hud;
constexpr int ALIGN_RIGHT=1;int rectangles{};void rect_filled(int,int,int,int,Color){++rectangles;}
}
struct Globals{float m_interval{1.f/64.f};};
struct Engine {bool ingame{true};bool IsInGame(){return ingame;}int GetPlayerForUserID(int id){return id;}int GetLocalPlayer(){return 1;}};
struct Csgo {Engine* m_engine{};Globals* m_globals{};}g_csgo;
struct Client {std::uint32_t m_headshot_kills{};int m_width{1920};float m_latency{.05f};void DrawHUD();}g_cl;
struct Visuals{std::array<float,64>m_opacities{};std::array<bool,64>m_draw{};}g_visuals;
struct Value {int value{};int GetInt(){return value;}bool GetBool(){return value!=0;}};
struct Keys {Value victim{2},attacker{1},headshot{1};bool missing_victim{},missing_attacker{},missing_headshot{};Value* FindKey(const char* key){if(!std::strcmp(key,"userid"))return missing_victim?nullptr:&victim;if(!std::strcmp(key,"attacker"))return missing_attacker?nullptr:&attacker;return missing_headshot?nullptr:&headshot;}};
struct IGameEvent {Keys* m_keys{};};namespace events {void player_death(IGameEvent*);}
'''
post = r'''
int main(){Engine engine;Globals globals;g_csgo={&engine,&globals};Keys keys;IGameEvent event{&keys};
 g_cl.DrawHUD();assert(render::hud.drawn.find("aipower.net | ai taps: 0 | rtt: 50ms | rate: 64 | ")==0&&render::rectangles==1);
 g_visuals.m_opacities[1]=.7f;g_visuals.m_draw[1]=true;events::player_death(&event);assert(g_cl.m_headshot_kills==1&&g_visuals.m_opacities[1]==0&&!g_visuals.m_draw[1]);
 keys.headshot.value=0;events::player_death(&event);keys.headshot.value=1;keys.attacker.value=3;events::player_death(&event);keys.attacker.value=1;keys.victim.value=1;events::player_death(&event);assert(g_cl.m_headshot_kills==1);
 keys.victim.value=0;events::player_death(&event);keys.victim.value=65;events::player_death(&event);keys.victim.value=2;keys.missing_attacker=true;events::player_death(&event);keys.missing_attacker=false;keys.missing_headshot=true;events::player_death(&event);keys.missing_headshot=false;keys.missing_victim=true;events::player_death(&event);events::player_death(nullptr);assert(g_cl.m_headshot_kills==1);
 keys.missing_victim=false;g_cl.m_headshot_kills=std::numeric_limits<std::uint32_t>::max();events::player_death(&event);assert(g_cl.m_headshot_kills==std::numeric_limits<std::uint32_t>::max());
 g_cl.m_headshot_kills=5;g_cl.DrawHUD();assert(render::hud.drawn.find("aipower.net | ai taps: 5 | ")==0);
 engine.ingame=false;const int before=render::rectangles;g_cl.DrawHUD();assert(render::rectangles==before);
}
'''
with tempfile.TemporaryDirectory(prefix='watermark-test-') as tmp:
    src = Path(tmp) / 'test.cpp'
    src.write_text(pre + hud + death + post)
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++','-std=c++17','-O2',flag,'-Wall','-Wextra','-Werror','-isystem',str(root),str(src),'-o',str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
print('watermark rendering and local headshot counter passed')
