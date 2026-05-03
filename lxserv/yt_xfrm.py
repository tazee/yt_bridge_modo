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

from re import M

import lx
import lxu
import modo
import math

import yt_util


# ---------- (the other utility functions are the same as in the v1.5 code) ----------
# For brevity, core functions (coordinate conversion, material helpers, gatherers, etc.)
# are taken from the previous v1.5 implementation. We'll include them here verbatim
# so the addon is clip-contained.
# ---------- Coordinate conversion helpers ----------
#
# Modo (Y-Up) -> Blender (Z-Up)
M2B = modo.Matrix3((
    (1.0, 0.0,  0.0), # x_rh
    (0.0, 0.0, -1.0), # z_rh
    (0.0, 1.0,  0.0), #-y_rh
))

# Blender (Z-Up) -> Modo (Y-Up)
B2M= modo.Matrix3((
    (1.0, 0.0,  0.0),
    (0.0, 0.0,  1.0),
    (0.0, -1.0, 0.0),
))

# Modo (Y-Up, Right Hand) -> LightWave (Y-Up, Left Hand)
M2L = modo.Matrix3((
    (1.0, 0.0,  0.0), # x_rh
    (0.0, 1.0,  0.0), # y_rh
    (0.0, 0.0, -1.0), #-z_rh
))
L2M = M2L.inverted()

def mat3_mul_vec3(M, v):
    """
    M: Modo Matrix3 オブジェクト（3x3行列）
    v: (x, y, z) のタプル または Vector3

    戻り値: (x', y', z') のタプル
    """
    x = M[0][0] * v[0] + M[0][1] * v[1] + M[0][2] * v[2]
    y = M[1][0] * v[0] + M[1][1] * v[1] + M[1][2] * v[2]
    z = M[2][0] * v[0] + M[2][1] * v[1] + M[2][2] * v[2]

    return modo.Vector3((x, y, z))


# --- Vector conversion ---
def convert_vector_from_coord(vec, src_coord):
    if not src_coord:
        return modo.Vector3(vec)

    key = src_coord.lower()
    v = modo.Vector3(vec)

    # Blender → Modo
    if "z_up_rh" in key:
        return mat3_mul_vec3(B2M, v)
    elif "y_up_lh" in key:
        return mat3_mul_vec3(L2M, v)

    # Already Modo space
    return v

# --- Quaternion conversion ---
def convert_quaternion_from_coord(q_in, src_coord):
    if not src_coord or "y_up_rh" in src_coord.lower():
        return modo.Quaternion((q_in[0], q_in[1], q_in[2], q_in[3]))

    # Quaternion → Matrix
    Rb = modo.Quaternion((q_in[0], q_in[1], q_in[2], q_in[3])).toMatrix3()

    # Blender rotation → Modo rotation
    if "z_up_rh" in src_coord.lower():
        Rm = B2M * Rb * M2B
    elif "y_up_lh" in src_coord.lower():
        Rm = L2M * Rb * L2B
    else:
        return modo.Quaternion((q_in[0], q_in[1], q_in[2], q_in[3]))

    # Matrix → Quaternion
    return modo.Quaternion.fromMatrix3(Rm)

# --- Matrix3 conversion ---
def convert_matrix3_from_coord(Rb, src_coord):
    if not src_coord or "y_up_rh" in src_coord.lower():
        return Rb

    # Blender rotation → Modo rotation
    if "z_up_rh" in src_coord.lower():
        Rm = B2M * Rb * M2B
    elif "y_up_lh" in src_coord.lower():
        Rm = L2M * Rb * L2B
    else:
        return Rb
    return Rm


# --- Transform conversion (Location / Rotation / Scale) ---
def convert_matrix_transform_from_coord(translation, rotation_quat, scale, src_coord):
    t = convert_vector_from_coord(translation, src_coord)
    q = convert_quaternion_from_coord(rotation_quat, src_coord)
    s = modo.Vector3(scale)
    return t, q, s

