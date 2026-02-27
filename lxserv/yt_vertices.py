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

from . import yt_xfrm

# Copy Modo item into clipboard
def copy(clip):
    if len(clip.vertex_ids) == 0:
        return None
    positions = []
    for id in clip.vertex_ids:
        v = clip.Point(id)
        pos = v.Pos()
        positions.append([pos[0], pos[1], pos[2]])
    if len(positions) == 0:
        return None
    return positions

# Paste object data of clipboard to Modo object
def paste(clip, positions):
    coord = clip.data.get('metadata', {}).get('coordinate_system', '').lower()
    unit_scale = float(clip.data.get('metadata', {}).get('unit_scale', 1.0))
    clip.vertex_ids = []
    clip.base_nvert = clip.mesh.PointCount()
    for i, p in enumerate(positions):
        v = yt_xfrm.convert_vector_from_coord(p, coord)
        v *= unit_scale
        id = clip.newPoint((v.x, v.y, v.z))