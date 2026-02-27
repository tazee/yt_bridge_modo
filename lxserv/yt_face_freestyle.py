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
    freestyle_faces = []
    poly_part = {}
    i = 0
    for poly_id in clip.polygon_ids:
        p = clip.Polygon(poly_id)
        if clip.is_keyhole(p):
            count = p.GenerateTriangles()
        else:
            count = 1
        tagString = clip.PartTag(p)
        if tagString is None:
            i += count
            continue
        tags = tagString.split(";")
        for j in range(count):
            for tag in tags:
                if tag not in poly_part:
                    poly_part[tag] = [i]
                else:
                    poly_part[tag].append(i)
            i += 1
    for tag, indices in poly_part.items():
        if tag == '_Freestyle':
            for index in indices:
                freestyle_faces.append({'index': index, 'use_freestyle_mark': True})
            
    if len(freestyle_faces) == 0:
        return None
    return freestyle_faces
    
# Paste object data of clipboard to Modo object
def paste(clip, freestyle_faces):
    for data in freestyle_faces:
        index = data.get('index')
        use_freestyle_mark = data.get('use_freestyle_mark')
        if use_freestyle_mark:
            p = clip.Polygon(clip.polygon_ids[index])
            clip.setPartTag(p, '_Freestyle')