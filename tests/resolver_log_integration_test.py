#!/usr/bin/env python3
"""Compile the patched formatter and notification path with mock engine output."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
source = (root / 'shots.cpp').read_text(encoding='utf-8')
logger = source[source.index('namespace {\nconst char* resolver_hypothesis_name'):source.index('\nvoid Shots::OnShotFire(')]
pre = r'''
#include <array>
#include <cassert>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <memory>
#include <string>
#include <vector>
#include "adaptive_resolver.h"
#include <tinyformat.h>
#define XOR(value) value
#define __forceinline inline
struct Color {int alpha{255};int& a(){return alpha;}};
namespace colors {Color white,burgundy;}
struct Globals {float m_frametime{};};
struct Cvar {std::vector<std::string> output;void ConsoleColorPrintf(Color,const char* fmt,...){assert(std::strcmp(fmt,"%s")==0||std::strcmp(fmt,"[supremacy] ")==0);char buf[512];va_list args;va_start(args,fmt);std::vsnprintf(buf,sizeof(buf),fmt,args);va_end(args);output.emplace_back(buf);}};
struct player_info_t {char m_name[128]{};};
struct Engine {bool available{true};bool GetPlayerInfo(int,player_info_t* info){if(!available)return false;std::strcpy(info->m_name,"test %n\nname");return true;}};
struct Csgo {Cvar* m_cvar{};Globals* m_globals{};Engine* m_engine{};} g_csgo;
namespace math {void clamp(float& v,float lo,float hi){if(v<lo)v=lo;if(v>hi)v=hi;}}
namespace render {struct Font {struct {int m_height{12};}m_size;std::vector<std::string> lines;void string(int,int,Color,const std::string& line){lines.push_back(line);}}menu_shade;}
#include "notify.h"
Notify g_notify;
struct LagRecord {int m_resolver_hypothesis{-1};};
struct ShotRecord {int m_target_index{4},m_aimed_hitgroup{1};std::string m_log_target_name;std::shared_ptr<LagRecord>m_record;};
struct Shots {std::array<std::string,8>m_groups{"body","head","chest","stomach","left arm","right arm","left leg","right leg"};void LogShot(const ShotRecord&,const char*,const std::string&);};
'''
post = r'''
int main(){
 Cvar cvar;Globals globals;Engine engine;g_csgo={&cvar,&globals,&engine};
 Shots shots;ShotRecord shot;shot.m_log_target_name=resolver_player_name(4);shot.m_record=std::make_shared<LagRecord>();shot.m_record->m_resolver_hypothesis=adaptive_resolver::twist_positive;
 shots.LogShot(shot,"miss?","possible resolver / pose");
 assert(cvar.output.size()==2&&cvar.output[0]=="[supremacy] ");
 assert(cvar.output[1].find("test %n name")!=std::string::npos);
 assert(cvar.output[1].find("aimed head | twist positive | possible resolver / pose")!=std::string::npos);
 g_notify.think();assert(render::menu_shade.lines.size()==1&&render::menu_shade.lines[0]==cvar.output[1]);
 engine.available=false;shot.m_log_target_name=resolver_player_name(4);shot.m_record.reset();shot.m_aimed_hitgroup=99;shots.LogShot(shot,"hit","chest for 40 (60 remaining)");
 assert(cvar.output.back().find("player #4 | aimed unknown | none / manual | chest for 40")!=std::string::npos);
}
'''
with tempfile.TemporaryDirectory(prefix='resolver-log-') as temp:
    cpp = Path(temp) / 'test.cpp'
    cpp.write_text(pre + logger + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(temp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-isystem', str(root), str(cpp), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('resolver log formatting and on-screen/console output passed')
