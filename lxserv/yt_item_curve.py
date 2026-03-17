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
import modo

import yt_xfrm

# Copy Modo item into clipboard
def copy(clip, obj_data):
    layer_svc = lx.service.Layer()
    layer_scan = lx.object.LayerScan(layer_svc.ScanAllocate(lx.symbol.f_LAYERSCAN_ALL | lx.symbol.f_LAYERSCAN_MARKALL))
    if layer_scan.test() == False:
        return False

    # get the base mesh of the item
    layer_index = lookup_layer_index(clip.item, layer_scan)

    clip.mesh = lx.object.Mesh (layer_scan.MeshBase (layer_index))
    if clip.mesh == None:
        return False
    
    clip.edge_accessor = lx.object.Edge (clip.mesh.EdgeAccessor ())
    clip.point_accessor = lx.object.Point (clip.mesh.PointAccessor ())
    clip.polygon_accessor = lx.object.Polygon (clip.mesh.PolygonAccessor ())
    clip.map_accessor = lx.object.MeshMap (clip.mesh.MeshMapAccessor())
    
    # get the current selection type
    sel_svc = lx.service.Selection()
    types = lx.object.storage('i', 4)
    types.set((lx.symbol.iSEL_VERTEX, lx.symbol.iSEL_EDGE, lx.symbol.iSEL_POLYGON, 0))
    clip.selType = sel_svc.CurrentType(types)

    # selection mark for mesh element
    mesh_svc = lx.service.Mesh()
    clip.mark_select = mesh_svc.ModeCompose (lx.symbol.sMARK_SELECT, None)

    # store all selected mesh elements
    selected = setup_mesh_elements(clip)
    if not selected:
        clip.selType = lx.symbol.iSEL_POLYGON

    if len(clip.polygon_ids) == 0:
        return False

    data = {}

    splines = []
    for id in clip.polygon_ids:
        p = clip.Polygon(id)
        ptype = p.Type()
        spline = {}
        closed = is_closed_curve(clip, p)
        spline['use_cyclic_u'] = closed
        if ptype == lx.symbol.iPTYP_BEZIER:
            spline['type'] = 'BEZIER'
            spline['bezier_points'] = []
            coords = []
            for i in range(p.VertexCount()):
                v = clip.Point(p.VertexByIndex(i))
                co = v.Pos()
                coords.append(modo.Vector3(co))
            n = p.VertexCount()
            for i in range(len(coords)):
                if (i % 3) != 0:
                    continue
                co = coords[i]
                iP = (i - 1 + n) % n
                co_l = coords[iP]
                iN = (i + 1 + n) % n
                co_r = coords[iN]
                points = {}
                if closed == False and i == 0:
                    co_l = (co - co_r) + co
                elif closed == False and i == (n - 1):
                    co_r = (co - co_l) + co
                points['co'] = (co[0], co[1], co[2])
                points['handle_left'] = (co_l[0], co_l[1], co_l[2])
                points['handle_right'] = (co_r[0], co_r[1], co_r[2])
                points['handle_left_type'] = 'FREE'
                points['handle_right_type'] = 'FREE'
                points['tilt'] = 0.0
                points['radius'] = 1.0
                spline['bezier_points'].append(points)
            splines.append(spline)
        elif ptype == lx.symbol.iPTYP_CURVE:
            spline['type'] = 'NURBS'
            spline['points'] = []
            coords = []
            count = p.VertexCount() -3 if closed else p.VertexCount()
            for i in range(count):
                v = clip.Point(p.VertexByIndex(i))
                co = v.Pos()
                coords.append(modo.Vector3(co))
            for i in range(0, len(coords)):
                iP = (i - 1 + count) % count
                iN = (i + 1 + count) % count
                if closed == False and i == 0:
                    co = coords[i]
                elif closed == False and i == (count - 1):
                    co = coords[i]
                else:
                    co = (coords[iP] + coords[i]*4.0 + coords[iN]) / 6.0
                points = {}
                points['co'] = (co[0], co[1], co[2], 1.0)
                points['tilt'] = 0.0
                points['radius'] = 1.0
                spline['points'].append(points)
            splines.append(spline)
            spline['order_u'] = 4
            spline['use_endpoint_u'] = False if closed else True
        else:
            spline['type'] = 'NURBS'
            spline['points'] = []
            count = p.VertexCount() -1 if closed else p.VertexCount()
            for i in range(count):
                v = clip.Point(p.VertexByIndex(i))
                co = v.Pos()
                points = {}
                points['co'] = (co[0], co[1], co[2], 1.0)
                points['tilt'] = 0.0
                points['radius'] = 1.0
                spline['points'].append(points)
            splines.append(spline)
            spline['order_u'] = 4
            spline['use_endpoint_u'] = False if closed else True


    if len(splines) == 0:
        return False

    data['splines'] = splines

    obj_data['type'] = 'CURVE'
    obj_data['curve'] = data
    return True

# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    # setup the item to be pasted
    if setup_item(clip, obj_data) >= 0:
        return

    # Add a new mesh object to the scene and grab the geometry object
    curve_data = obj_data.get('curve', {})
    splines = curve_data.get('splines', [])

    layer_svc = lx.service.Layer()
    scan1 = layer_svc.ScanAllocate(lx.symbol.f_LAYERSCAN_EDIT | lx.symbol.f_LAYERSCAN_ACTIVE)
    if scan1.test() == False or scan1.Count() == 0:
        return

    layer_index = lookup_layer_index(clip.item, scan1)
    print(f"paste: layer_index {layer_index} item {clip.item.Name()}")

    clip.mesh = lx.object.Mesh (scan1.MeshEdit (layer_index))
    clip.edge_accessor = lx.object.Edge (clip.mesh.EdgeAccessor ())
    clip.point_accessor = lx.object.Point (clip.mesh.PointAccessor ())
    clip.polygon_accessor = lx.object.Polygon (clip.mesh.PolygonAccessor ())

    # clear existing geometry
    if clip.new_obj == False:
        clip.mesh.Clear()

    coord = clip.data.get('metadata', {}).get('coordinate_system', '').lower()
    unit_scale = float(clip.data.get('metadata', {}).get('unit_scale', 1.0))

    for spline in splines:
        use_cyclic_u = spline.get('use_cyclic_u', False)
        use_endpoint_u = spline.get('use_endpoint_u', False)
        if spline['type'] == 'BEZIER':
            points = spline['bezier_points']
            face_verts = []
            for i, point in enumerate(points):
                if 'handle_left' in point:
                    p = point['handle_left']
                    v = yt_xfrm.convert_vector_from_coord(p, coord)
                    v *= unit_scale
                    pnt = clip.newPoint((v.x, v.y, v.z))
                    face_verts.append(pnt.ID())
                if 'co' in point:
                    p = point['co']
                    v = yt_xfrm.convert_vector_from_coord(p, coord)
                    v *= unit_scale
                    pnt = clip.newPoint((v.x, v.y, v.z))
                    face_verts.append(pnt.ID())
                if 'handle_right' in point:
                    p = point['handle_right']
                    v = yt_xfrm.convert_vector_from_coord(p, coord)
                    v *= unit_scale
                    pnt = clip.newPoint((v.x, v.y, v.z))
                    face_verts.append(pnt.ID())
            if use_cyclic_u:
                closed_verts = []
                for i, v in enumerate(face_verts):
                    v = face_verts[(i + 1) % len(face_verts)]
                    closed_verts.append(v)
                closed_verts.append(closed_verts[0])
                clip.newPolygon(closed_verts, itype=lx.symbol.iPTYP_BEZIER)
            else:
                opened_verts = []
                for i in range(1, len(face_verts) - 1):
                    opened_verts.append(face_verts[i])
                clip.newPolygon(opened_verts, itype=lx.symbol.iPTYP_BEZIER)
        else:
            points = spline['points']
            face_verts = []
            for point in points:
                p = point['co']
                v = yt_xfrm.convert_vector_from_coord(p, coord)
                v *= unit_scale
                pnt = clip.newPoint((v.x, v.y, v.z))
                face_verts.append(pnt.ID())
            if use_cyclic_u and use_endpoint_u == False:
                face_verts.append(face_verts[0])
            clip.newPolygon(face_verts, itype=lx.symbol.iPTYP_BSPLINE)


    # set object transform
    if clip.import_transform:
        yt_xfrm.set_object_transform(clip, obj_data)

    scan1.SetMeshChange(layer_index, lx.symbol.f_MESHEDIT_GEOMETRY)
    scan1.Apply()

