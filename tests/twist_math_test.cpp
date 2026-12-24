#include "../overlay/twist_math.h"

#include <cassert>
#include <cmath>
#include <limits>

int main( ) {
	using namespace twist_math;
    float raxt_yaw{};
    assert( raxt_walk_yaw( 0.f, 0.f, { 40.f, 58.f }, .5f, .02f, 100.f, 100.f, raxt_yaw ) && std::fabs( raxt_yaw - 40.8f ) < .001f );
    assert( raxt_walk_yaw( 0.f, 0.f, { -40.f, 58.f }, .5f, .02f, 25.f, 0.f, raxt_yaw ) && std::fabs( raxt_yaw - 26.3f ) < .001f );
    assert( raxt_walk_yaw( 179.f, 179.f, { -141.f, 58.f }, .5f, .02f, 100.f, 100.f, raxt_yaw ) && std::fabs( raxt_yaw + 140.2f ) < .001f );
    assert( raxt_walk_yaw( 130.f, -20.f, { 40.f, 40.f }, 1.f, .015625f, 50.f, 25.f, raxt_yaw ) && std::fabs( raxt_yaw - 170.78125f ) < .001f );
    assert( !raxt_walk_yaw( 0.f, 0.f, { 2.f, 58.f }, .5f, .02f, 100.f, 100.f, raxt_yaw ) );
    assert( !raxt_walk_yaw( 0.f, 0.f, { 40.f, 58.f }, .5f, 0.f, 100.f, 100.f, raxt_yaw ) );
    assert( !raxt_walk_yaw( 0.f, 0.f, { 40.f, 58.f }, .5f, .02f, 24.f, 100.f, raxt_yaw ) );
    assert( !raxt_walk_yaw( 0.f, 0.f, { 40.f, 58.f }, std::numeric_limits<float>::quiet_NaN(), .02f, 100.f, 100.f, raxt_yaw ) );
	float family_yaw{};
	assert( family_walk_yaw( 0.f, 0.f, 40.f, 10.f, 100.f, .02f, family_yaw ) && std::fabs( family_yaw - 44.6f ) < .001f );
	assert( family_walk_yaw( 0.f, 0.f, 40.f, 10.f, 30.f, .02f, family_yaw ) && std::fabs( family_yaw - 30.f ) < .001f );
	assert( family_walk_yaw( 179.f, 179.f, -141.f, 10.f, 30.f, .02f, family_yaw ) && std::fabs( family_yaw + 151.f ) < .001f );
	assert( !family_walk_yaw( 0.f, 0.f, 10.f, 10.f, 30.f, .02f, family_yaw ) );
	assert( !family_walk_yaw( 0.f, 0.f, 40.f, 31.f, 30.f, .02f, family_yaw ) );
	assert( !family_walk_yaw( 0.f, 0.f, 40.f, 10.f, 30.f, 0.f, family_yaw ) );
	assert( !family_walk_yaw( 0.f, std::numeric_limits<float>::quiet_NaN(), 40.f, 10.f, 30.f, .02f, family_yaw ) );
	sample input{ 90.f, 0.f, 0.f, 1.f, 0.f, 0.5f, 0.f, -58.f, 58.f, 100.f, 1.f / 64.f, true };
	result out{};
	assert( simulate( input, out ) );
	assert( std::fabs( out.yaw_max - 37.7f ) < 0.001f );
	assert( std::fabs( out.feet_yaw - 52.925f ) < 0.001f );
	input.on_ground = false;
	assert( simulate( input, out ) );
	assert( std::fabs( out.feet_yaw - 52.3f ) < 0.001f );
	input = { -179.f, -179.f, 179.f, 0.f, 0.f, 0.f, 0.f, -58.f, 58.f, 0.f, 1.f / 64.f, false };
	assert( simulate( input, out ) && std::fabs( out.feet_yaw - 179.f ) < 0.001f );
	input = { 0.f, 90.f, 0.f, 0.f, 0.f, 0.f, 0.f, -58.f, 58.f, 0.f, 1.f / 64.f, true };
	assert( simulate( input, out ) && std::fabs( out.feet_yaw - 1.5625f ) < 0.001f );
	input.interval = 0.f;
	assert( !simulate( input, out ) );
	input.interval = 1.f / 64.f;
	input.yaw_max = std::numeric_limits<float>::quiet_NaN( );
	assert( !simulate( input, out ) );
	input.yaw_max = 58.f;
	input.walk_run = 10.f;
	assert( !simulate( input, out ) );
	float standing{};
	assert( select_standing_yaw( { 170.f, 58.f, -40.f }, 1, 100.f, standing ) && std::fabs( standing + 133.f ) < .001f );
	assert( select_standing_yaw( { 0.f, 58.f, -40.f }, -1, 50.f, standing ) && std::fabs( standing + 19.5f ) < .001f );
	assert( !select_standing_yaw( { 0.f, 58.f, 0.f }, 1, 100.f, standing ) );
	assert( !select_standing_yaw( { 0.f, 58.f, -58.f }, 0, 100.f, standing ) );
	assert( !select_standing_yaw( { 0.f, 58.f, -58.f }, 1, std::numeric_limits<float>::quiet_NaN( ), standing ) );
	float yaw = 123.f;
	assert( !select_yaw( 0.f, 0.f, { 5.f, 58.f }, yaw ) && yaw == 123.f );
	assert( select_yaw( 30.f, 0.f, { -40.f, 58.f }, yaw ) );
	assert( std::fabs( yaw - 17.f ) < 0.001f );
	assert( !select_yaw( 150.f, 0.f, { -40.f, 58.f }, yaw ) );
	assert( std::fabs( normalize( 181.f ) + 179.f ) < 0.001f );
	input = { 90.f, 0.f, 0.f, 1.f, 0.f, 0.5f, 0.f, -58.f, 58.f, 100.f, 1.f / 64.f, true };
	tracker state{};
	int player{};
	assert( advance( state, 10, &player, 1.f, input ) );
	assert( previous_command( state, 11, &player, 1.f ) );
	const float first = state.prediction.feet_yaw;
	assert( advance( state, 10, &player, 1.f, input ) );
	assert( state.prediction.feet_yaw == first );
	remember_choice( state, 11, 42.f );
	assert( advance( state, 11, &player, 1.f, input ) );
	assert( state.prediction.feet_yaw > first );
	float replay{};
	assert( replay_choice( state, 11, &player, 1.f, replay ) && replay == 42.f );
	assert( advance( state, 11, &player, 1.f, input ) );
	assert( replay_choice( state, 11, &player, 1.f, replay ) && replay == 42.f );
	assert( advance( state, 14, &player, 1.f, input ) );
	assert( !replay_choice( state, 11, &player, 1.f, replay ) );
	assert( std::fabs( state.prediction.feet_yaw - first ) < 0.001f );
	assert( advance( state, 15, &player, 2.f, input ) );
	assert( std::fabs( state.prediction.feet_yaw - first ) < 0.001f );
	int other_player{};
	assert( !previous_command( state, 16, &other_player, 2.f ) );
	assert( advance( state, 16, &other_player, 2.f, input ) );
	assert( std::fabs( state.prediction.feet_yaw - first ) < 0.001f );
	assert( !advance( state, 16, &player, std::numeric_limits<float>::infinity( ), input ) && !state.valid );
	assert( !advance( state, 0, &player, 2.f, input ) && !state.valid );
}
