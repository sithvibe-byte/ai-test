#include "../overlay/chams_rotation.h"
#include <cassert>
#include <cmath>
#include <limits>
int main() {
 float m[3][4]={{1.f,0.f,0.f,12.f},{0.f,1.f,0.f,20.f},{0.f,0.f,1.f,4.f}};
 assert(chams_rotation::rotate(m,10.f,20.f,90.f));
 assert(std::fabs(m[0][3]-10.f)<.001f && std::fabs(m[1][3]-22.f)<.001f);
 assert(std::fabs(m[0][0])<.001f && std::fabs(m[1][0]-1.f)<.001f && m[2][3]==4.f);
 assert(!chams_rotation::rotate(m,0.f,0.f,std::numeric_limits<float>::quiet_NaN()));
}
