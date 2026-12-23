#pragma once
#include "feature_helpers.h"
#include <algorithm>
#include <cmath>
#include <utility>

// Adapted from the user-supplied OneTap legacy anti-aim reconstruction.
namespace onetap_math {
inline float wrap_yaw( float a ) {
    if ( !feature_helpers::is_finite( a ) ) return 0.f;
    a = std::fmod( a, 360.f );
    return a > 180.f ? a - 360.f : a < -180.f ? a + 360.f : a;
}
	// the pitch of the page's list ( FUN_1004be90 ): off keeps the command's pitch. `forced` = the misc page's anti smac / anti untrusted ( 89 ).
	inline float pitch_of( int mode, float view_pitch, bool forced ) {
		if( forced )
			return 89.f;

		switch( mode ) {
		case 1: return 89.f;
		case 2: return 178.f;
		case 3: return 0.f;
		case 4: return -89.f;
		case 5: return 540.f;
		case 6: return -540.f;
		}

		return view_pitch;
	}

	// the wrap the legacy branch uses ( a roundf of the turns ): over 180 or under -180 only.
	inline float wrap_round( float yaw ) {
		if( yaw > 180.f || yaw < -180.f ) {
			const float turns = std::round( std::fabs( yaw / 360.f ) ) * 360.f;

			yaw = yaw >= 0.f ? yaw - turns : yaw + turns;
		}

		return yaw;
	}

	// the yaw of a command whose predecessor was not sent: rand( ) % 360 - 180 ( FUN_1004be90 at 0x1004c547 ).
	inline float random_yaw( int r ) {
		return wrap_yaw( float( r % 360 - 180 ) );
	}

	// FUN_10004740: "at targets" looks away from the target ( yaw to him - 180 ), otherwise away from the view ( the command's yaw - 180 ).
	inline float away_yaw( float yaw_to_target, bool has_target, float view_yaw ) {
		return wrap_yaw( ( has_target ? yaw_to_target : view_yaw ) - 180.f );
	}

	// FUN_10048300, the dll's model of the local player's feet: `feet` the yaw they are at, `eye` the command's yaw, `lby` his lower body yaw, `walk_to_run` the transition value,
	// `speed` / `speed_z` the velocity in the plane and up, `min_delta` / `max_delta` how far the feet may be from the eye. returns the feet of the next tick.
	inline float feet_next( float feet, float eye, float lby, float dt, float walk_to_run, float speed, float speed_z, float min_delta, float max_delta ) {
		const float eye_w  = wrap_yaw( eye );
		const float feet_w = wrap_yaw( feet );

		const float delta   = wrap_yaw( eye_w - feet_w );
		const float clamped = delta > max_delta ? max_delta : ( min_delta <= delta ? delta : min_delta );
		const float goal    = wrap_yaw( eye_w - clamped );

		const bool moving = speed > 0.1f || std::fabs( speed_z ) > 100.f;

		// the feet follow the lower body yaw while he stands, the eye while he moves.
		float rate = moving ? ( walk_to_run * 20.f + 30.f ) * dt : dt * 100.f;

		if( !( rate > 0.f ) )
			rate = -rate;

		const float follow = moving ? eye_w : lby;

		float diff = ( follow * 1.f ) - ( goal * 1.f );

		if( diff >= -180.f ) {
			if( diff > 180.f )
				diff -= 360.f;
		}

		else
			diff += 360.f;

		if( rate < diff )
			return goal + rate;

		if( diff >= -rate )
			return follow;

		return goal - rate;
	}

	// FUN_10048230: the walk to run transition ( 0 .. 1 ) of the dll's local model: eased by 2 * dt, the state flips at a speed of 135.2.
	struct WalkToRun {
		float value{};
		float previous{};
		bool  running{};      // the dll's byte at 0x1095687c, 0 while walking up to a run