def convert_rotation_euler(clip, obj_data, vec, order):
    coord = clip.data.get('metadata', {}).get('coordinate_system', '').lower()
    angles = modo.Vector3(vec)
    if not coord:
        return angles
    mat4 = modo.Matrix4.fromEuler(vec, order=order.lower())
    quat = modo.Quaternion()
    quat.fromMatrix4(mat4)
    quat = convert_rotation_quat(clip, obj_data, quat)
    mat3 = quat.toMatrix3()
    angles = modo.Vector3(mat3.asEuler())
    return angles

def convert_rotation_quat(clip, obj_data, quat):
    coord = clip.data.get('metadata', {}).get('coordinate_system', '').lower()
    if not coord:
        return quat
    mat3 = quat.toMatrix3()
    R_fix = get_view_basis_matrix(clip, obj_data)
    if R_fix is not None:
        mat3 = R_fix * mat3
    mat3 = convert_matrix3_from_coord(mat3, coord)
    quat = modo.Quaternion()
    quat.fromMatrix3(mat3)
    return quat

def convert_scale(clip, obj_data, vec):
    coord = clip.data.get('metadata', {}).get('coordinate_system', '').lower()
    if not coord:
        return modo.Vector3.Vector(vec)
    mat3 = modo.Matrix3()
    mat3[0][0] = vec[0]
    mat3[1][1] = vec[1]
    mat3[2][2] = vec[2]
    mat3 = convert_matrix3_from_coord(mat3, coord)
    vec = [modo.Vector3(mat3[i]).length() for i in range(3)]
    return modo.Vector3(vec)

def get_object_matrix(obj_data):
    obj_transform = obj_data.get('object_transform', {})
    loc = obj_transform.get('translation', [0.0, 0.0, 0.0])
    scl = obj_transform.get('scale', [1.0, 1.0, 1.0])
    rotation_quat = obj_transform.get('rotation_quat', [1, 0, 0, 0])
    w, x, y, z = rotation_quat
    quat = modo.Quaternion((x, y, z, w))
    mat_rot = quat.toMatrix4()
    mat_loc = modo.Matrix4()
    mat_loc[0][3] = loc[0]
    mat_loc[1][3] = loc[1]
    mat_loc[2][3] = loc[2]
    mat_scl = modo.Matrix4()
    mat_scl[0][0] = scl[0]
    mat_scl[1][1] = scl[1]
    mat_scl[2][2] = scl[2]
    matrix = mat_loc * mat_rot * mat_scl
    return matrix

def set_matrix_world(clip, obj_data):
    clip.matrix_world = get_object_matrix(obj_data)
    while obj_data.get('parent', None) is not None:
        parent_index = obj_data.get('parent', None)
        obj_data = clip.data.get('objects', [])[parent_index]
        clip.matrix_world = clip.matrix_world * get_object_matrix(obj_data)

