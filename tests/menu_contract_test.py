#!/usr/bin/env python3
"""Check that the new navigation preserves the menu's serialized controls."""
from pathlib import Path
import re
import sys

if len(sys.argv) != 3:
    raise SystemExit('Usage: python3 tests/menu_contract_test.py <previous-menu.h> <new-menu.h>')
previous = Path(sys.argv[1]).read_bytes()
current = Path(sys.argv[2]).read_bytes()
nav = re.findall(rb'\n\t\t([A-Za-z_]+)\.SetNavigation\( ([0-5]), "([^"]+)" \);', current)
registered = re.findall(rb'RegisterTab\( &([A-Za-z_]+) \);', previous)
assert len(nav) == len(registered) and registered
assert set(name for name, _, _ in nav) == set(registered)
assert set(int(category) for _, category, _ in nav) == set(range(6))
current = re.sub(rb'\n\t\t[A-Za-z_]+\.SetNavigation\( [0-5], "[^"]+" \);', b'', current)
# Remove the new controls while checking their configuration names and registration.
raxt_additions = (
    b'\tKeybind       damage_override_key;\n\tSlider        damage_override_amount;\n',
    b'\n\t\tdamage_override_key.setup( XOR( "toggle damage override" ), XOR( "damage_override_key" ) );\n\t\tdamage_override_key.SetToggleCallback( callbacks::ToggleDamageOverride );\n\t\tRegisterElement( &damage_override_key );\n\t\tdamage_override_amount.setup( XOR( "override damage" ), XOR( "damage_override_amount" ), 1.f, 100.f, true, 0, 40.f, 1.f );\n\t\tRegisterElement( &damage_override_amount );\n',
    b'\tCheckbox      glow_target;\n\tColorpicker   glow_target_color;\n',
    b'        glow_target.setup( XOR( "aim target glow" ), XOR( "glow_target" ) );\n        glow_target.AddShowCallback( callbacks::VisualGroup3 );\n        RegisterElement( &glow_target, 1 );\n        glow_target_color.setup( XOR( "target color" ), XOR( "glow_target_color" ), { 255, 100, 100 } );\n        glow_target_color.AddShowCallback( callbacks::VisualGroup3 );\n        RegisterElement( &glow_target_color, 1 );\n',
    b'    Checkbox raxt_moving_twist;\n    Slider raxt_twist_range, raxt_twist_tilt;\n',
    b'        raxt_moving_twist.setup( XOR( "raxt moving twist (experimental)" ), XOR( "raxt_moving_twist" ) );\n        RegisterElement( &raxt_moving_twist, 1 );\n        raxt_twist_range.setup( XOR( "raxt twist range" ), XOR( "raxt_twist_range" ), 25.f, 100.f, true, 0, 100.f, 1.f, XOR( L"%" ) );\n        RegisterElement( &raxt_twist_range, 1 );\n        raxt_twist_tilt.setup( XOR( "raxt twist tilt" ), XOR( "raxt_twist_tilt" ), 0.f, 100.f, true, 0, 100.f, 1.f, XOR( L"%" ) );\n        RegisterElement( &raxt_twist_tilt, 1 );\n',
)
for block in raxt_additions:
    assert current.count(block) == 1, 'Raxt menu control missing or duplicated'
    current = current.replace(block, b'', 1)
assert current.count(b', XOR( "low ammo" )') == 2
current = current.replace(b', XOR( "low ammo" )', b'')
# Appended choices preserve all existing selection indices.
for option in (b', XOR( "lethal then distance" )', b', XOR( "air sweep" )'):
    assert current.count(option) == 1
    current = current.replace(option, b'', 1)
