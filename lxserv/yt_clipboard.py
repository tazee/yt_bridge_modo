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
import lxu
import lxifc
import modo

from datetime import datetime

import yt_item
import yt_file
import yt_item_skeleton

# Clipboard Class。
class Clipboard:
    def __init__(self):
        self.data = {
            'type': 'CPMF',
            'version': '1.0',
            'metadata': {
                'source_app': 'Modo',
                'coordinate_system': 'y_up_rh',
                'unit_scale': 1.0,
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            },
            'objects': []
        }
        self.item = None
        self.mesh = None
        self.vertex_ids = []
        self.edge_ids = []
        self.polygon_ids = []
        self.vmap_ids = []
        self.materials = []
        self.mark_select = None
        self.selType = None
        self.base_nvert = 0
        self.items = []
        self.indexed_items = []
        self.select_pasted = False
        self.deselect_before_paste = True
        self.new_obj = True
        self.dup_obj = False
        self.source_item = None
        self.replace_material = False
        self.import_transform = True
        self.deselect_after_copy = False
        self.filename = None
        self.context = None
        self.import_types = ['MESH', 'CURVE', 'EMPTY', 'ARMATURE', 'LIGHT', 'CAMERA']
        self.error = None
        self.selected_only = False
        self.scene = modo.Scene()
        self.source_items = []
        for item in self.scene.items():
            if self.itemTypeTest(item, lx.symbol.sITYPE_LOCATOR):
                self.source_items.append(item)
        self.setup_skeleton_deformer = False
        self.import_animation = False
        self.export_animation = False
        self.bake_keyframes = True
        self.bone_pairs = {}
        self.bone_items = []
    
    def clear(self):
        self.materials.clear()
        self.vertex_ids.clear()
        self.edge_ids.clear()
        self.polygon_ids.clear()
        self.vmap_ids.clear()
        self.data['objects'].clear()
        self.items.clear()

    def is_empty(self):
        obj_datas = self.data.get('objects', [])
        if len(obj_datas) == 0:
            return True
        else:
            return False

    # check if face winding needs to be reversed
    def reverse_face_winding(self):
        rev = True if self.data.get('metadata', {}).get('coordinate_system', '').lower().find('lh') >= 0 else False
        return rev


    # The main function of Copy operation
    def copy(self, items):
        self.clear()

        if items is not None:
            self.items = [item for item in items]

        # visible hidden items
        hidden_items = []
        for item in self.items:
            ident = lx.object.Item(item).Ident()
            vis = lx.eval(f'layer.setVisibility {ident} ?')
            if vis == 0:
                lx.eval(f'layer.setVisibility {ident} 1')
                hidden_items.append(item)

        self.bounding_box = self.calc_bounding_box(self.items)

        #print(f"copy: from items list {len(self.items)} animation {self.export_animation} bake_keyframes {self.bake_keyframes}")
        items = []
        for item in self.items:
            obj_data = yt_item.copy(self, item)
            if obj_data is not None:
                self.data['objects'].append(obj_data)
                items.append(item)
            if self.itemTypeTest(item, lx.symbol.sITYPE_MESH):
                obj_data = yt_item.copy(self, item, curve=True)
                if obj_data is not None:
                    self.data['objects'].append(obj_data)
        self.items = items
        yt_item.copy_parents(self)

        # restore hidden items
        for item in hidden_items:
            ident = lx.object.Item(item).Ident()
            lx.eval(f'layer.setVisibility {ident} 0')
    
    # The main function of Paste operation
    def paste(self):
        if self.data is None:
            return None

        self.items.clear()

        if self.data.get('type') != 'CPMF' or not self.data.get('version', '').startswith('1.'):
            # backwards compatible: accept 'cpmf_version' or 'version' keys
            if not (self.data.get('cpmf_version', '').startswith('1.') or self.data.get('version', '').startswith('1.')):
                print('Clipboard/file JSON is not CPMF v1.x')
                return None
    
        objects = self.data.get('objects', [])

        if self.dup_obj:
            yt_item.duplicate(self, objects)
    
        #for obj_data in objects:
        self.indexed_items = [None] * len(objects)
        for i, obj_data in enumerate(objects):
            #print(f"[{i}] {obj_data['name']} {obj_data['type']}")
            self.item = None
            yt_item.paste(self, obj_data)
            self.indexed_items[i] = self.item

        if self.import_transform:
            yt_item.paste_parents(self)

        if self.setup_skeleton_deformer and 'ARMATURE' in self.import_types:
            yt_item_skeleton.setup_deformers(self)

    # Read scene from clipboard file
    def read(self, format='BINARY', filename=None):
        return yt_file.read(self, format=format, filename=filename)

    # Write scene to clipboard file
    def write(self, format='BINARY', filename=None):
        return yt_file.write(self, format=format, filename=filename)
    
    def getRotOrder(self, item=None):
        try:
            if item is None:
                item = self.item
            locator = lx.object.Locator(item)
            xfrm = locator.GetTransformItem(lx.symbol.iXFRM_ROTATION)
            chan = xfrm.ChannelLookup(lx.symbol.sICHAN_ROTATION_ORDER)
            chan_read = lx.object.ChannelRead(self.scene.Channels(None, 0.0))
            rot_order = chan_read.Integer(xfrm, chan)
        except Exception:
            return 'ZXY'
        if rot_order == 0:
            return 'XYZ'
        elif rot_order == 1:
            return 'XZY'
        elif rot_order == 2:
            return 'YXZ'
        elif rot_order == 3:
            return 'YZX'
        elif rot_order == 4:
            return 'ZXY'
        else:
            return 'ZXY'
    
    def setRotOrder(self, order, item=None):
        if item is None:
            item = self.item
        locator = lx.object.Locator(item)
        xfrm = locator.GetTransformItem(lx.symbol.iXFRM_ROTATION)
        chan = xfrm.ChannelLookup(lx.symbol.sICHAN_ROTATION_ORDER)
        chan_write = lx.object.ChannelWrite(self.scene.Channels(None, 0.0))
        if order == 'XYZ':
            rot_order = 0
        elif order == 'XZY':
            rot_order = 1
        elif order == 'YXZ':
            rot_order = 2
        elif order == 'YZX':
            rot_order = 3
        elif order == 'ZXY':
            rot_order = 4
        else:
            rot_order = 5
        chan_write.Integer(xfrm, chan, rot_order)

    def selected(self, v):
        return v.TestMarks(self.mark_select)

    def selected_point(self, id):
        v = self.Point(id)
        return v.TestMarks(self.mark_select)

    def selected_polygonn(self, id):
        p = self.Polygon(id)
        return p.TestMarks(self.mark_select)

    def select_edge(self, vertices):
        i0, i1 = vertices[0], vertices[1]
        if i0 >= len(self.vertex_ids) or i1 >= len(self.vertex_ids):
            return None
        id0 = self.vertex_ids[i0]
        id1 = self.vertex_ids[i1]
        if id0 is None or id1 is None:
            return None
        try:
            self.edge_accessor.SelectEndpoints(id0, id1)
        except Exception:
            return None
        return self.edge_accessor

    def index(self, v):
        return self.vertex_indices[v.Index()]
    
    def lookupMap(self, map_type, name):
        for vmap_id in self.vmap_ids:
            vmap = self.VMap(vmap_id)
            try:
                vmap_name = vmap.Name()
            except:
                continue
            if vmap.Type() == map_type and vmap_name == name:
                return vmap
        return None
    
    def lookupMapAny(self, map_type):
        for vmap_id in self.vmap_ids:
            vmap = self.VMap(vmap_id)
            if vmap.Type() == map_type:
                return vmap
        return None

    def addMap(self, map_type, name):
        id = self.map_accessor.New(map_type, name)
        self.vmap_ids.append(id)
        return self.VMap(id)
    
    def newPoint(self, pos):
        id = self.point_accessor.New(pos)
        self.vertex_ids.append(id)
        return self.Point(id)
    
    def newPolygon(self, vertices, itype=lx.symbol.iPTYP_FACE):
        points_storage = lx.object.storage()
        points_storage.setType('p')
        points_storage.setSize(len(vertices))
        points_storage.set(vertices)
        id = self.polygon_accessor.New(itype, points_storage, len(vertices), 0)
        self.polygon_ids.append(id)
        return self.Polygon(id)

    def getWeight(self, vmap, v):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(1)
        if v.MapValue(vmap.ID(), storage) == False:
            return None
        return storage.get()

    def getPick(self, vmap, v):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(1)
        if v.MapValue(vmap.ID(), storage) == False:
            return False
        return True

    def getEdgePick(self, vmap, e):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(1)
        if e.MapValue(vmap.ID(), storage) == False:
            return False
        return True

    def getUV(self, vmap, p, point_id):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(2)
        if p.MapEvaluate(vmap.ID(), point_id, storage) == False:
            return [0.0, 0.0]
        return storage.get()

    def getColor(self, vmap, p, point_id):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(4)
        if p.MapEvaluate(vmap.ID(), point_id, storage) == False:
            return None
        rgba = storage.get()
        if vmap.Type() == lx.symbol.i_VMAP_RGB:
            return (rgba[0], rgba[1], rgba[2], 1.0)
        else:
            return rgba

    def getNormal(self, vmap, p, point_id):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(3)
        if p.MapEvaluate(vmap.ID(), point_id, storage) == False:
            return None
        vec = storage.get()
        return vec

    def getAbsolutePosition(self, vmap, v):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(3)
        if v.MapValue(vmap.ID(), storage) == False:
            return None
        if vmap.Type() == lx.symbol.i_VMAP_MORPH:
            pos = v.Pos()
            return [storage[0] + pos[0], storage[1] + pos[1], storage[2] + pos[2]]
        else:
            return [storage[0], storage[1], storage[2]]

    def setWeight(self, vmap, v, weight):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(1)
        storage.set([weight])
        v.SetMapValue(vmap.ID(), storage)

    def setMorph(self, vmap, v, pos):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(3)
        storage.set(pos)
        v.SetMapValue(vmap.ID(), storage)

    def setUV(self, vmap, p, point_id, uv):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(2)
        storage.set(uv)
        p.SetMapValue(point_id, vmap.ID(), storage)

    def setCornerColor(self, vmap, p, point_id, color):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(4)
        storage.set(color)
        p.SetMapValue(point_id, vmap.ID(), storage)

    def setPointColor(self, vmap, v, color):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(4)
        storage.set(color)
        v.SetMapValue(vmap.ID(), storage)

    def setCornerNormal(self, vmap, p, point_id, vec):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(3)
        storage.set(vec)
        p.SetMapValue(point_id, vmap.ID(), storage)

    def setEdgePick(self, vmap, e):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(1)
        e.SetMapValue(vmap.ID(), storage)

    def setVertexPick(self, vmap, v):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(1)
        v.SetMapValue(vmap.ID(), storage)

    def setSubdivWeight(self, vmap, e, weight):
        storage = lx.object.storage()
        storage.setType('f')
        storage.setSize(1)
        storage.set([weight])
        e.SetMapValue(vmap.ID(), storage)

    def PointByIndex(self, index):
        self.point_accessor.SelectByIndex(index)
        return self.point_accessor

    def PolygonByIndex(self, index):
        self.polygon_accessor.SelectByIndex(index)
        return self.polygon_accessor

    def EdgeByIndex(self, index):
        self.edge_accessor.SelectByIndex(index)
        return self.edge_accessor

    def EdgeEndpoints(self, id0, id1):
        self.edge_accessor.SelectEndpoints(id0, id1)
        return self.edge_accessor

    def Point(self, id):
        self.point_accessor.Select(id)
        return self.point_accessor

    def Edge(self, id):
        self.edge_accessor.Select(id)
        return self.edge_accessor

    def Polygon(self, id):
        self.polygon_accessor.Select(id)
        return self.polygon_accessor

    def VMap(self, id):
        self.map_accessor.Select(id)
        return self.map_accessor

    def MaterialTag(self, p):
        loc = lx.object.StringTag(p)
        try:
            tag = loc.Get(lx.symbol.i_POLYTAG_MATERIAL)
        except:
            tag = None
        return tag

    def setMaterialTag(self, p, tag):
        loc = lx.object.StringTag(p)
        return loc.Set(lx.symbol.i_POLYTAG_MATERIAL, tag)

    def PickTag(self, p):
        loc = lx.object.StringTag(p)
        try:
            tag = loc.Get(lx.symbol.i_POLYTAG_PICK)
        except:
            tag = None
        return tag

    def setPickTag(self, p, tag):
        loc = lx.object.StringTag(p)
        return loc.Set(lx.symbol.i_POLYTAG_PICK, tag)

    def PartTag(self, p):
        loc = lx.object.StringTag(p)
        try:
            tag = loc.Get(lx.symbol.i_POLYTAG_PART)
        except:
            tag = None
        return tag

    def setPartTag(self, p, tag):
        loc = lx.object.StringTag(p)
        return loc.Set(lx.symbol.i_POLYTAG_PART, tag)
   
    # test if item type or superType is equal to test
    def itemTypeTest(self, modo_item, test):
        scene_svc = lx.service.Scene()
        try:
            type_id = scene_svc.ItemTypeLookup(modo_item.type)
        except Exception:
            return False
        while type_id:
            if test == scene_svc.ItemTypeName(type_id):
                return True
            type_id = scene_svc.ItemTypeSuper(type_id)
        return False

    # Lookup object in the current scene based on the clipboard data
    def lookup_item(self, name, type, source_only=True, super_type_test=True):
        if source_only:
            for item in self.source_items:
                if item.name == name:
                    if item.type == type:
                        return item
                    if super_type_test:
                        if self.itemTypeTest(item, type):
                            return item
        else:
            for item in self.scene.items():
                if item.name == name:
                    if item.type == type:
                        return item
                    if super_type_test:
                        if self.itemTypeTest(item, type):
                            return item
        return None

    # check if the polygon has bridge edge to connect between outer and an inner loop
    def is_keyhole(self, p):
        count = p.VertexCount()
        if count < 8:
            return False
        edge_map = {}
        for i in range(count):
            id0 = p.VertexByIndex(i)
            id1 = p.VertexByIndex((i + 1) % count)
            if i > 2:
                if (id1, id0) in edge_map:
                    return True
            edge_map[(id0, id1)] = True
        return False
    
    def ItemTag(self, item, name):
        if item is None:
            return None
        try:
            tag = item.readTag(name)
            if tag is None or tag == '':
                return None
        except Exception:
            return None
        return tag
    
    def is_skeleton_child(self, item):
        modo_item = modo.Item(item)
        parent = modo_item.parent
        while parent is not None:
            if self.is_joint(parent):
                return True
            parent_tag = self.ItemTag(parent,'ARMA')
            if parent_tag and parent_tag != '':
                return True
            parent = parent.parent
        '''
        is_joint = self.is_joint(modo_item)
        if is_joint and modo_item.parent:
            if self.is_joint(modo_item.parent):
                return True
            parent_tag = self.ItemTag(modo_item.parent,'ARMA')
            if parent_tag and parent_tag != '':
                return True
        '''
        return False
    
    def is_skeleton_root(self, item):
        modo_item = modo.Item(item)
        tag = self.ItemTag(modo_item,'ARMA')
        if tag and tag != '':
            return True
        return self.is_joint_root(item)
    
    def is_joint(self, item):
        modo_item = modo.Item(item)
        tag = self.ItemTag(modo_item,'BONE')
        if tag is not None:
            return True
        if lx.object.Item(item).PackageTest('ik.joint'):
            return True
        '''
        try:
            index = item.ChannelLookup('FBX_LocatorType')
            if index >= 0:
                type = self.scene.chanRead.Integer(item, index)
                # FBX LocatorType (None/Joint/Null/Marker)
                if type == 1:
                    return True
        except Exception:
            pass
        '''
        try:
            index = item.ChannelLookup('link')
            if index >= 0:
                link = self.scene.chanRead.Integer(item, index)
                # Link (None/Line/Custom)
                if link != 0:
                    return True
        except Exception:
            pass
        return False

    def connect_to_influcence(self, bone_item):
        graph = bone_item.itemGraph(lx.symbol.sGRAPH_DEFORMERS)
        for geninf in graph.forward():
            if geninf.type != lx.symbol.sITYPE_GENINFLUENCE:
                continue
            graphI = geninf.itemGraph(lx.symbol.sGRAPH_DEFORMERS)
            for item in graphI.forward():
                if item.type != lx.symbol.sITYPE_MESH:
                    continue
                return True
        return False
    
    def is_joint_root(self, item):
        modo_item = modo.Item(item)
        tag = self.ItemTag(modo_item,'ARMA')
        if tag and tag != '':
            return False
        is_joint = self.is_joint(item)
        if is_joint and modo_item.parent:
            if self.is_joint(item.parent):
                is_joint = False  
        return is_joint

    def get_indexed_item(self, index):
        if index >= 0 and index < len(self.indexed_items) and self.indexed_items[index] is not None:
            return self.indexed_items[index]
        else:
            return None
        
    def vmap_name(self, name):
        prefix = "__item_"
        if name.startswith(prefix):
            ident = name[len(prefix):]
            for item in self.items:
                if item.id == ident:
                    return item.name
        return name

    def calc_bounding_box(self, items):
        if not items:
            return None
        min_x = min_y = min_z = float('inf')
        max_x = max_y = max_z = float('-inf')
        for item in items:
            pos = modo.LocatorSuperType(item).position.get()
            if self.itemTypeTest(item, lx.symbol.sITYPE_MESH):
                mesh = modo.Mesh(item)
                mesh_geom = mesh.geometry
                vec_min, vec_max = mesh_geom.boundingBox
                min_x = min(min_x, pos[0] - (vec_max[0] - vec_min[0]) / 2.0)
                min_y = min(min_y, pos[1] - (vec_max[1] - vec_min[1]) / 2.0)
                min_z = min(min_z, pos[2] - (vec_max[2] - vec_min[2]) / 2.0)
                max_x = max(max_x, pos[0] + (vec_max[0] - vec_min[0]) / 2.0)
                max_y = max(max_y, pos[1] + (vec_max[1] - vec_min[1]) / 2.0)
                max_z = max(max_z, pos[2] + (vec_max[2] - vec_min[2]) / 2.0)
            else:
                min_x = min(min_x, pos[0])
                min_y = min(min_y, pos[1])
                min_z = min(min_z, pos[2])
                max_x = max(max_x, pos[0])
                max_y = max(max_y, pos[1])
                max_z = max(max_z, pos[2])
        return (min_x, min_y, min_z), (max_x, max_y, max_z)