# set object transform
def set_object_transform(clip, obj_data):
    coord = clip.data.get('metadata', {}).get('coordinate_system', '').lower()
    obj_transform = obj_data.get('object_transform', {})
    modo_item = modo.LocatorSuperType(clip.item)
    if 'y_up_rh' in coord:
        modo_item.position.set(obj_transform.get('translation', [0.0, 0.0, 0.0]))
        modo_item.scale.set(obj_transform.get('scale', [1.0, 1.0, 1.0]))
        rotation_euler = obj_transform.get('rotation_euler')
        rotation_quat = obj_transform.get('rotation_quat')
        if rotation_euler is not None:
            x, y, z, order = rotation_euler
            modo_item.rotation.set([x, y, z])
        elif rotation_quat is not None:
            w, x, y, z = rotation_quat
            quat = modo.Quaternion((x, y, z, w))
            mat3 = quat.toMatrix3()
            modo_item.rotation.set(mat3.asEuler())
    else:
        loc = modo.Vector3(obj_transform.get('translation', [0.0, 0.0, 0.0]))
        scl = modo.Vector3(obj_transform.get('scale', [1.0, 1.0, 1.0]))
        rotation_quat = obj_transform.get('rotation_quat', [1, 0, 0, 0])
        # The order of elements is different between Blender and Modo
        # Blender: mathutils.Quaternion (w, x, y, z)
        # Modo: modo.Quaternion (x, y, z, w)
        w, x, y, z = rotation_quat
        quat = modo.Quaternion((x, y, z, w))
        mat_rot = quat.toMatrix4()
        mat_loc = modo.Matrix4()
        mat_loc[0][3] = loc[0]
        mat_loc[1][3] = loc[1]
        mat_loc[2][3] = loc[2]
        mat_scl = modo.Matrix4()
        mat_scl[0][0] = scl[0]
        mat_scl[1][1] = scl[1]
        mat_scl[2][2] = scl[2]

        # Restore matrix_local from Blender
        matrix = mat_loc * mat_rot * mat_scl
        matrix.transpose()
        if 'z_up_rh' in coord:
            matrix = modo.Matrix4(B2M) * matrix * modo.Matrix4(M2B)
        elif 'y_up_lh' in coord:
            matrix = modo.Matrix4(L2M) * matrix * modo.Matrix4(M2L)

        pos = matrix.position
        scl = [modo.Vector3(matrix[i]).length() for i in range(3)]
        rot_mat = matrix.asRotateMatrix()
    
        R_fix = get_view_basis_matrix(clip, obj_data)
        if R_fix is not None:
            rot_mat = modo.Matrix4(R_fix) * rot_mat
    
        modo_item.position.set(pos)
        modo_item.scale.set(scl)
        modo_item.rotation.set(rot_mat.asEuler())

def get_view_basis_matrix(clip, obj_data):
    if 'view_basis_matrix' not in obj_data:
        return None

    coord = clip.data.get('metadata', {}).get('coordinate_system', '').lower()
    if 'y_up_rh' in coord:
        return None

    basis_src = modo.Matrix3(obj_data.get('view_basis_matrix', []))
                                
    # Basis of Modo Camera
    basis_dst = modo.Matrix3((
        (1.0, 0.0,  0.0),
        (0.0, 0.0, 1.0),
        (0.0, -1.0, 0.0),
    ))

    return basis_src * basis_dst.inverted()

def get_item_local_matrix(clip, item, time=None):
    chanRead = clip.scene.chanRead
    if time is not None:
        chanRead.SetTime(time)
    valObj = chanRead.Value(item, item.ChannelLookup(lx.symbol.sICHAN_XFRMCORE_LOCALMATRIX))
    M4 = lxu.object.Matrix(valObj)
    M = M4.Get4()
    return modo.Matrix4(M)

def get_item_world_matrix(clip, item, time=None):
    chanRead = clip.scene.chanRead
    if time is not None:
        chanRead.SetTime(time)
    valObj = chanRead.Value(item, item.ChannelLookup(lx.symbol.sICHAN_XFRMCORE_WORLDMATRIX))
    M4 = lxu.object.Matrix(valObj)
    M = M4.Get4()
    return modo.Matrix4(M)

def get_item_local_position(clip, item, time=None):
    M = get_item_local_matrix(clip, item, time=time)
    return modo.Vector3(M.position)

def get_item_world_position(clip, item, time=None):
    M = get_item_world_matrix(clip, item, time=time)
    return modo.Vector3(M.position)

def get_item_transform(clip, item, time=None):
    modo_item = modo.LocatorSuperType(item)
    order = clip.getRotOrder(item=item)
    nrot = 0
    nloc = 0
    nscl = 0
    other = 0
    for transform in modo_item.transforms:
        if transform.type == 'rotation':
            nrot += 1
        elif transform.type == 'translation':
            nloc += 1
        elif transform.type == 'scale':
            nscl += 1
        else:
            other += 1
    if nrot < 2 and nloc < 2 and nscl < 2 and other == 0:
        if time is not None:
            pos = modo_item.position.get(time)
            rot = modo_item.rotation.get(time)
            scl = modo_item.scale.get(time)
        else:
            pos = modo_item.position.get()
            rot = modo_item.rotation.get()
            scl = modo_item.scale.get()
    else:
        localMatrix = get_item_local_matrix(clip, item, time=time)
        pos = localMatrix.position
        rot = localMatrix.asEuler(order=order.lower())
        scl = [modo.Vector3(localMatrix[i]).length() for i in range(3)]
    return pos, scl, rot, order