		void step( float dt, float speed ) {
			previous = value;

			if( value > 0.f && value < 1.f ) {
				value += running ? -( dt + dt ) : ( dt + dt );
				value = value < 0.f ? 0.f : ( value > 1.f ? 1.f : value );
			}

			if( speed > 135.2f && running ) {
				running = false;
				value   = std::max( 0.01f, value );
			}

			if( speed < 135.2f && !running ) {
				running = true;
				value   = std::min( 0.99f, value );
			}
		}
	};

	// FUN_100f8cd0 ( the last part ): the animation state's aim yaw limits scaled by how fast he goes: `maxspeed` of the weapon ( 260 without one ), `speed`, the walk to run transition and his duck amount.
	struct YawLimits {
		float min{};
		float max{};
	};

	inline YawLimits yaw_limits( float aim_min, float aim_max, float maxspeed, float speed, float walk_to_run, float duck ) {
		if( maxspeed <= 0.001f )
			maxspeed = 0.001f;

		const float crouch_portion = ( 2.9411764f / maxspeed ) * speed;
		float       run_portion    = ( 1.9230769f / maxspeed ) * speed;

		run_portion = run_portion > 1.f ? 1.f : ( run_portion < 0.f ? 0.f : run_portion );

		float modifier = 1.f - ( walk_to_run * 0.3f + 0.2f ) * run_portion;

		if( duck > 0.f ) {
			const float portion = crouch_portion > 1.f ? 1.f : ( crouch_portion < 0.f ? 0.f : crouch_portion );

			modifier += portion * duck * ( 0.5f - modifier );
		}

		return { aim_min * modifier, aim_max * modifier };
	}

	// the distortion ( the legacy branch of FUN_1004be90, 0x1004c654 .. 0x1004c81c ).
	struct Distortion {
		float phase{};            // DAT_10959fd4: seconds in a cycle of 1
		int   await_count{};      // DAT_10959fcc
		int   last_counter{};     // DAT_10959fd0
		bool  state{};            // DAT_10959fc8, the side of the shift

		// every command: the phase runs on by the interval and starts again at 1.
		void tick( float interval ) {
			phase += interval;

			if( !( phase < 1.f ) )
				phase = 0.f;
		}
	};

	struct DistortionIn {
		float curtime{};
		float base_yaw{};       // the command's yaw before the distortion
		float feet{};           // DAT_10956814, the feet of the dll's model
		int   speed{};          // percent 1 .. 100
		int   factor{};         // percent
		bool  shift{};
		int   await{};          // 1 .. 5
		int   shift_factor{};   // percent
		bool  force_turn{};
		int   counter{};        // DAT_10952e4c: changes when the breaker flicks
	};

	inline float distortion_yaw( Distortion& d, const DistortionIn& in ) {
		const float rate = float( in.speed ) * 3.f / 100.f;
		const float sine = float( std::sin( double( in.curtime * rate * 3.14159f ) ) );
		const float amp  = float( in.factor ) / 100.f * 120.f;

		float value = amp * sine;

		if( in.shift ) {
			if( d.last_counter != in.counter ) {
				d.last_counter = in.counter;

				if( ++d.await_count >= in.await ) {
					d.await_count = 0;
					d.state       = !d.state;
				}
			}

			float y = float( in.shift_factor ) / 100.f;

			if( !d.state )
				y = -y;

			value = ( y + sine ) * amp;
		}

		if( in.force_turn ) {
			// a ramp instead of the sine: fmod( rate * phase, 1 ) * amplitude, +- 60 from the feet.
			float ramp = float( std::fmod( double( rate * d.phase ), 1.0 ) ) * ( float( in.factor ) * 120.f / 100.f );
			float base = 60.f;

			if( !d.state ) {
				base = -60.f;
				ramp = -ramp;
			}

			return wrap_round( base + in.feet + ramp );
		}

		return wrap_round( in.base_yaw + value );
	}

	// ---- the local lby timer and the lby breaker ( FUN_100faf20, FUN_1004d050 ) ----------------------------------------------------------------------------------------------------------

