#pragma once

#include "feature_helpers.h"
#include <algorithm>
#include <cmath>

namespace twist_math {

struct sample {
	float eye_yaw, body_yaw, feet_yaw;
	float walk_fraction, crouch_fraction, walk_run, duck;
	float yaw_min, yaw_max, speed, interval;
	bool on_ground;
};

struct result {
	float feet_yaw, yaw_max;
	float yaw_min{};
};

struct tracker {
	bool valid{};
	int command{};
	const void* player{};
	float spawn{};
	result prediction{};
	bool choice_valid{};
	int choice_command{};
	float choice_yaw{};
};

inline float normalize( float angle ) {
	angle = std::fmod( angle, 360.f );
	if( angle > 180.f ) angle -= 360.f;
	if( angle < -180.f ) angle += 360.f;
	return angle;
}

inline bool valid( const sample& s ) {
	const float values[] = { s.eye_yaw, s.body_yaw, s.feet_yaw, s.walk_fraction,
		s.crouch_fraction, s.walk_run, s.duck, s.yaw_min, s.yaw_max, s.speed, s.interval };
	for( float value : values )
		if( !feature_helpers::is_finite( value ) ) return false;
	return std::fabs( s.eye_yaw ) <= 720.f && std::fabs( s.body_yaw ) <= 720.f &&
		std::fabs( s.feet_yaw ) <= 720.f && s.yaw_min < 0.f && s.yaw_min >= -180.f &&
		s.yaw_max > 0.f && s.yaw_max <= 180.f && s.speed >= 0.f && s.speed <= 2000.f &&
		s.walk_fraction >= -0.01f && s.walk_fraction <= 5.f &&
		s.crouch_fraction >= -0.01f && s.crouch_fraction <= 5.f &&
		s.walk_run >= -0.01f && s.walk_run <= 1.01f && s.duck >= -0.01f && s.duck <= 1.01f &&
		s.interval > 0.f && s.interval <= 0.1f;
}

inline bool simulate( const sample& s, result& out ) {
	if( !valid( s ) ) return false;
	const float walk = std::clamp( s.walk_fraction, 0.f, 1.f );
	const float crouch = std::clamp( s.crouch_fraction, 0.f, 1.f );
	const float transition = std::clamp( s.walk_run, 0.f, 1.f );
	const float duck = std::clamp( s.duck, 0.f, 1.f );
	float width = 1.f + ( -0.2f - 0.3f * transition ) * walk;
	width += duck * crouch * ( 0.5f - width );
	const float maximum = s.yaw_max * width;
	const float minimum = s.yaw_min * width;
	float feet = normalize( s.feet_yaw );
	const float delta = normalize( s.eye_yaw - feet );
	if( delta > maximum ) feet = normalize( s.eye_yaw - maximum );
	else if( delta < minimum ) feet = normalize( s.eye_yaw - minimum );
	if( s.on_ground ) {
		const bool moving = s.speed > 0.1f;
		const float target = moving ? s.eye_yaw : s.body_yaw;
		const float rate = s.interval * ( moving ? 30.f + 20.f * transition : 100.f );
		const float difference = normalize( target - feet );
		feet = normalize( feet + std::clamp( difference, -rate, rate ) );
	}
	out = { feet, maximum, minimum };
	return true;
}

inline bool select_yaw( float target, float real_feet, const result& predicted, float& out ) {
	if( !feature_helpers::is_finite( target ) || !feature_helpers::is_finite( real_feet ) ||
		!feature_helpers::is_finite( predicted.feet_yaw ) || !feature_helpers::is_finite( predicted.yaw_max ) ||
		std::fabs( target ) > 720.f || std::fabs( real_feet ) > 720.f ||
		std::fabs( predicted.feet_yaw ) > 720.f || predicted.yaw_max <= 1.f || predicted.yaw_max > 180.f )
		return false;
	const float delta = normalize( real_feet - predicted.feet_yaw );
	const float direction = normalize( target - real_feet );
	if( std::fabs( delta ) < 10.f || std::fabs( direction ) > 105.f ) return false;
	const float width = predicted.yaw_max - 1.f;
	out = normalize( delta > 0.f ? ( direction > 0.f ? predicted.feet_yaw + width : real_feet - width ) :
		( direction > 0.f ? real_feet + width : predicted.feet_yaw - width ) );
	return true;
}

// Recovered FamilyHook walking-yaw calculation using the available feet estimates.
inline bool family_walk_yaw( float real_yaw, float real_feet, float fake_feet, float range,
	float maximum_deviation, float update_delta, float& out ) {
	const float values[] = { real_yaw, real_feet, fake_feet, range, maximum_deviation, update_delta };
	for( float value : values ) if( !feature_helpers::is_finite( value ) ) return false;
	if( std::fabs( real_yaw ) > 720.f || std::fabs( real_feet ) > 720.f || std::fabs( fake_feet ) > 720.f ||
		range < 0.f || range > 30.f || maximum_deviation < 0.f || maximum_deviation > 180.f ||
		update_delta <= 0.f || update_delta > .1f ) return false;
	const float foot_delta = normalize( fake_feet - real_feet );
	if( std::fabs( foot_delta ) <= range + .01f ) return false;
	const float real_delta = normalize( real_yaw - real_feet );
	const float base = ( foot_delta <= 0.f ) == ( real_delta >= 0.f ) ? real_feet : fake_feet;
	const float candidate = normalize( base + std::copysign( ( range * 20.f + 30.f ) * update_delta, real_delta ) );
	const float deviation = normalize( candidate - real_yaw );
	out = std::fabs( deviation ) > maximum_deviation ?
		normalize( real_yaw + std::copysign( maximum_deviation, deviation ) ) : candidate;
	return true;
}

// Choose a bounded edge of the predicted standing animation range.
inline bool select_standing_yaw( const result& predicted, int side, float strength, float& out ) {
	if( !feature_helpers::is_finite( predicted.feet_yaw ) || !feature_helpers::is_finite( predicted.yaw_max ) ||
		!feature_helpers::is_finite( predicted.yaw_min ) || !feature_helpers::is_finite( strength ) ||
		std::fabs( predicted.feet_yaw ) > 720.f || predicted.yaw_max <= 1.f || predicted.yaw_max > 180.f ||
		predicted.yaw_min >= -1.f || predicted.yaw_min < -180.f || ( side != -1 && side != 1 ) )
		return false;
	const float fraction = std::clamp( strength, 0.f, 100.f ) / 100.f;
	const float range = side > 0 ? predicted.yaw_max - 1.f : -predicted.yaw_min - 1.f;
	out = normalize( predicted.feet_yaw + static_cast< float >( side ) * range * fraction );
	return true;
}

inline bool previous_command( const tracker& t, int command, const void* player, float spawn ) {
	return t.valid && player && command > 0 && feature_helpers::is_finite( spawn ) &&
		t.player == player && t.spawn == spawn &&
		static_cast<long long>( command ) == static_cast<long long>( t.command ) + 1;
}

inline bool replay_choice( const tracker& t, int command, const void* player, float spawn, float& yaw ) {
	if( !t.valid || !t.choice_valid || !player || command <= 0 || !feature_helpers::is_finite( spawn ) ||
		t.player != player || t.spawn != spawn || t.command != command || t.choice_command != command )
		return false;
	yaw = t.choice_yaw;
	return true;
}

inline void remember_choice( tracker& t, int command, float yaw ) {
	t.choice_valid = true;
	t.choice_command = command;
	t.choice_yaw = yaw;
}

inline bool advance( tracker& t, int command, const void* player, float spawn, sample input ) {
	if( command <= 0 || !player || !feature_helpers::is_finite( spawn ) || !valid( input ) ) {
		t.valid = false;
		t.choice_valid = false;
		return false;
	}
	if( t.valid && t.player == player && t.spawn == spawn && t.command == command )
		return true;
	const bool consecutive = previous_command( t, command, player, spawn );
	if( consecutive )
		input.feet_yaw = t.prediction.feet_yaw;
	else
		t.choice_valid = false;
	result next{};
	if( !simulate( input, next ) ) {
		t.valid = false;
		t.choice_valid = false;
		return false;
	}
	t.valid = true;
	t.command = command;
	t.player = player;
	t.spawn = spawn;
	t.prediction = next;
	return true;
}

}
