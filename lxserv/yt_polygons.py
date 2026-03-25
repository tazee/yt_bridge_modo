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
    polygons = []
    for id in clip.polygon_ids:
        p = clip.Polygon(id)
        p_attrs = {
            'material_index': get_material_index(clip.MaterialTag(p), clip.materials)
        }
        if clip.is_keyhole(p):
            count = p.GenerateTriangles()
            for i in range(count):
                vertices = []
                for id in p.TriangleByIndex(i):
                    v = clip.Point(id)
                    vertices.append(clip.index(v))
                polygons.append({
                    'vertices': vertices,
                    'attributes': p_attrs
                })
        else:
            vertices = []
            for i in range(p.VertexCount()):
                v = clip.Point(p.VertexByIndex(i))
                vertices.append(clip.index(v))
            polygons.append({
                'vertices': vertices,
                'attributes': p_attrs
            })
    if len(polygons) == 0:
        return None
    return polygons

# Paste object data of clipboard to Modo object
def paste(clip, polygons, materials, itype):
    rev = clip.reverse_face_winding()
    count = 0
    clip.polygon_ids = []
    for poly in polygons:
        vert_indices = poly.get('vertices', [])
        if rev:
            vert_indices.reverse()
        face_verts = [clip.vertex_ids[i] for i in vert_indices]
        p = clip.newPolygon(face_verts, itype=itype)
        attributes = poly.get('attributes', {})
        if 'material_index' in attributes:
            try:
                material_index = int(attributes['material_index'])
                if material_index is not None and 0 <= material_index < len(materials):
                    materialTag = materials[material_index].get('name', '')
                    clip.setMaterialTag(p, materialTag)
            except Exception:
                pass
        count += 1


def get_material_index(name, material_out):
    for i, mat in enumerate(material_out):
        if mat['name'] == name:
            return i
    return 0