# New controls are additive; remove their exact declarations and registrations
# before checking that every previous serialized control remains unchanged.
additions = (
    b' Dropdown weapon_layering;\n',
    b' Slider weapon_overlay_blend;\n',
    b'  weapon_layering.setup( XOR( "weapon chams style" ), XOR( "weapon_layering" ), { XOR( "replace" ), XOR( "overlay" ) }, true, 1 );\n  RegisterElement( &weapon_layering );\n',
    b'  weapon_overlay_blend.setup( XOR( "weapon overlay opacity" ), XOR( "weapon_overlay_blend" ), 10.f, 100.f, true, 0, 50.f, 1.f, XOR( L"%" ) );\n  RegisterElement( &weapon_overlay_blend );\n',
    b'\tSlider        body_preference;\n',
    b'\t\tbody_preference.setup( XOR( "body aim preference" ), XOR( "body_aim_preference" ), 0.f, 100.f, true, 0, 0.f, 1.f, XOR( L"%" ) );\n\t\tRegisterElement( &body_preference, 1 );\n\n',
    b'\tCheckbox avoid_lastmove;\n\tSlider min_amount;\n\tCheckbox flick_twice;\n',
    b'\n        avoid_lastmove.setup( XOR( "avoid last move" ), XOR( "avoid_lastmove" ) );\n        avoid_lastmove.AddShowCallback( callbacks::IsAntiAimModeStand );\n        RegisterElement( &avoid_lastmove );\n        min_amount.setup( XOR( "avoid amount" ), XOR( "min_amount" ), 36.f, 60.f, false, 0, 36.f, 1.f );\n        min_amount.AddShowCallback( callbacks::IsAntiAimModeStand );\n        RegisterElement( &min_amount );\n        flick_twice.setup( XOR( "flick twice" ), XOR( "flick_twice" ) );\n        flick_twice.AddShowCallback( callbacks::IsAntiAimModeStand );\n        RegisterElement( &flick_twice );\n',
    b'    Checkbox      history_skeleton;\n',
    b'    Checkbox      projectile_glow;\n    Colorpicker   projectile_glow_color;\n    Slider        projectile_glow_blend;\n',
    b'\n        history_skeleton.setup( XOR( "history skeleton" ), XOR( "history_skeleton" ) );\n        RegisterElement( &history_skeleton );\n',
    b'\n        projectile_glow.setup( XOR( "projectile glow" ), XOR( "projectile_glow" ) );\n        projectile_glow.AddShowCallback( callbacks::VisualGroup3 );\n        RegisterElement( &projectile_glow, 1 );\n        projectile_glow_color.setup( XOR( "projectile color" ), XOR( "projectile_glow_color" ), { 150, 200, 60 } );\n        projectile_glow_color.AddShowCallback( callbacks::VisualGroup3 );\n        RegisterElement( &projectile_glow_color, 1 );\n        projectile_glow_blend.setup( XOR( "projectile opacity" ), XOR( "projectile_glow_blend" ), 10.f, 100.f, true, 0, 60.f, 1.f, XOR( L"%" ) );\n        projectile_glow_blend.AddShowCallback( callbacks::VisualGroup3 );\n        RegisterElement( &projectile_glow_blend, 1 );\n',
    b'    Checkbox hitmarker3d;\n',
    b'        hitmarker3d.setup( XOR( "3d hitmarker" ), XOR( "hitmarker3d" ) );\n        RegisterElement( &hitmarker3d, 1 );\n',
)
for block in additions:
    assert current.count(block) == 1, 'Expected additive control block missing or duplicated'
    current = current.replace(block, b'', 1)
# New material choices retain their original first two values and config IDs.
# The legacy resolver offset remains serialized but is intentionally hidden.
materials = b'{ XOR( "shaded" ), XOR( "flat" ), XOR( "glow" ), XOR( "crystal" ), XOR( "wireframe" ), XOR( "shaded wireframe" ) }'
assert current.count(materials) == 3
current = current.replace(materials, b'{ XOR( "shaded" ), XOR( "flat" ) }')
current = current.replace(b'\tDropdown chams_friendly_material;\n\tDropdown chams_local_material;\n', b'', 1)
extra = (
    b'\t\tchams_friendly_material.setup( XOR( "material" ), XOR( "chams_friendly_material" ), { XOR( "shaded" ), XOR( "flat" ) } );\n\t\tchams_friendly_material.AddShowCallback( callbacks::VisualGroup1 );\n\t\tRegisterElement( &chams_friendly_material, 1 );\n',
    b'\t\tchams_local_material.setup( XOR( "material" ), XOR( "chams_local_material" ), { XOR( "legacy" ), XOR( "shaded" ), XOR( "flat" ), XOR( "glow" ), XOR( "crystal" ), XOR( "wireframe" ), XOR( "shaded wireframe" ) } );\n\t\tchams_local_material.AddShowCallback( callbacks::VisualGroup2 );\n\t\tRegisterElement( &chams_local_material, 1 );\n',
    b'\t\toverride_yaw.AddShowCallback( callbacks::NeverShow );\n',
)
for block in extra:
    assert current.count(block) == 1, 'Expected material or legacy override control missing or duplicated'
    current = current.replace(block, b'', 1)
current = current.replace(b'SetPosition( 20, 20 );\n\t\tSetSize( 760, 560 );',
                          b'SetPosition( 50, 50 );\n\t\tSetSize( 630, 500 );')
assert current == previous, 'Menu controls, config identifiers, or callbacks changed'
print(f'all {len(registered)} tabs and original menu control/config definitions preserved')