def get_item_position(clip, item, time=None):
    pos, _, _, _ = get_item_transform(clip, item, time=time)
    return pos

def get_item_rotation(clip, item, time=None):
    _, _, rot, order = get_item_transform(clip, item, time=time)
    return rot, order

def get_item_scale(clip, item, time=None):
    _, scl, _, _ = get_item_transform(clip, item, time=time)
    return scl

def get_item_quaternion(clip, item, time=None):
    _, _, rot, order = get_item_transform(clip, item, time=time)
    quat = modo.Quaternion()
    quat.fromMatrix4(modo.Matrix4().fromEuler(rot,order))
    return quat


def make_bone_matrix(head, tail):
    z = (head - tail).normal()

    tmp = modo.Vector3((1, 0, 0))
    if abs(z.dot(tmp)) > 0.999:
        tmp = modo.Vector3((0, 1, 0))

    y = z.cross(tmp).normal()
    x = y.cross(z).normal()

    mat = modo.Matrix3((
        (x.x, y.x, z.x),
        (x.y, y.y, z.y),
        (x.z, y.z, z.z),
    ))

    quat = modo.Quaternion()
    quat.fromMatrix3(mat)
    return quat

def get_bone_transform(clip, bone_item, tail_item, time=None):
    head_world = get_item_world_position(clip, bone_item, time=time)
    tail_world = get_item_world_position(clip, tail_item, time=time)
    quat = make_bone_matrix(head_world, tail_world)
    return head_world, quat, (tail_world - head_world).length()

def get_bone_vector(clip, bone_item, tail_item, time=None):
    #head = get_item_local_position(clip, bone_item, time=time)
    tail = get_item_local_position(clip, tail_item, time=time)
    #local_matrix = get_item_local_matrix(clip, bone_item, time=time)
    #tail.mulByMatrixAsPoint(local_matrix)
    #pos = bone_item.position.get(time=time)
    rot = bone_item.rotation.get(time=time)
    local_matrix = modo.Matrix4().fromEuler(rot)
    tail.mulByMatrixAsPoint(local_matrix.inverted())
    #print(f"get_bone_vector {bone_item.name} rot {rot}")
    return tail

def matrix4_compose(translation, rotation_quat, scale):
    mat4 = rotation_quat.toMatrix4()
    for i in range(3):
        for j in range(3):
            mat4[i][j] = mat4[i][j] * scale[i]
    mat4.position = translation
    return mat4

def quat_mul_vec3(q, v):
    M = q.toMatrix3()
    return mat3_mul_vec3(M, v)

def vector_rotation(v0, v1):
    v0 = v0.normal()
    v1 = v1.normal()
    
    dot = v0.dot(v1)
    eps = 1e-6

    if dot > (1.0 - eps):
        return modo.Quaternion()
    elif dot < (-1.0 + eps):
        ortho = modo.Vector3((1, 0, 0))
        if abs(v0.dot(ortho)) > (1.0 - eps):
            ortho = modo.Vector3((0, 1, 0))
        axis = v0.cross(ortho).normal()
        quat = modo.Quaternion((axis[0], axis[1], axis[2], math.pi))
    else:
        axis = v0.cross(v1).normal()
        w = 1.0 + dot
        quat = modo.Quaternion((axis[0], axis[1], axis[2], w))
        #print(f"vector_rotation: quat {quat} len {quat.length()}")
        mag = quat.length()
        if mag > 0.0:
            quat = modo.Quaternion((quat[0]/mag, quat[1]/mag, quat[2]/mag, quat[3]/mag))
        else:
            quat = modo.Quaternion()
    return quat