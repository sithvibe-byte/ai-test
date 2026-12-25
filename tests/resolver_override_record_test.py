#!/usr/bin/env python3
"""Compile the real override reconstruction against a deterministic animation mock."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
aim = (root / 'aimbot.cpp').read_text()
method = aim[aim.index('LagRecord* AimPlayer::GetOverrideRecord('):aim.index('void AimPlayer::OnRoundStart(')]
assert 'm_override_base_anim = m_resolver_anim_state;' in aim
lagcomp = (root / 'lagcomp.cpp').read_text()
assert 'data->GetOverrideRecord( )' in lagcomp
assert '&data->m_override_anim' in lagcomp
pre = r'''
#include <cassert>
#include <cmath>
#include <deque>
#include <memory>
#include "animation_reconstruction.h"
struct CCSGOPlayerAnimState { int frame{}; };
struct Player {bool sleep{};CCSGOPlayerAnimState state{11};bool dormant(){return sleep;} CCSGOPlayerAnimState* m_PlayerAnimState(){return &state;}};
struct Ang {float y{};};
struct LagRecord {Player* m_player{}; bool m_setup{true},asleep{},immune_value{},valid_value{true};Ang m_eye_angles{};int bone{};bool dormant(){return asleep;}bool immune(){return immune_value;}bool valid(){return valid_value;}};
struct Resolver {bool active{true};float yaw{90};bool ShouldOverride(Player* p){return active&&p;}bool MatchesOverride(Player*, LagRecord* r){return std::fabs(r->m_eye_angles.y-yaw)<.01f;}} g_resolver;
struct Bones {bool succeed{true};int calls{};bool setup(Player*,void*,LagRecord* r){++calls;if(!succeed)return false;r->m_setup=true;r->bone=static_cast<int>(r->m_eye_angles.y);return true;}}g_bones;
struct AimPlayer {Player* m_player{};std::deque<std::shared_ptr<LagRecord>> m_records;CCSGOPlayerAnimState m_resolver_anim_state{22},m_override_base_anim{7},m_override_anim{};bool m_resolver_anim_valid{true},m_override_base_valid{true},m_override_anim_valid{};std::shared_ptr<LagRecord> m_override_source,m_override_record;int calls{};void UpdateAnimations(LagRecord* r){++calls; assert(m_resolver_anim_state.frame==7);m_resolver_anim_state.frame=8;m_resolver_anim_valid=true;r->m_eye_angles.y=g_resolver.yaw;}LagRecord* GetOverrideRecord();};
'''
post = r'''
int main(){Player p;AimPlayer a;a.m_player=&p;auto s=std::make_shared<LagRecord>();s->m_player=&p;s->m_eye_angles.y=12;s->bone=12;a.m_records.push_back(s);
auto r=a.GetOverrideRecord();assert(r && r!=s.get() && r->bone==90 && a.calls==1);assert(s->bone==12 && s->m_eye_angles.y==12);assert(a.m_resolver_anim_state.frame==22 && p.state.frame==11 && a.m_override_anim.frame==8);
assert(a.GetOverrideRecord()==r && a.calls==1);g_resolver.yaw=40;r=a.GetOverrideRecord();assert(r && r->bone==40 && a.calls==2 && s->bone==12);
auto next=std::make_shared<LagRecord>(*s);a.m_records.push_front(next);assert(a.GetOverrideRecord() && a.calls==3);
g_bones.succeed=false;g_resolver.yaw=20;assert(!a.GetOverrideRecord() && !a.m_override_record && !a.m_override_source && a.m_resolver_anim_state.frame==22 && p.state.frame==11);
g_bones.succeed=true;assert(a.GetOverrideRecord());g_resolver.active=false;assert(!a.GetOverrideRecord());g_resolver.active=true;p.sleep=true;assert(!a.GetOverrideRecord());p.sleep=false;next->immune_value=true;assert(!a.GetOverrideRecord());}
'''
with tempfile.TemporaryDirectory(prefix='resolver-override-') as tmp:
    source = Path(tmp) / 'test.cpp'
    source.write_text(pre + method + post)
    for flag in ('-ffast-math', '-fno-fast-math'):
        exe = Path(tmp) / 'test'
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-Wall', '-Wextra', '-Werror', '-I', str(root), str(source), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print('manual override reconstructs and caches isolated bones')
