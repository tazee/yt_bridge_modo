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

import lx


# Copy Modo item into clipboard
def copy(clip):
    if len(clip.polygon_ids) == 0:
        return None
    uv_sets = []
    for vmap_id in clip.vmap_uv_ids:
        vmap = clip.VMap(vmap_id)
        uv_set = {
            'name': vmap.Name(),
            'uvs': []
        }
        i = 0
        for poly_id in clip.polygon_ids:
            p = clip.Polygon(poly_id)
            if clip.is_keyhole(p):
                count = p.GenerateTriangles()
                for j in range(count):
                    face_uvs = {
                        'index': i,
                        'values': []
                    }
                    i += 1
                    for point_id in p.TriangleByIndex(j):
                        uv = clip.getUV(vmap, p, point_id)
                        face_uvs['values'].append([uv[0], uv[1]])
                    uv_set['uvs'].append(face_uvs)
            else:
                face_uvs = {
                    'index': i,
                    'values': []
                }
                i += 1
                for j in range(p.VertexCount()):
                    point_id = p.VertexByIndex(j)
                    uv = clip.getUV(vmap, p, point_id)
                    face_uvs['values'].append([uv[0], uv[1]])
                uv_set['uvs'].append(face_uvs)
        uv_sets.append(uv_set)
    if len(uv_sets) == 0:
        return None
    return uv_sets
    
# Paste object data of clipboard to Modo object
def paste(clip, uv_sets):
    rev = clip.reverse_face_winding()
    for uv_set in uv_sets:
        name = uv_set.get('name', '')
        vmap = clip.lookupMap(lx.symbol.i_VMAP_TEXTUREUV, name)
        if not vmap:
            vmap = clip.addMap(lx.symbol.i_VMAP_TEXTUREUV, name)
        for face_uvs in uv_set.get('uvs', []):
            index = face_uvs.get('index')
            values = face_uvs.get('values', [])
            if rev:
                values.reverse()
            poly_id = clip.polygon_ids[index]
            p = clip.Polygon(poly_id)
            for i in range(p.VertexCount()):
                point_id = p.VertexByIndex(i)
                uv = values[i]
                    clip.setUV(vmap, p, point_id, uv)