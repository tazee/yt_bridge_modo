'''
YT-Bridge for Modo

Copyright (C) 2026 Yoshiaki Tazaki All Rights Reserved

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
'''
import math
import modo

def len_v3(v):
    return math.sqrt(v[0]**2 + v[1]**2 + v[2]**2)


def normalize_v3(v):
    l = len_v3(v)
    if l != 0.0:
        v[0] /= l
        v[1] /= l
        v[2] /= l


def copy_v3(v):
    return [v[0], v[1], v[2]]


def negate_v3(v):
    return [-v[0], -v[1], -v[2]]


def unit_qt():
    return [1.0, 0.0, 0.0, 0.0]


def safe_acosf(x):
    return math.acos(max(-1.0, min(1.0, x)))


def axis_angle_to_quat(axis, angle):
    half = angle * 0.5
    s = math.sin(half)
    return [
        math.cos(half),
        axis[0] * s,
        axis[1] * s,
        axis[2] * s
    ]


def quat_to_mat3(q):
    w, x, y, z = q
    return [
        [
            1 - 2*y*y - 2*z*z,
            2*x*y - 2*z*w,
            2*x*z + 2*y*w
        ],
        [
            2*x*y + 2*z*w,
            1 - 2*x*x - 2*z*z,
            2*y*z - 2*x*w
        ],
        [
            2*x*z - 2*y*w,
            2*y*z + 2*x*w,
            1 - 2*x*x - 2*y*y
        ]
    ]


def mul_qt(q1, q2):
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    return [
        w1*w2 - x1*x2 - y1*y2 - z1*z2,
        w1*x2 + x1*w2 + y1*z2 - z1*y2,
        w1*y2 - x1*z2 + y1*w2 + z1*x2,
        w1*z2 + x1*y2 - y1*x2 + z1*w2
    ]


# vec  - 3D vector
# axis 0:X, 1:Y, 2:Z, 3:-X, 4:-Y, 5:-Z
# upflag 0:X, 1:Y, 2:Z
def vec_to_quat(vec, axis, upflag):
    eps = 1e-4

    assert 0 <= axis <= 5
    assert 0 <= upflag <= 2

    q = unit_qt()

    length = len_v3(vec)
    if length == 0.0:
        return modo.Quaternion([q[1], q[2], q[3], q[0]])

    # tvec決定
    if axis > 2:
        tvec = copy_v3(vec)
        axis -= 3
    else:
        tvec = negate_v3(vec)

    # rotation axis
    if axis == 0:
        nor = [0.0, -tvec[2], tvec[1]]
        if abs(tvec[1]) + abs(tvec[2]) < eps:
            nor[1] = 1.0
        co = tvec[0]

    elif axis == 1:
        nor = [tvec[2], 0.0, -tvec[0]]
        if abs(tvec[0]) + abs(tvec[2]) < eps:
            nor[2] = 1.0
        co = tvec[1]

    else:
        nor = [-tvec[1], tvec[0], 0.0]
        if abs(tvec[0]) + abs(tvec[1]) < eps:
            nor[0] = 1.0
        co = tvec[2]

    co /= length

    normalize_v3(nor)

    q = axis_angle_to_quat(nor, safe_acosf(co))

    # up vector correction
    if axis != upflag:
        mat = quat_to_mat3(q)
        fp = mat[2]

        if axis == 0:
            if upflag == 1:
                angle = 0.5 * math.atan2(fp[2], fp[1])
            else:
                angle = -0.5 * math.atan2(fp[1], fp[2])

        elif axis == 1:
            if upflag == 0:
                angle = -0.5 * math.atan2(fp[2], fp[0])
            else:
                angle = 0.5 * math.atan2(fp[0], fp[2])

        else:
            if upflag == 0:
                angle = 0.5 * math.atan2(-fp[1], -fp[0])
            else:
                angle = -0.5 * math.atan2(-fp[0], -fp[1])

        co = math.cos(angle)
        si = math.sin(angle) / length

        q2 = [
            co,
            tvec[0] * si,
            tvec[1] * si,
            tvec[2] * si
        ]

        q = mul_qt(q2, q)

    return modo.Quaternion([q[1], q[2], q[3], q[0]])