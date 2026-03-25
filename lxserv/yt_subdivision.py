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

# Copy SDS attributes into clipboard
def copy(clip):
    if len(clip.polygon_ids) == 0:
        return None
    count = 0
    for id in clip.polygon_ids:
        p = clip.Polygon(id)
        ptype = p.Type()
        if ptype == lx.symbol.iPTYP_PSUB:
            count += 1
    if count != len(clip.polygon_ids):
        return None

    levels = lx.eval("mesh.psubSubdiv level:?")
    render_levels = lx.eval("mesh.psubRenderSubdiv level:?")
    subdivision = {
        'levels': levels,
        'render_levels': render_levels,
    }
    return subdivision


# Paste SDS attributes of clipboard to Modo object
def paste(clip, subdivision):
    if 'levels' in subdivision:
        lx.eval(f"mesh.psubSubdiv level:{subdivision['levels']}")
    if 'render_levels' in subdivision:
        lx.eval(f"mesh.psubRenderSubdiv level:{subdivision['render_levels']}")
