#!/usr/bin/env python3
"""Exercise the patched menu's real layout and control methods with a fake renderer."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/menu_ui_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
def source(name):
    return '\n'.join(line for line in (root / name).read_text().splitlines() if not line.startswith(('#include', '#pragma once'))) + '\n'

prefix = r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <sstream>
#include <iomanip>
#include <memory>
#include <string>
#include <vector>
#include "menu_layout.h"
#define __forceinline inline
#define XOR(value) value
constexpr int VK_LBUTTON=1,VK_INSERT=45;
struct Point{int x{},y{};};struct Rect{int x{},y{},w{},h{};};
struct Color{union{struct{std::uint8_t r,g,b,alpha;};std::uint32_t value;};Color(int red=0,int green=0,int blue=0,int a=255):r(red),g(green),b(blue),alpha(a){}std::uint8_t& a(){return alpha;}std::uint32_t& rgba(){return value;}static Color hsl_to_rgb(float,float,float){return{11,22,33,255};}};
namespace colors{Color white{255,255,255,255};}
struct Winapi{int clock{};int GetTickCount(){return ++clock;}}g_winapi;
struct Cursor{int x{},y{};void GetCursorPosition(int* a,int* b){*a=x;*b=y;}}cursor;
struct Globals{float m_frametime{1.f};}globals;
struct Surface{int CreateNewTextureID(bool){return 1;}void DrawSetTextureRGBA(int,Color*,int,int){}void DrawSetColor(Color){}void DrawSetTexture(int){}void DrawTexturedRect(int,int,int,int){}}surface;
struct Csgo{Cursor* m_input_system{&cursor};Globals* m_globals{&globals};Surface* m_surface{&surface};}g_csgo;
struct Client{int m_width{640},m_height{480};}g_cl;
namespace math{template<typename T>void clamp(T& x,T lo,T hi){x=std::max(lo,std::min(x,hi));}}
namespace render{enum StringFlags_t{ALIGN_LEFT,ALIGN_RIGHT,ALIGN_CENTER};struct FontSize{int m_width{},m_height{12};};struct Font{void string(int,int,Color,const std::string&,StringFlags_t=ALIGN_LEFT){}void wstring(int,int,Color,const std::wstring&,StringFlags_t=ALIGN_LEFT){}FontSize size(const std::string& s){return{int(s.size())*6,12};}};Font menu,menu_shade;void rect_filled(int,int,int,int,Color){}void rect(int,int,int,int,Color){}}
'''
keybind = r'''
class Keybind:public Element{friend class GUI;public:using ToggleCallback_t=void(*)();ToggleCallback_t m_toggle{};int get(){return -1;}};
'''
fixture = r'''
struct TestElement:Element{int draws{},clicks{};TestElement(){m_flags=ElementFlags::DRAW|ElementFlags::CLICK;m_type=ElementTypes::CHECKBOX;m_use_label=true;m_base_h=m_h=22;}void draw()override{++draws;}void think()override{}void click()override{++clicks;}Point pos(){return m_pos;}};
struct TestCheckbox:Checkbox{Point pos(){return m_pos;}};
struct TestSlider:Slider{Point pos(){return m_pos;}int width(){return m_w;}};
struct TestDropdown:Dropdown{Point pos(){return m_pos;}int width(){return m_w;}Rect popup(){return PopupRect();}};
struct TestMulti:MultiDropdown{Point pos(){return m_pos;}int width(){return m_w;}Rect popup(){return PopupRect();}};
struct TestColor:Colorpicker{Point pos(){return m_pos;}int width(){return m_w;}Rect popup(){return PopupRect();}};
void click_at(int x,int y){cursor.x=x;cursor.y=y;g_input.SetDown(VK_LBUTTON);g_gui.think();g_input.SetUp(VK_LBUTTON);g_gui.think();}
int main(){
 Form form;form.SetPosition(20,20);form.SetSize(760,560);Tab aim,other,visual;aim.SetTitle("aimbot");aim.SetNavigation(0,"Aimbot");other.SetTitle("resolver");other.SetNavigation(0,"Resolver");visual.SetTitle("players");visual.SetNavigation(2,"Players");form.RegisterTab(&aim);form.RegisterTab(&other);form.RegisterTab(&visual);
 std::array<TestElement,25> options;for(auto& e:options)aim.RegisterElement(&e);TestElement other_item;other.RegisterElement(&other_item);
 TestDropdown dropdown;std::vector<std::string> choices;for(int i=0;i<13;++i)choices.push_back("item "+std::to_string(i));dropdown.setup("choice","choice",choices);visual.RegisterElement(&dropdown);
 TestMulti multi;multi.setup("features","features",choices);visual.RegisterElement(&multi);
 TestColor color;color.setup("color","color",Color{5,6,7,77});visual.RegisterElement(&color);TestCheckbox check;check.setup("enable","enable");visual.RegisterElement(&check,1);TestSlider slider;slider.setup("amount","amount",0,100,true,0,0,1);visual.RegisterElement(&slider,1);
 g_gui.RegisterForm(&form,VK_INSERT);Colorpicker::init();g_gui.think();assert(form.GetFormRect().w<=640&&form.GetFormRect().h<=480);assert(options[0].draws>0&&options[20].draws==0);
 Rect next=form.GetNextPageRect();click_at(next.x+5,next.y+5);assert(options[15].draws>0);Point q=options[15].pos();Rect area=form.GetElementsRect();click_at(area.x+q.x+5,area.y+q.y+5);assert(options[15].clicks==1);click_at(next.x+5,next.y+5);for(const auto& option:options)assert(option.draws>0);
 Rect sub=form.GetSectionsRect();click_at(sub.x+sub.w*3/4,sub.y+8);assert(other_item.draws>0);
 Rect side=form.GetTabsRect();click_at(side.x+10,side.y+2*42+10);area=form.GetElementsRect();
 q=dropdown.pos();click_at(area.x+q.x+25,area.y+q.y+20);Rect pop=dropdown.popup();click_at(pop.x+10,pop.y+9*DROPDOWN_ITEM_HEIGHT+5);pop=dropdown.popup();click_at(pop.x+10,pop.y+3*DROPDOWN_ITEM_HEIGHT+5);assert(dropdown.get()==10);
 q=multi.pos();click_at(area.x+q.x+25,area.y+q.y+20);pop=multi.popup();click_at(pop.x+10,pop.y+DROPDOWN_ITEM_HEIGHT+5);assert(multi.get(0));pop=multi.popup();click_at(pop.x+10,pop.y+9*DROPDOWN_ITEM_HEIGHT+5);pop=multi.popup();click_at(pop.x+10,pop.y+3*DROPDOWN_ITEM_HEIGHT+5);assert(multi.get(10));
 // Close the multi-selector before opening the color control.
 click_at(area.x+5,area.y+5);q=color.pos();click_at(area.x+q.x+color.width()-5,area.y+q.y+5);pop=color.popup();assert(pop.x>=0&&pop.y>=0&&pop.x+pop.w<=640&&pop.y+pop.h<=480);click_at(pop.x+4,pop.y+4);Color chosen=color.get();assert(chosen.r==11&&chosen.g==22&&chosen.b==33&&chosen.a()==77);
 click_at(area.x+5,area.y+5);q=check.pos();click_at(area.x+q.x+5,area.y+q.y+5);assert(check.get());q=slider.pos();click_at(area.x+q.x+SLIDER_X_OFFSET+(slider.width()-SLIDER_X_OFFSET)*3/4,area.y+q.y+17);assert(slider.get()>60.f);
 g_input.SetDown(VK_INSERT);g_gui.think();g_input.SetUp(VK_INSERT);g_gui.think();assert(!form.m_open);g_input.SetDown(VK_INSERT);g_gui.think();g_input.SetUp(VK_INSERT);g_gui.think();assert(form.m_open);
}
'''
headers = ['element.h', 'tab.h', 'form.h']
code = prefix + '\n'.join(source(name) for name in headers) + keybind + source('gui.h')
code += '\n'.join(source(name) for name in ['checkbox.h', 'slider.h', 'dropdown.h', 'multidropdown.h', 'colorpicker.h'])
code += '\n'.join(source(name) for name in ['gui.cpp', 'form.cpp', 'checkbox.cpp', 'slider.cpp', 'dropdown.cpp', 'multidropdown.cpp', 'colorpicker.cpp']) + fixture
with tempfile.TemporaryDirectory(prefix='csgo-menu-test-') as tmp:
    src = Path(tmp) / 'menu.cpp'
    binary = Path(tmp) / 'menu-test'
    src.write_text(code)
    subprocess.run(['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Wno-reorder', '-Werror', '-I', str(root), str(src), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
print('actual menu navigation and popup checks passed')
