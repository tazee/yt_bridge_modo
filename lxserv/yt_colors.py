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
    colors = []
    for vmap_id in clip.vmap_color_ids:
        vmap = clip.VMap(vmap_id)
        color = {
            'name': vmap.Name(),
            'domain': 'CORNER',
            'data_type': 'FLOAT_COLOR',
            'colors': []
        }
        i = 0
        for poly_id in clip.polygon_ids:
            p = clip.Polygon(poly_id)
            if clip.is_keyhole(p):
                count = p.GenerateTriangles()
                for j in range(count):
                    face_color = {
                        'index': i,
                        'values': []
                    }
                    i += 1
                    n = 0
                    for point_id in p.TriangleByIndex(j):
                        rgba = clip.getColor(vmap, p, point_id)
                        if rgba is None:
                            face_color['values'].append([0.0, 0.0, 0.0, 0.0])
                        else:
                            face_color['values'].append([rgba[0], rgba[1], rgba[2], rgba[3]])
                            n += 1
                    if n > 0:
                        color['colors'].append(face_color)
            else:
                face_color = {
                    'index': i,
                    'values': []
                }
                i += 1
                n = 0
                for j in range(p.VertexCount()):
                    point_id = p.VertexByIndex(j)
                    rgba = clip.getColor(vmap, p, point_id)
                    if rgba is None:
                        face_color['values'].append([0.0, 0.0, 0.0, 0.0])
                    else:
                        face_color['values'].append([rgba[0], rgba[1], rgba[2], rgba[3]])
                        n += 1
                if n > 0:
                    color['colors'].append(face_color)
        colors.append(color)
    if len(colors) == 0:
        return None
    return colors
    
# Paste object data of clipboard to Modo object
def paste(clip, colors):
    rev = clip.reverse_face_winding()
    for color in colors:
        name = color.get('name', '')
        domain = color.get('domain', '')
        vmap = clip.lookupMap(lx.symbol.i_VMAP_RGBA, name)
        if not vmap:
            vmap = clip.addMap(lx.symbol.i_VMAP_RGBA, name)
        if domain == 'CORNER':
            for face_color in color.get('colors', []):
                index = face_color.get('index')
                values = face_color.get('values', [])
                if rev:
                    values.reverse()
                poly_id = clip.polygon_ids[index]
                p = clip.Polygon(poly_id)
                for i in range(p.VertexCount()):
                    point_id = p.VertexByIndex(i)
                    color = values[i]
                    clip.setCornerColor(vmap, p, point_id, color)
        elif domain == 'POINT':
            for point_color in color.get('colors', []):
                index = point_color.get('index')
                color = point_color.get('values', [])
                point_id = clip.vertex_ids[index]
                v = clip.Point(point_id)
                clip.setPointColor(vmap, v, color)