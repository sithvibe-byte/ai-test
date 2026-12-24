#include "../overlay/feature_helpers.h"

#include <cassert>
#include <cmath>
#include <limits>

int main( ) {
	assert( std::fabs( feature_helpers::smooth_turn_change( 3.f, 6.f ) - 4.f ) < .001f );
	assert( feature_helpers::smooth_turn_change( 3.f, -2.f ) == 3.f );
	assert( feature_helpers::smooth_turn_change( 3.f, 0.f ) == 3.f );
	assert( feature_helpers::smooth_turn_change( 3.f, 7.f ) == 3.f );
	using namespace feature_helpers;
	assert( is_weapon_view_model( "models/weapons/v_rif_ak47.mdl" ) );
	assert( !is_weapon_view_model( "models/weapons/v_models/arms/glove.mdl" ) );
	assert( !is_weapon_view_model( "models/weapons/w_rif_ak47.mdl" ) );
	assert( !is_weapon_view_model( "models/weapons/v_" ) );
	assert( !is_weapon_view_model( nullptr ) );

	assert( classify_grenade( true, false, false, "fraggrenade.mdl" ) == grenade_threat::frag );
	assert( classify_grenade( true, false, false, "flashbang.mdl" ) == grenade_threat::none );
	assert( classify_grenade( false, true, false, nullptr ) == grenade_threat::fire );
	assert( classify_grenade( false, false, true, nullptr ) == grenade_threat::fire );
	assert( grenade_in_range( grenade_threat::frag, 350.f * 350.f ) );
	assert( !grenade_in_range( grenade_threat::frag, 351.f * 351.f ) );
	assert( !grenade_in_range( grenade_threat::none, 0.f ) );
	assert( !grenade_in_range( grenade_threat::fire, std::numeric_limits<float>::quiet_NaN( ) ) );

	assert( safe_turn_change( 2.f, 1.f / 64.f, 1.f / 64.f ) == 2.f );
	assert( safe_turn_change( 2.f, 0.f, 1.f / 64.f ) == 0.f );
	assert( safe_turn_change( 7.f, 1.f, 1.f ) == 0.f );
	assert( safe_turn_change( std::numeric_limits<float>::infinity( ), 1.f, 1.f ) == 0.f );
	assert( strafe_asin_argument( 0.f ) == 1.f );
	assert( strafe_asin_argument( 10.f ) == 1.f );
	assert( strafe_asin_argument( 30.f ) == 0.5f );
	assert( strafe_asin_argument( std::numeric_limits<float>::quiet_NaN( ) ) == 1.f );
}
