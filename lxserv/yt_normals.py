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
import yt_xfrm

# Copy Modo item into clipboard
def copy(clip):
    if len(clip.polygon_ids) == 0:
        return None
    if len(clip.vmap_normal_ids) == 0:
        return None
    normals = []
    vmap_id = clip.vmap_normal_ids[0]
    vmap = clip.VMap(vmap_id)
    i = 0
    for poly_id in clip.polygon_ids:
        p = clip.Polygon(poly_id)
        if clip.is_keyhole(p):
            count = p.GenerateTriangles()
            for j in range(count):
                face_normal = {
                    'index': i,
                    'values': []
                }
                i += 1
                n = 0
                for point_id in p.TriangleByIndex(j):
                    vec = clip.getNormal(vmap, p, point_id)
                    if vec is None:
                        face_normal['values'].append([0.0, 0.0, 0.0])
                    else:
                        face_normal['values'].append([vec[0], vec[1], vec[2]])
                        n += 1
                if n > 0:
                    normals.append(face_normal)
        else:
            face_normal = {
                'index': i,
                'values': []
            }
            i += 1
            n = 0
            for j in range(p.VertexCount()):
                point_id = p.VertexByIndex(j)
                vec = clip.getNormal(vmap, p, point_id)
                if vec is None:
                    face_normal['values'].append([0.0, 0.0, 0.0])
                else:
                    face_normal['values'].append([vec[0], vec[1], vec[2]])
                    n += 1
            if n > 0:
                normals.append(face_normal)
    if len(normals) == 0:
        return None
    return normals
    
# Paste object data of clipboard to Modo object
def paste(clip, normals):
    rev = clip.reverse_face_winding()
    vmap = clip.lookupMapAny(lx.symbol.i_VMAP_NORMAL)
    if not vmap:
        vmap = clip.addMap(lx.symbol.i_VMAP_NORMAL, 'Vertex Normal')
    for face_normal in normals:
        index = face_normal.get('index')
        values = face_normal.get('values', [])
        if rev:
            values.reverse()
        poly_id = clip.polygon_ids[index]
        p = clip.Polygon(poly_id)
        for i in range(p.VertexCount()):
            point_id = p.VertexByIndex(i)
            vec = yt_xfrm.convert_vector_from_coord(values[i], clip.coord)
            clip.setCornerNormal(vmap, p, point_id, vec)