	// FUN_100faf20: when does the server update the local lby. moving or in the air: 0.22 s after now; standing: when the tick base passes the time, and the feet are more than 35 degrees away from the command's
	// yaw, 1.1 s after that.
	struct LocalLby {
		float next{};          // DAT_1095680c: the time of the next update, in tick base seconds
		bool  due{};           // DAT_1095687e
	};

	inline void local_lby_step( LocalLby& l, bool ground, float speed2d, float speed_z, bool slow_walk, float tick_time, float cmd_yaw, float feet ) {
		if( !ground )
			l.due = false;

		bool moving = speed2d > 0.1f;

		if( moving && slow_walk && l.due )
			moving = false;

		if( std::fabs( speed_z ) > 100.f || moving ) {
			l.due  = false;
			l.next = tick_time + 0.22f;

			return;
		}

		if( tick_time > l.next ) {
			l.due = true;

			const float d = wrap_yaw( wrap_yaw( cmd_yaw ) - wrap_yaw( feet ) );

			if( std::fabs( d ) > 35.f )
				l.next = tick_time + 1.1f;
		}
	}

	// FUN_10004300 / FUN_100043e0: an lby update is due: he is alive, the command before was sent and the time has come ( tick base * interval, or the tick base of the command about to run ).
	inline bool lby_due( bool alive, bool sent_last, float tick_time, float next ) {
		return alive && sent_last && tick_time >= next;
	}

	struct BreakerState {
		float real{};          // DAT_1095c1c4
		float yaw{};           // DAT_1095c1c8: the yaw of the lby update
		bool  side{};          // DAT_10959fda
		bool  side_prev{};     // DAT_10959fdb
		bool  inverter_prev{}; // DAT_10959fd8
		bool  active{};        // DAT_10959fd9: the lby is the yaw of the update
		int   counter{};       // DAT_10952e4c
	};

	// FUN_10004c00: the two yaws from the yaw given: the real one and the one of the update, `delta` ( 35 .. 179 ) away to the side the flag says ( false: +, true: - ). target break swaps the two roles.
	inline int break_delta( int setting ) {
		return setting > 179 ? 179 : ( setting < 35 ? 35 : setting );
	}

	inline void set_break( BreakerState& s, float yaw, int delta_setting, bool target_break, bool manual, bool manual_right ) {
		const float delta = float( break_delta( delta_setting ) );

		s.side_prev = s.side;

		const float base = wrap_yaw( yaw );

		if( manual ) {
			s.real = base;
			s.yaw  = wrap_yaw( manual_right ? base + delta : base - delta );
		}

		else if( !target_break ) {
			s.real = base;
			s.yaw  = wrap_yaw( s.side ? base - delta : base + delta );
		}

		else {
			s.yaw  = base;
			s.real = wrap_yaw( s.side ? base - delta : base + delta );
		}
	}

	// the side the free room decides ( target break ): the room to the left ( true ) or right, measured at four points; it only changes when they differ by more than 1 unit.
	inline bool probe_side( float left, float right, bool current ) {
		return std::fabs( left - right ) > 1.f ? left > right : current;
	}

	// the yaw of the command that carries the flick ( 0x1004d9ca .. 0x1004de16 ): `feet_after` the feet the model has after the command with the yaw of the update, `ticks` the command's tick base minus the tick base.
	inline float flick_yaw( float cmd_yaw, float break_yaw, float feet_after, float max_delta, int ticks ) {
		const float now = wrap_yaw( cmd_yaw );

		if( std::fabs( wrap_yaw( feet_after - break_yaw ) ) > 35.2f )
			return now;

		const float t = float( ticks ) * 1.57f;

		float b = t + 35.2f + max_delta + t + 1.f;

		// FUN_10002d50( now, break ): break - now, wrapped.
		if( wrap_yaw( break_yaw - now ) > 0.f )
			b = -b;

		return wrap_yaw( break_yaw + b );
	}