# setup the item to be pasted
def setup_item(clip, obj_data):
    if clip.import_transform:
        yt_xfrm.set_matrix_world(clip, obj_data)

    linked_index = obj_data.get('linked_index', -1)
    name = obj_data.get('name', 'Curve')

    # コピー元のオブジェクトを検索する
    clip.source_item = clip.lookup_item(name, lx.symbol.sITYPE_MESH)

    inst_item = clip.get_indexed_item(linked_index)
    print(f"setup_item: {name} new_obj {clip.new_obj} dup_obj {clip.dup_obj} source_item {clip.source_item} inst_item {inst_item}")
    if clip.new_obj == True or clip.source_item is None or inst_item is not None:
        if inst_item is not None:
            clip.item = clip.scene.duplicateItem(inst_item, instance=True)
        else:
            clip.item = clip.scene.addMesh(obj_data['name'])
    else:
        clip.item = clip.source_item
    clip.scene.select(clip.item)

    # オブジェクトリストに追加
    print(f"Add item {clip.item.Name()} to items list {len(clip.items)}")
    clip.items.append(clip.item)

    # トランスフォームデータを新しいオブジェクトにコピーする
    if clip.import_transform:
        yt_xfrm.set_object_transform(clip, obj_data)

    return linked_index


def lookup_layer_index(item, layer_scan):
    for layer_index in range(layer_scan.Count()):
        # setup the accessor
        if lx.object.Item (layer_scan.MeshItem (layer_index)) == item:
            return layer_index
    return 0

def setup_mesh_elements(clip):
    # store selected vertices
    clip.vertex_indices = {}
    clip.vertex_ids = []
    index = 0
    for i in range(clip.mesh.PointCount()):
        v = clip.PointByIndex(i)
        if clip.selected(v) or clip.selected_only == False:
            clip.vertex_indices[i] = index
            clip.vertex_ids.append(v.ID())
            index += 1

    # store selected edges
    clip.edge_ids = []
    for i in range(clip.mesh.EdgeCount()):
        e = clip.EdgeByIndex(i)
        id0, id1 = e.Endpoints()
        if (clip.selected_point(id0) and clip.selected_point(id1)) or clip.selected_only == False:
            clip.edge_ids.append(e.ID())

    # store selected polygons
    clip.polygon_ids = []
    for i in range(clip.mesh.PolygonCount()):
        p = clip.PolygonByIndex(i)
        ptype = p.Type()
        if ptype != lx.symbol.iPTYP_CURVE and \
            ptype != lx.symbol.iPTYP_BEZIER and \
            ptype != lx.symbol.iPTYP_BSPLINE:
            continue
        if clip.selected(p) or clip.selected_only == False:
            clip.polygon_ids.append(p.ID())

    if clip.selType == lx.symbol.iSEL_VERTEX:
        return True if len(clip.vertex_ids) > 0 else False
    elif clip.selType == lx.symbol.iSEL_EDGE:
        return True if len(clip.edge_ids) > 0 else False
    else:
        return True if len(clip.polygon_ids) > 0 else False

def is_closed_curve(clip, p):
    ptype = p.Type()
    if ptype == lx.symbol.iPTYP_CURVE:
        if p.VertexCount() < 6:
            return False
        if p.FirstIsControlEndpoint() == False or p.LastIsControlEndpoint() == False:
            return False
        n = p.VertexCount()
        v = clip.Point(p.VertexByIndex(0))
        id0 = v.ID()
        v = clip.Point(p.VertexByIndex(1))
        id1 = v.ID()
        v = clip.Point(p.VertexByIndex(2))
        id2 = v.ID()
        v = clip.Point(p.VertexByIndex(n-3))
        jd0 = v.ID()
        v = clip.Point(p.VertexByIndex(n-2))
        jd1 = v.ID()
        v = clip.Point(p.VertexByIndex(n-1))
        jd2 = v.ID()
        if id0 == jd0 and id1 == jd1 and id2 == jd2:
            return True
    else:
        n = p.VertexCount()
        v = clip.Point(p.VertexByIndex(0))
        id0 = v.ID()
        v = clip.Point(p.VertexByIndex(n-1))
        id1 = v.ID()
        if id0 == id1:
            return True
    return False