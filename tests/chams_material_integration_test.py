#!/usr/bin/env python3
"""Exercise actual player and viewmodel cham tint, layering, and state restoration."""
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) != 2:
    raise SystemExit('Usage: python3 tests/chams_material_integration_test.py <patched-upstream>')
root = Path(sys.argv[1]).resolve()
chams = (root / 'chams.cpp').read_text(encoding='utf-8')
header = (root / 'chams.h').read_text(encoding='utf-8')
weapon = (root / 'modelrender.cpp').read_text(encoding='utf-8')
flags = header[header.index('class ScopedChamFlags'):header.index('\nclass Chams')]
setters = chams[chams.index('void Chams::SetColor('):chams.index('void Chams::init(')]
player = chams[chams.index('void Chams::RenderPlayer('):chams.index('\nbool Chams::SortPlayers(')]
weapon = weapon[weapon.index('void Hooks::DrawModelExecute('):]
pre = r'''
#include <cassert>
#include <cmath>
#include <cstdint>
#include <vector>
#include "feature_helpers.h"
#define XOR(x) x
constexpr int MATERIAL_VAR_ZNEARER=1,MATERIAL_VAR_NOFOG=2,MATERIAL_VAR_IGNOREZ=4,MATERIAL_VAR_WIREFRAME=8;
struct Color {int red{},green{},blue{},alpha{255};int r()const{return red;}int g()const{return green;}int b()const{return blue;}};namespace colors {Color white{255,255,255};}
struct IMaterialVar {float rgb[3]{.1f,.2f,.3f};void GetVecValue(float* out,int count){assert(count==3);for(int i=0;i<3;i++)out[i]=rgb[i];}void SetVecValue(float a,float b,float c){rgb[0]=a;rgb[1]=b;rgb[2]=c;}};
struct IMaterial {int flags{};bool has_tint{true};IMaterialVar tint;bool GetFlag(int f){return(flags&f)!=0;}void SetFlag(int f,bool x){if(x)flags|=f;else flags&=~f;}void ColorModulate(Color){}void AlphaModulate(float){}IMaterialVar* FindVar(const char*,bool* found){*found=has_tint;return has_tint?&tint:nullptr;}};
struct RenderView {float rgb[3]{.2f,.3f,.4f},blend{.6f};void GetColorModulation(float* out){for(int i=0;i<3;i++)out[i]=rgb[i];}float GetBlend(){return blend;}void SetColorModulation(Color c){rgb[0]=c.r()/255.f;rgb[1]=c.g()/255.f;rgb[2]=c.b()/255.f;}void SetColorModulation(float* x){for(int i=0;i<3;i++)rgb[i]=x[i];}void SetBlend(float x){blend=x;}};
struct Studio {IMaterial* m_pForcedMaterial{};void ForcedMaterialOverride(IMaterial* m){m_pForcedMaterial=m;}};
struct Csgo {Studio studio;RenderView view;Studio* m_studio_render{&studio};RenderView* m_render_view{&view};}g_csgo;
struct Config {int value{};int get(int index=0){return(index==0?value:(value>>index))&1;}};
struct Number {float value{};float get(){return value;}};
struct ColorConfig {Color value{80,140,200,255};Color get(){return value;}};
struct Menu {struct {struct {Config chams_local_scope,chams_local,chams_enemy,chams_friendly,chams_enemy_history;Number chams_local_material,chams_enemy_material,chams_friendly_material,chams_local_blend,chams_enemy_blend,chams_friendly_blend;ColorConfig chams_local_col,chams_enemy_invis,chams_enemy_vis,chams_friendly_invis,chams_friendly_vis;}players;struct {Config lby_ghost,twist_ghost,local_flat,weapon_chams;Number weapon_material,weapon_layering,weapon_blend,weapon_overlay_blend;ColorConfig lby_ghost_color,twist_ghost_color,weapon_color;}visual_extras;}main;}g_menu;
struct Draw {IMaterial* material;int flags;float blend,tint[3],color[3];};std::vector<Draw> draws;
void capture(){IMaterial* m=g_csgo.studio.m_pForcedMaterial;Draw d{m,m?m->flags:0,g_csgo.view.blend,{},{}};for(int i=0;i<3;i++){d.tint[i]=m?m->tint.rgb[i]:0;d.color[i]=g_csgo.view.rgb[i];}draws.push_back(d);}
struct Player {bool local{},enemy_value{true},scoped{};int id{1};bool m_bIsLocalPlayer(){return local;}bool m_bIsScoped(){return scoped;}bool enemy(Player*){return enemy_value;}int index(){return id;}void DrawModel(){capture();}};
struct Client {Player* m_local{};bool m_processing{true};float m_body{};}g_cl;
struct HVH {struct {bool valid{};struct{float feet_yaw{};}prediction;}m_twist;}g_hvh;
struct DrawModelState_t{};struct Model {const char* m_name;};struct ModelRenderInfo_t{Model* m_model{};};struct matrix3x4_t{};
'''
classes = r'''
struct Chams {bool m_running{},allow{true};IMaterial *debugambientcube{},*debugdrawflat{},*glow_rim{},*crystal{};void SetColor(Color,IMaterial* mat=nullptr);void SetAlpha(float,IMaterial* mat=nullptr);void SetupMaterial(IMaterial*,Color,bool);IMaterial* MaterialFor(int)const;static bool IsWireframe(int);void RenderPlayer(Player*);void RenderLocalYaw(Player*,float,Color){}void RenderHistoryChams(int){}bool DrawModel(uintptr_t,const DrawModelState_t&,const ModelRenderInfo_t&,matrix3x4_t*){return allow;}}g_chams;
void original(void*,uintptr_t,const DrawModelState_t&,const ModelRenderInfo_t&,matrix3x4_t*){capture();}
struct ModelHook {template<class T>T GetOldMethod(int){return reinterpret_cast<T>(&original);}};
struct HookState {ModelHook m_model_render;}g_hooks;
namespace IVModelRender {constexpr int DRAWMODELEXECUTE=1;}
struct Hooks {using DrawModelExecute_t=void(*)(void*,uintptr_t,const DrawModelState_t&,const ModelRenderInfo_t&,matrix3x4_t*);void DrawModelExecute(uintptr_t,const DrawModelState_t&,const ModelRenderInfo_t&,matrix3x4_t*);};
'''
post = r'''
int main(){
 IMaterial shaded,flat,glow,crystal;shaded.flags=MATERIAL_VAR_NOFOG;flat.flags=MATERIAL_VAR_IGNOREZ;glow.flags=MATERIAL_VAR_ZNEARER;crystal.flags=MATERIAL_VAR_NOFOG|MATERIAL_VAR_WIREFRAME;
 g_chams.debugambientcube=&shaded;g_chams.debugdrawflat=&flat;g_chams.glow_rim=&glow;g_chams.crystal=&crystal;
 assert(g_chams.MaterialFor(0)==&shaded&&g_chams.MaterialFor(1)==&flat&&g_chams.MaterialFor(2)==&glow&&g_chams.MaterialFor(3)==&crystal&&g_chams.MaterialFor(4)==&flat&&g_chams.MaterialFor(5)==&shaded);
 Player local,enemy,friendly;local.local=true;friendly.enemy_value=false;g_cl.m_local=&local;
 g_menu.main.players.chams_enemy.value=3;g_menu.main.players.chams_enemy_blend.value=70;g_menu.main.players.chams_enemy_material.value=2;
 g_menu.main.players.chams_enemy_invis.value={255,0,0};g_menu.main.players.chams_enemy_vis.value={0,0,255};
 g_chams.RenderPlayer(&enemy);assert(draws.size()==2&&draws[0].material==&glow&&(draws[0].flags&MATERIAL_VAR_IGNOREZ));assert(draws[0].tint[0]==1.f&&draws[0].tint[2]==0.f&&draws[1].tint[0]==0.f&&draws[1].tint[2]==1.f);assert(glow.tint.rgb[0]==.1f&&glow.tint.rgb[1]==.2f&&glow.tint.rgb[2]==.3f&&glow.flags==MATERIAL_VAR_ZNEARER);
 draws.clear();g_menu.main.players.chams_friendly.value=1;g_menu.main.players.chams_friendly_material.value=2;g_menu.main.players.chams_friendly_blend.value=100;glow.has_tint=false;g_chams.RenderPlayer(&friendly);assert(draws.size()==1&&draws[0].material==&glow&&std::fabs(draws[0].color[0]-80.f/255.f)<.00001f);glow.has_tint=true;
 draws.clear();g_menu.main.players.chams_local.value=1;g_menu.main.players.chams_local_material.value=0;g_menu.main.players.chams_local_blend.value=100;g_menu.main.visual_extras.local_flat.value=1;g_chams.RenderPlayer(&local);assert(draws.size()==1&&draws[0].material==&flat&&flat.flags==MATERIAL_VAR_IGNOREZ);
 Model weapon_model{"models/weapons/v_rif_ak47.mdl"};Model arms_model{"models/weapons/v_models/arms/glove.mdl"};ModelRenderInfo_t info{&weapon_model};DrawModelState_t state;Hooks hooks;g_menu.main.visual_extras.weapon_chams.value=1;g_menu.main.visual_extras.weapon_material.value=2;g_menu.main.visual_extras.weapon_layering.value=1;g_menu.main.visual_extras.weapon_overlay_blend.value=50;
 draws.clear();g_csgo.view.blend=.6f;g_csgo.view.rgb[0]=.2f;hooks.DrawModelExecute(0,state,info,nullptr);assert(draws.size()==2&&draws[0].material==nullptr&&draws[1].material==&glow&&draws[1].blend==.5f);assert(std::fabs(draws[1].tint[0]-80.f/255.f)<.00001f&&std::fabs(draws[1].tint[1]-140.f/255.f)<.00001f&&std::fabs(draws[1].tint[2]-200.f/255.f)<.00001f);assert(glow.tint.rgb[0]==.1f&&glow.flags==MATERIAL_VAR_ZNEARER&&g_csgo.studio.m_pForcedMaterial==nullptr&&g_csgo.view.blend==.6f&&g_csgo.view.rgb[0]==.2f);
 draws.clear();g_menu.main.visual_extras.weapon_layering.value=0;g_menu.main.visual_extras.weapon_material.value=4;g_menu.main.visual_extras.weapon_blend.value=70;hooks.DrawModelExecute(0,state,info,nullptr);assert(draws.size()==1&&draws[0].material==&flat&&(draws[0].flags&MATERIAL_VAR_WIREFRAME)&&draws[0].blend==.7f&&flat.flags==MATERIAL_VAR_IGNOREZ);
 draws.clear();info.m_model=&arms_model;hooks.DrawModelExecute(0,state,info,nullptr);assert(draws.size()==1&&draws[0].material==nullptr);
 draws.clear();info.m_model=&weapon_model;g_csgo.studio.m_pForcedMaterial=&crystal;hooks.DrawModelExecute(0,state,info,nullptr);assert(draws.size()==1&&draws[0].material==&crystal&&g_csgo.studio.m_pForcedMaterial==&crystal&&crystal.flags==(MATERIAL_VAR_NOFOG|MATERIAL_VAR_WIREFRAME));
 draws.clear();g_chams.allow=false;hooks.DrawModelExecute(0,state,info,nullptr);assert(draws.empty());
}
'''
with tempfile.TemporaryDirectory(prefix='csgo-chams-material-') as tmp:
    path = Path(tmp) / 'integration.cpp'
    path.write_text(pre + flags + classes + setters + player + weapon + post, encoding='utf-8')
    for flag in ('-ffast-math', '-fno-fast-math'):
        binary = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(path), '-o', str(binary)], check=True)
        subprocess.run([str(binary)], check=True)
print('player glow tint and weapon skin overlay state restoration passed')