	struct BreakerIn {
		bool  enable{};
		bool  target_break{};
		int   delta{};              // the setting
		bool  inverter{};           // the key is down
		bool  ground_delayed{};     // DAT_1095681e
		bool  ground_prev{};        // DAT_1095681f
		bool  moving{};
		bool  manual{};             // the manual direction struct: [9]
		bool  manual_right{};       // [0xa]
		bool  auto_dir_active{};    // DAT_10952e31
		bool  sent_last{};
		bool  due_a{};              // FUN_10004300
		bool  due_b{};              // FUN_100043e0
		float lby{};                // the networked lby
		float cmd_yaw{};            // the command's yaw before the breaker
		float view_yaw{};           // the view yaw the command was made with
		float feet{};               // DAT_10956814
		float vx{}, vy{}, vz{};     // the tracker's velocity ( zeroed while slow walking with an lby update due )
		float min_delta{}, max_delta{};
		float walk_to_run{};
		float dt{};                 // ( the tick base of the command - the tick base ) * interval
		int   ticks{};
	};

	struct BreakerOut {
		bool  set_yaw{};
		float yaw{};
		bool  flick{};              // DAT_1095687f
	};

	// FUN_1004d050. `probe( break_yaw, delta )` returns the room left / right of the points around the head as {left, right}; `safe( )` is FUN_1004ceb0.
	template< class Probe, class Safe >
	inline BreakerOut breaker_step( BreakerState& s, const BreakerIn& in, Probe probe, Safe safe ) {
		BreakerOut out;

		const bool  ground_ok = in.ground_delayed || in.ground_prev;
		const float lby       = wrap_yaw( in.lby );

		float base = in.cmd_yaw;

		if( !in.ground_delayed && in.ground_prev )
			base = wrap_yaw( in.view_yaw + 180.f );

		s.active = in.enable && lby == s.yaw;   // the lby has reached the yaw of the update ( ucomiss: equal )

		if( !in.enable )
			return out;

		// the inverter key flips the side when it goes down.
		if( !s.inverter_prev && in.inverter )
			s.side = !s.side;

		s.inverter_prev = in.inverter;

		if( !ground_ok || in.moving ) {
			if( in.moving ) {
				s.counter = 0;
				set_break( s, base, in.delta, in.target_break, in.manual, in.manual_right );
			}

			return out;
		}

		// standing.
		const bool active = s.active;

		if( active && in.target_break ) {
			const std::pair< float, float > room = probe( s.yaw, break_delta( in.delta ) );

			s.side = probe_side( room.first, room.second, s.side );
		}

		if( !( active && s.side == s.side_prev ) )
			set_break( s, base, in.delta, in.target_break, in.manual, in.manual_right );

		if( active && !in.auto_dir_active ) {
			out.set_yaw = true;
			out.yaw     = s.real;
		}

		if( in.ground_delayed ) {
			if( !in.sent_last )
				return out;

			if( in.due_a && ( active || in.target_break || safe( ) ) ) {
				out.set_yaw = true;
				out.yaw     = s.yaw;

				return out;
			}
		}

		if( !in.sent_last || !in.due_b )
			return out;

		// the flick: the feet after the command with the current yaw, then after the one of the update.
		const float now   = wrap_yaw( out.set_yaw ? out.yaw : in.cmd_yaw );
		const float speed = std::sqrt( in.vx * in.vx + in.vy * in.vy );

		const float feet1 = feet_next( in.feet, now, lby, in.dt, in.walk_to_run, speed, in.vz, in.min_delta, in.max_delta );
		const float feet2 = feet_next( feet1, s.yaw, lby, in.dt, in.walk_to_run, speed, in.vz, in.min_delta, in.max_delta );

		out.yaw     = flick_yaw( now, s.yaw, feet2, in.max_delta, in.ticks );
		out.set_yaw = true;
		out.flick   = true;

		++s.counter;

		return out;
	}

}
