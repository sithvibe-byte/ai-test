#pragma once

#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

namespace feature_helpers {

inline bool is_finite( float value ) {
	static_assert( sizeof( float ) == sizeof( std::uint32_t ) && std::numeric_limits<float>::is_iec559,
		"The game uses 32-bit IEEE-754 floats" );
	std::uint32_t bits{};
	std::memcpy( &bits, &value, sizeof( bits ) );
	return ( bits & 0x7f800000u ) != 0x7f800000u;
}

inline bool is_weapon_view_model( const char* model ) {
	return model && std::strncmp( model, "models/weapons/v_", 17 ) == 0 && model[ 17 ] != '\0'
		&& std::strstr( model, "arms" ) == nullptr;
}

enum class grenade_threat { none, frag, fire };

inline grenade_threat classify_grenade( bool projectile, bool molotov, bool inferno, const char* model ) {
	if( molotov || inferno )
		return grenade_threat::fire;
	if( projectile && model && std::strstr( model, "fraggrenade" ) )
		return grenade_threat::frag;
	return grenade_threat::none;
}

inline bool grenade_in_range( grenade_threat threat, float distance_squared ) {
	if( !is_finite( distance_squared ) || distance_squared < 0.f )
		return false;
	const float radius = threat == grenade_threat::frag ? 350.f :
		threat == grenade_threat::fire ? 150.f : 0.f;
	return radius > 0.f && distance_squared <= radius * radius;
}

inline float safe_turn_change( float angle_delta, float elapsed, float tick_interval ) {
	if( !is_finite( angle_delta ) || !is_finite( elapsed ) ||
		!is_finite( tick_interval ) || elapsed <= 0.f || tick_interval <= 0.f )
		return 0.f;
	const float change = angle_delta / elapsed * tick_interval;
	return is_finite( change ) && std::fabs( change ) <= 6.f ? change : 0.f;
}

// Smooth consecutive turns only when both samples turn in the same direction.
inline float smooth_turn_change( float recent, float older ) {
	if( !is_finite( recent ) || !is_finite( older ) || std::fabs( recent ) > 6.f ||
		std::fabs( older ) > 6.f || recent * older <= 0.f ) return recent;
	return ( 2.f * recent + older ) / 3.f;
}

inline float strafe_asin_argument( float speed ) {
	if( !is_finite( speed ) || speed <= 15.f )
		return 1.f;
	return 15.f / speed;
}

}
